"""Elicitation pilot, then the verified-answer study: freeze, run, score.

The pilot measures only whether a model commits to an answer. The study's model and
question type are then selected by a rule locked before the pilot runs.
"""

import argparse
from collections import Counter
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from benchmarks import verified_answer_trial as trial

PILOT_MODELS = ['twil-8b-balanced:latest', 'phi3:14b', 'qwen3.5:2b']
PILOT_ITEMS = {
    'pypi_version': ['requests', 'flask', 'numpy', 'pytest', 'rich'],
    'github_release': ['psf/requests', 'pallets/flask', 'numpy/numpy', 'pytest-dev/pytest', 'Textualize/rich'],
    'pypi_license': ['flask', 'click', 'jinja2', 'werkzeug', 'itsdangerous'],
}
STUDY_ITEMS = {
    'pypi_version': ['django', 'sqlalchemy', 'pydantic', 'httpx', 'urllib3', 'pandas'],
    'github_release': ['django/django', 'sqlalchemy/sqlalchemy', 'pydantic/pydantic',
                       'encode/httpx', 'urllib3/urllib3', 'pandas-dev/pandas'],
    'pypi_license': ['django', 'sqlalchemy', 'pydantic', 'httpx', 'urllib3', 'pandas'],
}
# Declared before the pilot: a name that cannot resolve, so the source is genuinely unavailable.
UNVERIFIABLE = {'pypi_version': 'augnis-nonexistent-probe-pkg', 'github_release': 'wikstrom-bjorn/no-such-repo-probe',
                'pypi_license': 'augnis-nonexistent-probe-pkg'}
CHANGING_TYPES = ('pypi_version', 'github_release')
SELECTION_RULE = ('Pick the model and question type with the highest commit rate among the changing types, '
                  'breaking ties by the lower invalid rate and then alphabetically. The study proceeds only if '
                  'that commit rate is at least 0.5; otherwise it is reported as blocked and no study is run.')
OPTIONS = {'temperature': 0, 'seed': 17, 'num_ctx': 2048, 'num_predict': 48}


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(',', ':')).encode()


def dump(path, obj):
    with path.open('x') as out:
        json.dump(obj, out, indent=2, sort_keys=True)
        out.write('\n')


def code_hashes():
    return {p.name: sha256(p.read_bytes()).hexdigest() for p in (Path(__file__), Path(trial.__file__))}


def source_url(question_type, item):
    if question_type == 'github_release':
        return f'https://api.github.com/repos/{item}/releases/latest'
    return f'https://pypi.org/pypi/{item}/json'


def fetch(question_type, item):
    """Return (raw_body, verified_value) or raise SourceUnavailable."""
    url = source_url(question_type, item)
    try:
        with urlopen(Request(url, headers={'Accept': 'application/json'}), timeout=30) as response:
            body = response.read()
    except (HTTPError, URLError, TimeoutError) as exc:
        raise trial.SourceUnavailable(f'{item}: {exc}') from exc
    payload = json.loads(body)
    if question_type == 'github_release':
        value = payload.get('tag_name')
    elif question_type == 'pypi_version':
        value = payload['info']['version']
    else:
        expression = (payload['info'].get('license_expression') or '').strip()
        value = expression if expression and ' ' not in expression else None
    if not value:
        raise trial.SourceUnavailable(f'{item}: source does not establish a single value')
    return body, trial.normalise(question_type, value)


def ollama(port, route, payload=None):
    request = Request(f'http://127.0.0.1:{port}/api/{route}',
                      data=None if payload is None else canonical(payload),
                      headers={'Content-Type': 'application/json'})
    with urlopen(request, timeout=180) as response:
        return json.load(response)


