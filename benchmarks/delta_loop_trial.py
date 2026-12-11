"""The Larynx loop: use the model, verify against a live source, store the difference.

Four arms share one question series. Only the store survives between questions, and
nothing is stored without a verified source, so a wrong model claim cannot enter it.
"""

import json
import re

VERSION = re.compile(r'\d+(?:\.\d+){0,3}(?:[.-]?(?:a|b|rc|post|dev)\d+)?')
ARMS = ('model_only', 'verify_always', 'plain_cache', 'delta_loop')


class OfflineError(RuntimeError):
    """Raised when an arm tries to reach the network while it is denied."""


def parse_version(raw):
    """Return the claimed version, None for an explicit abstention, 'invalid' otherwise."""
    try:
        payload = json.loads(raw, object_pairs_hook=_unique)
    except (ValueError, TypeError):
        return 'invalid'
    if not isinstance(payload, dict) or set(payload) != {'version'}:
        return 'invalid'
    value = payload['version']
    if value is None:
        return None
    if not isinstance(value, str) or not VERSION.fullmatch(value.strip()):
        return 'invalid'
    return value.strip()


def _unique(pairs):
    out = dict(pairs)
    if len(out) != len(pairs):
        raise ValueError('duplicate key')
    return out


class DeltaStore:
    """Verified differences only, each with the source that established it."""

    def __init__(self, connection):
        self.db = connection
        self.db.execute('CREATE TABLE IF NOT EXISTS deltas('
                        'item TEXT PRIMARY KEY, model_claim TEXT, verified TEXT NOT NULL, source TEXT NOT NULL)')

    def lookup(self, item):
        row = self.db.execute('SELECT verified, source FROM deltas WHERE item=?', (item,)).fetchone()
        return (row[0], row[1]) if row else None

    def record(self, item, model_claim, verified, source):
        if not verified or not source:
            raise ValueError('a stored record needs a verified value and its source')
        held = self.lookup(item)
        if held is not None:
            if held[0] != verified:
                raise ValueError(f'{item}: refusing to overwrite {held[0]} with {verified} without re-verification')
            return
        self.db.execute('INSERT INTO deltas VALUES (?,?,?,?)', (item, model_claim, verified, source))

    def items(self):
        return {row[0]: dict(model_claim=row[1], verified=row[2], source=row[3])
                for row in self.db.execute('SELECT item, model_claim, verified, source FROM deltas')}


def _blank():
    return dict(questions=0, correct=0, wrong=0, invalid=0, abstained=0, unavailable=0, fetches=0, model_calls=0)


def run_arm(arm, provider, online_series, offline_series, truth, store=None, log=None):
    """Answer the online series, then the offline series, under one arm's policy."""
    if arm not in ARMS:
        raise ValueError(arm)
    import sqlite3
    owned = sqlite3.connect(':memory:') if store is None else None
    if owned is not None:
        store = DeltaStore(owned)
    assert store is not None
    phases = {'online': _blank(), 'offline': _blank()}
    try:
        for phase, series in (('online', online_series), ('offline', offline_series)):
            allow = phase == 'online'
            counts = phases[phase]
            for item in series:
                counts['questions'] += 1
                before = (provider.model_calls, provider.fetches)
                answer, origin = _answer(arm, provider, store, item, allow)
                counts['model_calls'] += provider.model_calls - before[0]
                counts['fetches'] += provider.fetches - before[1]
                if answer == 'unavailable':
                    counts['unavailable'] += 1
                elif answer == 'invalid':
                    counts['invalid'] += 1
                elif answer is None:
                    counts['abstained'] += 1
                elif answer == truth[item]:
                    counts['correct'] += 1
                else:
                    counts['wrong'] += 1
                if log is not None:
                    log.append(dict(arm=arm, phase=phase, item=item, answer=answer, origin=origin))
        stored = store.items()
        return dict(phases, stored=stored,
                    stored_records_disagreeing_with_truth=sum(1 for i, r in stored.items()
                                                              if r['verified'] != truth[i]))
    finally:
        if owned is not None:
            owned.close()


def _answer(arm, provider, store, item, allow_network):
    if arm == 'plain_cache':
        held = store.lookup(item)
        if held is not None:
            return held[0], 'store'
        if not allow_network:
            return None, 'offline_miss'
        verified, source = provider.fetch(item, allow_network)
        store.record(item, model_claim=None, verified=verified, source=source)
        return verified, 'source'

    if arm == 'delta_loop':
        held = store.lookup(item)
        if held is not None:
            return held[0], 'store'

    claim = parse_version(provider.ask(item))

    if arm == 'model_only':
        return claim, 'model'

    if arm == 'verify_always' or arm == 'delta_loop':
        try:
            verified, source = provider.fetch(item, allow_network)
        except OfflineError:
            return ('unavailable', 'offline_denied') if arm == 'verify_always' else (claim, 'model_fallback')
        store.record(item, model_claim=claim if isinstance(claim, str) else None,
                     verified=verified, source=source)
        return verified, 'source'

    raise AssertionError(arm)
