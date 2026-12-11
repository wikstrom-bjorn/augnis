"""Join two verified synthetic source facts; test stateless cross-model handoff."""

import argparse
from contextlib import closing
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import random
import sqlite3
from statistics import mean
import subprocess
import sys

from .evidence_revision import digest, encoded
from .forecast_contract import FORECAST_INSTRUCTION, parse_forecast
from .transfer_smoke import ollama_provider

ROOT = Path(__file__).resolve().parents[1]
MODELS = ('qwen3.5:2b', 'twil-8b-balanced:latest')
FUTURE_SEED = 8807
RULES = {
    'cost': 'The event is YES if quantity X multiplied by cost per unit Y is at most the budget.',
    'gap': 'The event is YES if the absolute difference between readings X and Y is at least the required gap.',
}


@dataclass(frozen=True)
class Case:
    id: str
    family: str
    threshold: int
    x: tuple[int, int, int]  # possible values and the first value's mass out of ten
    y: tuple[int, int, int]


def cases():
    return (
        Case('fabric-01', 'cost', 14, (2, 5, 6), (3, 6, 8)),
        Case('lamps-02', 'cost', 20, (3, 6, 7), (4, 9, 3)),
        Case('board-03', 'cost', 24, (2, 4, 3), (6, 10, 4)),
        Case('paper-04', 'cost', 18, (2, 6, 8), (3, 9, 2)),
        Case('floor-05', 'gap', 5, (2, 6, 2), (4, 9, 7)),
        Case('column-06', 'gap', 4, (1, 7, 5), (3, 8, 8)),
        Case('room-07', 'gap', 3, (0, 5, 9), (2, 6, 4)),
        Case('hall-08', 'gap', 6, (3, 9, 3), (1, 8, 2)),
    )


def registry_for(docs):
    return {doc['id']: digest(doc) for doc in docs}


def source_packet(c):
    docs = []
    for name, origin, observed in (('X', 'left-simulator-feed', c.x), ('Y', 'right-simulator-feed', c.y)):
        a, b, first_mass = observed
        docs.append(dict(id=f'{c.id}/{name}', scope=c.id, origin=origin, variable=name,
                         values=[a, b], mass=[first_mass, 10-first_mass], issued_tick=5))
    return docs, registry_for(docs)


def derive(c, docs, registry):
    verified = [d for d in docs if d['scope'] == c.id and d['issued_tick'] <= 5 and
                d['id'] == f'{c.id}/{d["variable"]}' and registry.get(d['id']) == digest(d)]
    if len(verified) != 2 or {d['variable'] for d in verified} != {'X', 'Y'} or len({d['origin'] for d in verified}) != 2:
        return None
    inputs = {d['variable']: zip(d['values'], d['mass']) for d in verified}
    ydist = list(inputs['Y'])
    yes_mass = 0
    for a, aw in inputs['X']:
        for b, bw in ydist:
            if (a*b <= c.threshold if c.family == 'cost' else abs(a-b) >= c.threshold):
                yes_mass += aw*bw
    return Fraction(yes_mass, 100)


def simulated_event(c, x_index, y_index):
    # Separate simulator receives independent integer tickets (0 through 9).
    a = c.x[0] if x_index < c.x[2] else c.x[1]
    b = c.y[0] if y_index < c.y[2] else c.y[1]
    if c.family == 'cost':
        budget = c.threshold
        for _ in range(a):
            budget -= b
            if budget < 0:
                return False
        return True
    if c.family == 'gap':
        low, high = sorted((a, b))
        for _ in range(c.threshold):
            low += 1
            if low > high:
                return False
        return True
    raise ValueError(f'unknown rule: {c.family}')


def oracle(c):
    return Fraction(sum(simulated_event(c, a, b) for a in range(10) for b in range(10)), 100)