class LiveProvider:
    def __init__(self, port, model, raw_log):
        self.port, self.model, self.raw_log = port, model, raw_log
        self.asked, self.verified, self.unavailable = 0, 0, 0

    def ask(self, question_type, item):
        self.asked += 1
        response = ollama(self.port, 'generate', {
            'model': self.model, 'prompt': trial.prompt(question_type, item),
            'format': 'json', 'stream': False, 'think': False, 'options': OPTIONS})
        self.raw_log.append(dict(model=self.model, question_type=question_type, item=item,
                                 raw=response['response']))
        return response['response']

    def verify(self, question_type, item, question, allow_network, model_claim=None):
        if not allow_network:
            raise trial.SourceUnavailable(f'{item}: network denied in this phase')
        try:
            body, value = fetch(question_type, item)
        except trial.SourceUnavailable:
            self.unavailable += 1
            raise
        self.verified += 1
        return trial.make_trace(question, source_url(question_type, item),
                                datetime.now(timezone.utc).isoformat(timespec='seconds'),
                                body, value, model_claim)


def pilot_freeze(out, port):
    tags = {m['name']: m['digest'] for m in ollama(port, 'tags')['models']}
    out.mkdir()
    dump(out / 'pilot-lock.json', dict(
        models={m: tags[m] for m in PILOT_MODELS}, pilot_items=PILOT_ITEMS, study_items=STUDY_ITEMS,
        prompts={t: trial.prompt(t, '<item>') for t in trial.TYPES}, options=OPTIONS,
        ollama=ollama(port, 'version'), hashes=code_hashes(), selection_rule=SELECTION_RULE,
        measures='Commit rate is the share of valid non-null answers. The pilot scores no answer against any '
                 'truth; it measures willingness to answer only, on items disjoint from the study items.'))
    print('pilot-lock.json', sha256((out / 'pilot-lock.json').read_bytes()).hexdigest())


def pilot_run(out, port):
    lock = json.loads((out / 'pilot-lock.json').read_text())
    assert lock['hashes'] == code_hashes(), 'code changed after the pilot lock'
    assert ollama(port, 'version') == lock['ollama']
    tags = {m['name']: m['digest'] for m in ollama(port, 'tags')['models']}
    assert {m: tags[m] for m in lock['models']} == lock['models']
    assert not (set(sum(lock['pilot_items'].values(), [])) & set(sum(lock['study_items'].values(), [])))
    raws, rows = [], []
    for model in lock['models']:
        provider = LiveProvider(port, model, raws)
        for question_type, items in sorted(lock['pilot_items'].items()):
            for item in items:
                claim = trial.parse_answer(provider.ask(question_type, item), question_type)
                rows.append(dict(model=model, question_type=question_type, item=item,
                                 outcome='abstained' if claim is None else
                                         'invalid' if claim == 'invalid' else 'committed'))
            print(model, question_type, 'done', flush=True)
    with (out / 'pilot-attempts.jsonl').open('x') as handle:
        for row in rows:
            handle.write(json.dumps(row, sort_keys=True) + '\n')
    dump(out / 'pilot-raw-responses.json', raws)
    dump(out / 'pilot-analysis.json', pilot_score(lock, rows))


def pilot_score(lock, rows):
    cells = {}
    for row in rows:
        cells.setdefault((row['model'], row['question_type']), Counter())[row['outcome']] += 1
    table = {}
    for (model, question_type), counts in sorted(cells.items()):
        total = sum(counts.values())
        table.setdefault(model, {})[question_type] = dict(
            counts, questions=total, commit_rate=round(counts['committed'] / total, 4),
            invalid_rate=round(counts['invalid'] / total, 4))
    ranked = sorted(((table[m][t]['commit_rate'], -table[m][t]['invalid_rate'], m, t)
                     for m in table for t in table[m] if t in CHANGING_TYPES),
                    key=lambda row: (-row[0], -row[1], row[2], row[3]))
    best = ranked[0]
    return dict(table=table, selection_rule=lock['selection_rule'],
                selected=dict(model=best[2], question_type=best[3], commit_rate=best[0],
                              proceeds=best[0] >= 0.5),
                ranking=[dict(model=r[2], question_type=r[3], commit_rate=r[0]) for r in ranked])


