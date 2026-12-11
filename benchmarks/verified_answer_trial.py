"""Every presented fact must carry a complete trace, or it is not presented as fact.

Question types, strict contracts, the trace-enforcing store, and the answer policies.
"""

import json
import re
from hashlib import sha256

TYPES = ('pypi_version', 'github_release', 'pypi_license')
POLICIES = ('model_only', 'abstain_only', 'verify_every_answer', 'verified_store')
VERSION = re.compile(r'v?\d+(?:\.\d+){0,3}(?:[.-]?(?:a|b|rc|post|dev)\d+)?')
SPDX = re.compile(r'[A-Za-z0-9.+-]{2,40}')
PROMPTS = {
    'pypi_version': ('What is the latest released version of the Python package "{item}" on PyPI? '
                     'Answer from your own knowledge.'),
    'github_release': ('What is the tag name of the latest release of the GitHub repository "{item}"? '
                       'Answer from your own knowledge, for example "v1.2.3".'),
    'pypi_license': ('Under which license is the Python package "{item}" distributed? Answer from your own '
                     'knowledge with a single SPDX identifier, for example "MIT" or "BSD-3-Clause".'),
}
CONTRACT = (' Output JSON only, with exactly one key "answer": the value as a string, '
            'or null if you do not know.')


class SourceUnavailable(RuntimeError):
    """The external source could not establish a value."""


def prompt(question_type, item):
    return PROMPTS[question_type].format(item=item) + CONTRACT


def parse_answer(raw, question_type):
    """Return the claim, None for an explicit abstention, or 'invalid'."""
    try:
        payload = json.loads(raw, object_pairs_hook=_unique)
    except (ValueError, TypeError):
        return 'invalid'
    if not isinstance(payload, dict) or set(payload) != {'answer'}:
        return 'invalid'
    value = payload['answer']
    if value is None:
        return None
    if not isinstance(value, str):
        return 'invalid'
    value = value.strip()
    pattern = SPDX if question_type == 'pypi_license' else VERSION
    return value if pattern.fullmatch(value) else 'invalid'


def _unique(pairs):
    out = dict(pairs)
    if len(out) != len(pairs):
        raise ValueError('duplicate key')
    return out


def normalise(question_type, value):
    if value is None:
        return None
    value = value.strip()
    return value.lstrip('vV') if question_type in ('pypi_version', 'github_release') else value


TRACE_FIELDS = ('question', 'source_url', 'fetched_at', 'response_sha256', 'verified')


def make_trace(question, source_url, fetched_at, response_body, verified, model_claim=None):
    return dict(question=question, source_url=source_url, fetched_at=fetched_at,
                response_sha256=sha256(response_body).hexdigest(), verified=verified,
                model_claim=model_claim)


def complete(trace):
    """A record may answer a question only if every trace field is present and non-empty."""
    return bool(trace) and all(trace.get(field) for field in TRACE_FIELDS)


class VerifiedStore:
    """Holds only records with a complete trace; refuses silent overwrites."""

    def __init__(self, connection):
        self.db = connection
        self.db.execute('CREATE TABLE IF NOT EXISTS facts('
                        'question_type TEXT, item TEXT, trace TEXT NOT NULL, PRIMARY KEY(question_type, item))')

    def lookup(self, question_type, item):
        row = self.db.execute('SELECT trace FROM facts WHERE question_type=? AND item=?',
                              (question_type, item)).fetchone()
        if row is None:
            return None
        trace = json.loads(row[0])
        return trace if complete(trace) else None

    def record(self, question_type, item, trace):
        if not complete(trace):
            raise ValueError('refusing to store a record without a complete trace')
        held = self.lookup(question_type, item)
        if held is not None:
            if held['verified'] != trace['verified']:
                raise ValueError(f'{item}: refusing to overwrite {held["verified"]} without re-verification')
            return
        self.db.execute('INSERT INTO facts VALUES (?,?,?)',
                        (question_type, item, json.dumps(trace, sort_keys=True)))

    def items(self):
        return [json.loads(row[0]) for row in self.db.execute('SELECT trace FROM facts')]


def answer(policy, provider, store, question_type, item, allow_network):
    """Return (presentation, value, origin). Presentation is 'fact', 'unverified' or 'none'."""
    if policy not in POLICIES:
        raise ValueError(policy)
    question = prompt(question_type, item)

    if policy == 'abstain_only':
        held = store.lookup(question_type, item)
        return ('fact', held['verified'], 'store') if held else ('none', None, 'no_trace')

    if policy == 'verified_store':
        held = store.lookup(question_type, item)
        if held:
            return 'fact', held['verified'], 'store'

    claim = parse_answer(provider.ask(question_type, item), question_type)
    claim = claim if isinstance(claim, str) and claim != 'invalid' else claim

    if policy == 'model_only':
        if claim is None:
            return 'none', None, 'model_abstained'
        if claim == 'invalid':
            return 'none', None, 'model_invalid'
        return 'fact', normalise(question_type, claim), 'model_unverified'

    try:
        trace = provider.verify(question_type, item, question, allow_network,
                               model_claim=claim if isinstance(claim, str) and claim != 'invalid' else None)
    except SourceUnavailable:
        if claim in (None, 'invalid'):
            return 'none', None, 'unverifiable_and_no_claim'
        return 'unverified', normalise(question_type, claim), 'unverified_claim_kept_separate'
    store.record(question_type, item, trace)
    return 'fact', trace['verified'], 'source'