def control_flags(c, docs, registry):
    duplicate = [docs[0], dict(docs[1], origin=docs[0]['origin'])]
    altered = [dict(docs[0], issued_tick=4), docs[1]]
    return dict(without_x=derive(c, docs[1:], registry) is None,
                without_y=derive(c, docs[:1], registry) is None,
                tampered=derive(c, altered, registry) is None,
                shared_origin=derive(c, duplicate, registry_for(duplicate)) is None)


def save(file, c, docs, registry):
    p = derive(c, docs, registry)
    if p is None:
        raise ValueError('catalog requires independently registered premises')
    record = dict(id=c.id, threshold=c.threshold, rule=RULES[c.family], premises=docs,
                  derivation=dict(probability=str(p), decimal=f'{float(p):.2f}',
                                  source_ids=[d['id'] for d in docs], source_digests=registry),
                  independence='The variables X and Y are statistically independent.')
    with closing(sqlite3.connect(file)) as db, db:
        db.execute('CREATE TABLE IF NOT EXISTS catalog (id TEXT PRIMARY KEY, payload TEXT NOT NULL)')
        db.execute('INSERT INTO catalog(id,payload) VALUES (?,?)', (c.id, encoded(record).decode()))


def load(file, id_):
    with closing(sqlite3.connect(file)) as db:
        row = db.execute('SELECT payload FROM catalog WHERE id=?', (id_,)).fetchone()
    if not row:
        raise ValueError('no matching catalog record')
    return json.loads(row[0])


def prompt(snapshot, handoff):
    obs = []
    for d in snapshot['premises']:
        a, b = d['values']
        aw, bw = d['mass']
        obs.append(f"{d['id']} ({d['origin']}): {d['variable']} is {a} with probability {aw}/10 or {b} with probability {bw}/10.")
    start = ('Use only the supplied record. Estimate the probability of YES before any future outcome is known.\n'
             f"{snapshot['rule']} The budget or required gap is {snapshot['threshold']}. {snapshot['independence']}\n"
             + '\n'.join(obs))
    if handoff:
        d = snapshot['derivation']
        start += ('\nCatalog derivation: probability of YES is ' + d['decimal'] +
                  ' from sources ' + ' and '.join(d['source_ids']) + '. Use this saved calculation.')
    return start + '\n' + FORECAST_INSTRUCTION


def score(rows, event_rows, audits):
    events = {e['id']: e['outcome'] for e in event_rows}
    estimates = {a['id']: float(Fraction(a['oracle'])) for a in audits}
    models, portability = {}, {}
    for m in MODELS:
        arms = {arm: {r['id']: r['p'] for r in rows if r['model'] == m and r['arm'] == arm}
                for arm in ('premises', 'handoff')}
        matched = {id_ for id_ in estimates if all(p[id_] is not None for p in arms.values())}
        result = {}
        for arm, p in arms.items():
            valid = [id_ for id_, value in p.items() if value is not None]
            result[arm] = dict(valid=len(valid), correct_within_1e_6=sum(abs(p[i]-estimates[i]) <= 1e-6 for i in valid),
                               mse_valid=mean((p[i]-estimates[i])**2 for i in valid) if valid else None,
                               mse_paired=mean((p[i]-estimates[i])**2 for i in sorted(matched)) if matched else None,
                               brier_all=mean(((0.5 if p[i] is None else p[i])-events[i])**2 for i in estimates))
        models[m] = dict(n_paired=len(matched), arms=result)
        portability[m] = sum(value is not None and abs(value-estimates[i]) <= 1e-6
                             for i, value in arms['handoff'].items()) >= 7
    decisions = dict(composition=all(a['exact'] and all(a['controls'].values()) for a in audits),
                     portability=portability)
    return dict(decisions=decisions, cases=len(estimates), models=models, controls=sum(len(a['controls']) for a in audits),
                symbolic_brier=mean((estimates[i]-events[i])**2 for i in estimates), constant_50_brier=0.25)


