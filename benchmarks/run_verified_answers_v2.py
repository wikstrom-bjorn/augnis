"""Replication of the verified-answer study across models and question types.

Separate from the v1 runner so published v1 artifacts keep recomputing unchanged.
The cost condition is phase-scoped: equal ONLINE coverage with fewer verifications.
"""

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import random
import sqlite3

from benchmarks import verified_answer_trial as trial
from benchmarks.run_verified_answers import LiveProvider, OPTIONS, canonical, dump, fetch, ollama

MODELS = ['phi3:14b', 'qwen3.5:2b']
QUESTION_TYPES = ['github_release', 'pypi_version']
# Disjoint from the v1 pilot items and the v1 study items.
ITEMS = {
    'github_release': ['fastapi/fastapi', 'python-attrs/attrs', 'scrapy/scrapy', 'tornadoweb/tornado',
                       'aio-libs/aiohttp', 'celery/celery'],
    'pypi_version': ['fastapi', 'attrs', 'scrapy', 'tornado', 'aiohttp', 'celery'],
}
PROBE = {'github_release': 'wikstrom-bjorn/no-such-repo-probe-v2', 'pypi_version': 'augnis-nonexistent-probe-v2'}
GATE = ('Within every model and question-type cell: verified_store must present zero wrong or unsourced facts, '
        'cover strictly more questions than abstain_only, match verify_every_answer on ONLINE coverage, and use '
        'strictly fewer verifications ONLINE. A cell is informative only if model_only presents at least one '
        'wrong fact there; cells where it does not are reported as inconclusive and excluded from the pass. '
        'The study passes only if every informative cell passes and at least three cells are informative.')


def code_hashes():
    return {p.name: sha256(p.read_bytes()).hexdigest()
            for p in (Path(__file__), Path(trial.__file__))}


def series(items, seed):
    online, offline = list(items) * 2, list(items)
    random.Random(seed).shuffle(online)
    random.Random(seed + 1).shuffle(offline)
    return online, offline


def freeze(out, port):
    previous = json.loads((Path('research/data/verified-answers-v1/pilot-lock.json')).read_text())
    seen = set(sum(previous['pilot_items'].values(), [])) | set(sum(previous['study_items'].values(), []))
    tags = {m['name']: m['digest'] for m in ollama(port, 'tags')['models']}
    cells, truth = {}, {}
    for question_type in QUESTION_TYPES:
        items = ITEMS[question_type] + [PROBE[question_type]]
        assert not (set(items) & seen), 'items must be unseen in v1'
        unresolvable = []
        for item in items:
            try:
                truth[f'{question_type}|{item}'] = fetch(question_type, item)[1]
            except trial.SourceUnavailable:
                unresolvable.append(item)
        assert PROBE[question_type] in unresolvable, unresolvable
        online, offline = series(items, 17)
        cells[question_type] = dict(items=items, unresolvable=unresolvable,
                                    online_series=online, offline_series=offline)
    sealed = dict(truth=truth, cells={t: c['unresolvable'] for t, c in cells.items()})
    out.mkdir()
    dump(out / 'sealed-truth.json', sealed)
    dump(out / 'lock.json', dict(
        models={m: tags[m] for m in MODELS}, question_types=QUESTION_TYPES, cells=cells,
        policies=list(trial.POLICIES), options=OPTIONS, ollama=ollama(port, 'version'),
        hashes=code_hashes(), truth_sha256=sha256(canonical(sealed)).hexdigest(), gate=GATE,
        prompts={t: trial.prompt(t, '<item>') for t in QUESTION_TYPES}))
    print('lock.json   ', sha256((out / 'lock.json').read_bytes()).hexdigest())
    print('sealed truth', sha256(canonical(sealed)).hexdigest())


def score(lock, truth, rows):
    cells = {}
    for row in rows:
        key = f"{row['model']}|{row['question_type']}"
        bucket = cells.setdefault(key, {}).setdefault(row['policy'], {}).setdefault(row['phase'], Counter())
        bucket['questions'] += 1
        bucket[f"presented_{row['presentation']}"] += 1
        if row['presentation'] == 'fact':
            expected = truth.get(f"{row['question_type']}|{row['item']}")
            if expected is None:
                bucket['facts_without_any_source_value'] += 1
            elif row['value'] == expected:
                bucket['facts_correct'] += 1
            else:
                bucket['facts_wrong'] += 1
    expected_rows = [(m, t, p, phase, item)
                     for m in lock['models'] for t in lock['question_types'] for p in lock['policies']
                     for phase in ('online', 'offline')
                     for item in lock['cells'][t][f'{phase}_series']]
    assert sorted((r['model'], r['question_type'], r['policy'], r['phase'], r['item']) for r in rows) \
        == sorted(expected_rows)
    return {cell: {policy: {phase: dict(counts) for phase, counts in sorted(phases.items())}
                   for policy, phases in sorted(policies.items())}
            for cell, policies in sorted(cells.items())}