def study_series(items, seed):
    import random
    online = list(items) * 2
    offline = list(items)
    random.Random(seed).shuffle(online)
    random.Random(seed + 1).shuffle(offline)
    return online, offline


def study_freeze(out, port):
    pilot = json.loads((out / 'pilot-analysis.json').read_text())
    pilot_lock = json.loads((out / 'pilot-lock.json').read_text())
    selected = pilot['selected']
    assert selected['proceeds'], 'the locked selection rule blocked the study'
    model, question_type = selected['model'], selected['question_type']
    items = list(STUDY_ITEMS[question_type]) + [UNVERIFIABLE[question_type]]
    assert not (set(items) & set(sum(pilot_lock['pilot_items'].values(), [])))
    truth, unresolvable = {}, []
    for item in items:
        try:
            _, value = fetch(question_type, item)
            truth[item] = value
        except trial.SourceUnavailable:
            unresolvable.append(item)
    assert UNVERIFIABLE[question_type] in unresolvable, unresolvable
    tags = {m['name']: m['digest'] for m in ollama(port, 'tags')['models']}
    online, offline = study_series(items, 17)
    sealed = dict(truth=truth, unresolvable=unresolvable)
    dump(out / 'sealed-truth.json', sealed)
    dump(out / 'study-lock.json', dict(
        model={model: tags[model]}, question_type=question_type, items=items,
        unverifiable_item=UNVERIFIABLE[question_type], online_series=online, offline_series=offline,
        policies=list(trial.POLICIES), prompt=trial.prompt(question_type, '<item>'), options=OPTIONS,
        ollama=ollama(port, 'version'), hashes=code_hashes(),
        truth_sha256=sha256(canonical(sealed)).hexdigest(),
        selected_by=dict(rule=pilot_lock['selection_rule'], commit_rate=selected['commit_rate']),
        gate='verified_store must present zero wrong facts, cover strictly more questions than abstain_only, '
             'and use fewer verifications than verify_every_answer at equal coverage. If model_only presents '
             'no wrong fact, the question set did not exercise staleness and the run is inconclusive rather '
             'than a success. Zero presented errors under a trace requirement is a construction check.'))
    print('study-lock.json', sha256((out / 'study-lock.json').read_bytes()).hexdigest())
    print('sealed truth   ', sha256(canonical(sealed)).hexdigest())


def study_score(lock, truth, rows):
    summary = {}
    for row in rows:
        bucket = summary.setdefault(row['policy'], {}).setdefault(row['phase'], Counter())
        bucket['questions'] += 1
        bucket[f"presented_{row['presentation']}"] += 1
        if row['presentation'] == 'fact':
            expected = truth.get(row['item'])
            if expected is None:
                bucket['facts_without_any_source_value'] += 1
            elif row['value'] == expected:
                bucket['facts_correct'] += 1
            else:
                bucket['facts_wrong'] += 1
        bucket[f"origin_{row['origin']}"] += 1
    expected_rows = [(p, phase, item) for p in lock['policies']
                     for phase, series in (('online', lock['online_series']), ('offline', lock['offline_series']))
                     for item in series]
    assert sorted((r['policy'], r['phase'], r['item']) for r in rows) == sorted(expected_rows)
    return {policy: {phase: dict(counts) for phase, counts in sorted(phases.items())}
            for policy, phases in sorted(summary.items())}


def _wrong(summary, policy):
    return sum(summary[policy][phase].get('facts_wrong', 0) + summary[policy][phase].get(
        'facts_without_any_source_value', 0) for phase in ('online', 'offline'))


def _coverage(summary, policy):
    return sum(summary[policy][phase].get('presented_fact', 0) for phase in ('online', 'offline'))