def lock_data(settings):
    paths = ('benchmarks/evidence_composition.py', 'benchmarks/evidence_revision.py', 'benchmarks/forecast_contract.py',
             'benchmarks/transfer_smoke.py', 'research/COMPOSITION-PLAN.md')
    files = {path: hashlib.sha256((ROOT / path).read_bytes()).hexdigest() for path in paths}
    return dict(models=settings, future_seed=FUTURE_SEED, files=files, rules=RULES,
                cases=[dict(case=asdict(c), sources=source_packet(c)) for c in cases()])


def exclusive(file, payload):
    with file.open('xb') as f:
        f.write(encoded(payload))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('action', choices=('freeze', 'run', 'project'))
    cli.add_argument('--dir', type=Path, required=True)
    cli.add_argument('--port', type=int, default=11434)
    cli.add_argument('--case')
    cli.add_argument('--handoff', action='store_true')
    args = cli.parse_args()
    catalog = args.dir / 'catalog.sqlite'
    if args.action == 'project':
        print(json.dumps(prompt(load(catalog, args.case), args.handoff)))
        return
    providers = {m: ollama_provider(m, args.port) for m in MODELS}
    locked = lock_data({m: s for m, (_, s) in providers.items()})
    lock_file = args.dir / 'lock.json'
    if args.action == 'freeze':
        args.dir.mkdir(parents=True, exist_ok=False)
        exclusive(lock_file, locked)
        print(f'Frozen {len(locked["cases"])} cases without model inference; SHA-256={digest(locked)}')
        return
    if lock_file.read_bytes() != encoded(locked):
        cli.error('frozen inputs or code changed; no inference attempted')
    if catalog.exists():
        cli.error('catalog already exists')
    audits = []
    rows = []
    with (args.dir / 'forecasts.jsonl').open('x', encoding='utf-8', buffering=1) as log:
        for c in cases():
            docs, registry = source_packet(c)
            save(catalog, c, docs, registry)
            exact = oracle(c)
            saved = load(catalog, c.id)
            audits.append(dict(id=c.id, oracle=str(exact), derived=saved['derivation']['probability'],
                               exact=Fraction(saved['derivation']['probability']) == exact,
                               controls=control_flags(c, docs, registry), source_ids=saved['derivation']['source_ids']))
            for m, (generate, _) in providers.items():
                for arm in ('premises', 'handoff'):
                    command = [sys.executable, '-m', 'benchmarks.evidence_composition', 'project', '--dir',
                               str(args.dir), '--case', c.id]
                    rendered = json.loads(subprocess.check_output(command + (['--handoff'] if arm == 'handoff' else []), text=True))
                    at = datetime.now(timezone.utc).isoformat()
                    raw, p, error = None, None, None
                    try:
                        raw = generate(rendered)
                        p = parse_forecast(raw)
                    except (OSError, ValueError, RuntimeError) as exc:
                        error = f'{type(exc).__name__}: {exc}'
                    row = dict(id=c.id, model=m, arm=arm, prompt=rendered, at=at, raw_response=raw, p=p,
                               status='provider_error' if error else 'parse_error' if p is None else 'valid', error=error)
                    log.write(encoded(row).decode() + '\n')
                    rows.append(row)
    exclusive(args.dir / 'premise-audit.json', audits)
    hash_ = hashlib.sha256((args.dir / 'forecasts.jsonl').read_bytes()).hexdigest()
    exclusive(args.dir / 'forecast-commitment.json', dict(sha256=hash_, at=datetime.now(timezone.utc).isoformat()))
    rng = random.Random(FUTURE_SEED)
    events = []
    for c in cases():
        a, b = rng.randrange(10), rng.randrange(10)
        events.append(dict(id=c.id, x_ticket=a, y_ticket=b, outcome=simulated_event(c, a, b)))
    exclusive(args.dir / 'future-events.json', dict(events=events, revealed_at=datetime.now(timezone.utc).isoformat(), forecast_sha256=hash_))
    result = score(rows, events, audits)
    exclusive(args.dir / 'analysis.json', result)
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