def _get(summary, cell, policy, phase, key):
    return summary[cell][policy][phase].get(key, 0)


def _bad(summary, cell, policy):
    return sum(_get(summary, cell, policy, phase, key) for phase in ('online', 'offline')
               for key in ('facts_wrong', 'facts_without_any_source_value'))


def _cover(summary, cell, policy, phases=('online', 'offline')):
    return sum(_get(summary, cell, policy, phase, 'presented_fact') for phase in phases)


def gate(summary, verifications):
    cells = {}
    for cell in summary:
        informative = _bad(summary, cell, 'model_only') > 0
        checks = dict(
            no_wrong_or_unsourced_fact=_bad(summary, cell, 'verified_store') == 0,
            covers_more_than_abstaining=_cover(summary, cell, 'verified_store') > _cover(summary, cell, 'abstain_only'),
            equal_online_coverage=(_cover(summary, cell, 'verified_store', ('online',))
                                   == _cover(summary, cell, 'verify_every_answer', ('online',))),
            fewer_online_verifications=(verifications[cell]['verified_store']['online']
                                        < verifications[cell]['verify_every_answer']['online']),
        )
        cells[cell] = dict(checks, informative=informative, passed=informative and all(checks.values()))
    informative = [c for c in cells if cells[c]['informative']]
    return dict(cells=cells, informative_cells=sorted(informative),
                passed=len(informative) >= 3 and all(cells[c]['passed'] for c in informative))


def run(out, port):
    lock = json.loads((out / 'lock.json').read_text())
    assert lock['hashes'] == code_hashes(), 'code changed after the lock'
    sealed = json.loads((out / 'sealed-truth.json').read_text())
    assert sha256(canonical(sealed)).hexdigest() == lock['truth_sha256'], 'sealed truth does not match the lock'
    assert ollama(port, 'version') == lock['ollama']
    tags = {m['name']: m['digest'] for m in ollama(port, 'tags')['models']}
    assert {m: tags[m] for m in lock['models']} == lock['models']
    rows, raws, verifications, traces = [], [], {}, {}
    for model in lock['models']:
        for question_type in lock['question_types']:
            cell, plan = f'{model}|{question_type}', lock['cells'][question_type]
            verifications[cell], traces[cell] = {}, {}
            for policy in lock['policies']:
                provider = LiveProvider(port, model, raws)
                counts = {}
                with sqlite3.connect(':memory:') as db:
                    store = trial.VerifiedStore(db)
                    for phase in ('online', 'offline'):
                        before = provider.verified
                        for item in plan[f'{phase}_series']:
                            presentation, value, origin = trial.answer(
                                policy, provider, store, question_type, item, phase == 'online')
                            rows.append(dict(model=model, question_type=question_type, policy=policy,
                                             phase=phase, item=item, presentation=presentation,
                                             value=value, origin=origin))
                        counts[phase] = provider.verified - before
                    traces[cell][policy] = store.items()
                verifications[cell][policy] = counts
            print(cell, 'done', {p: verifications[cell][p] for p in lock['policies']}, flush=True)
    with (out / 'attempts.jsonl').open('x') as handle:
        for row in rows:
            handle.write(json.dumps(row, sort_keys=True) + '\n')
    dump(out / 'raw-responses.json', raws)
    dump(out / 'traces.json', traces)
    summary = score(lock, sealed['truth'], rows)
    dump(out / 'analysis.json', dict(summary=summary, verifications=verifications,
                                     gate=gate(summary, verifications)))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('action', choices=['freeze', 'run', 'score'])
    p.add_argument('--dir', type=Path, required=True)
    p.add_argument('--port', type=int, default=11439)
    a = p.parse_args()
    if a.action == 'freeze':
        freeze(a.dir, a.port)
    elif a.action == 'run':
        run(a.dir, a.port)
    else:
        lock = json.loads((a.dir / 'lock.json').read_text())
        sealed = json.loads((a.dir / 'sealed-truth.json').read_text())
        assert sha256(canonical(sealed)).hexdigest() == lock['truth_sha256']
        rows = [json.loads(line) for line in (a.dir / 'attempts.jsonl').read_text().splitlines()]
        analysis = json.loads((a.dir / 'analysis.json').read_text())
        summary = score(lock, sealed['truth'], rows)
        assert summary == analysis['summary']
        assert gate(summary, analysis['verifications']) == analysis['gate']
        print(json.dumps(dict(summary=summary, verifications=analysis['verifications'],
                              gate=analysis['gate']), indent=2))


if __name__ == '__main__':
    main()