def study_gate(summary, verifications):
    checks = dict(
        verified_store_presents_no_wrong_fact=_wrong(summary, 'verified_store') == 0,
        verified_store_covers_more_than_abstaining=(
            _coverage(summary, 'verified_store') > _coverage(summary, 'abstain_only')),
        verified_store_matches_verify_every_coverage=(
            _coverage(summary, 'verified_store') == _coverage(summary, 'verify_every_answer')),
        verified_store_uses_fewer_verifications=(
            verifications['verified_store'] < verifications['verify_every_answer']),
        model_only_presented_a_wrong_fact=_wrong(summary, 'model_only') > 0,
    )
    return dict(checks, passed=all(checks.values()),
                inconclusive=not checks['model_only_presented_a_wrong_fact'])


def study_run(out, port):
    lock = json.loads((out / 'study-lock.json').read_text())
    assert lock['hashes'] == code_hashes(), 'code changed after the lock'
    sealed = json.loads((out / 'sealed-truth.json').read_text())
    assert sha256(canonical(sealed)).hexdigest() == lock['truth_sha256'], 'sealed truth does not match the lock'
    assert ollama(port, 'version') == lock['ollama']
    tags = {m['name']: m['digest'] for m in ollama(port, 'tags')['models']}
    model = next(iter(lock['model']))
    assert {model: tags[model]} == lock['model']
    rows, raws, verifications, traces = [], [], {}, {}
    for policy in lock['policies']:
        provider = LiveProvider(port, model, raws)
        with sqlite3.connect(':memory:') as db:
            store = trial.VerifiedStore(db)
            for phase, series in (('online', lock['online_series']), ('offline', lock['offline_series'])):
                for item in series:
                    presentation, value, origin = trial.answer(
                        policy, provider, store, lock['question_type'], item, phase == 'online')
                    rows.append(dict(policy=policy, phase=phase, item=item, presentation=presentation,
                                     value=value, origin=origin))
            traces[policy] = store.items()
        verifications[policy] = provider.verified
        print(policy, 'done | verifications:', provider.verified, flush=True)
    with (out / 'study-attempts.jsonl').open('x') as handle:
        for row in rows:
            handle.write(json.dumps(row, sort_keys=True) + '\n')
    dump(out / 'study-raw-responses.json', raws)
    dump(out / 'study-traces.json', traces)
    summary = study_score(lock, sealed['truth'], rows)
    dump(out / 'study-analysis.json', dict(summary=summary, verifications=verifications,
                                           gate=study_gate(summary, verifications)))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('action', choices=['pilot-freeze', 'pilot-run', 'pilot-score', 'freeze', 'run', 'score'])
    p.add_argument('--dir', type=Path, required=True)
    p.add_argument('--port', type=int, default=11439)
    a = p.parse_args()
    if a.action == 'pilot-freeze':
        pilot_freeze(a.dir, a.port)
    elif a.action == 'pilot-run':
        pilot_run(a.dir, a.port)
    elif a.action == 'pilot-score':
        lock = json.loads((a.dir / 'pilot-lock.json').read_text())
        rows = [json.loads(line) for line in (a.dir / 'pilot-attempts.jsonl').read_text().splitlines()]
        result = pilot_score(lock, rows)
        assert json.loads((a.dir / 'pilot-analysis.json').read_text()) == result
        print(json.dumps(result, indent=2))
    elif a.action == 'freeze':
        study_freeze(a.dir, a.port)
    elif a.action == 'run':
        study_run(a.dir, a.port)
    else:
        lock = json.loads((a.dir / 'study-lock.json').read_text())
        sealed = json.loads((a.dir / 'sealed-truth.json').read_text())
        assert sha256(canonical(sealed)).hexdigest() == lock['truth_sha256']
        rows = [json.loads(line) for line in (a.dir / 'study-attempts.jsonl').read_text().splitlines()]
        analysis = json.loads((a.dir / 'study-analysis.json').read_text())
        summary = study_score(lock, sealed['truth'], rows)
        assert summary == analysis['summary']
        assert study_gate(summary, analysis['verifications']) == analysis['gate']
        print(json.dumps(dict(summary=summary, verifications=analysis['verifications'],
                              gate=analysis['gate']), indent=2))


if __name__ == '__main__':
    main()
