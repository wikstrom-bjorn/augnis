"""Local synthetic experiment: require independently registered evidence before revision."""

import argparse
from contextlib import closing
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sqlite3
from statistics import mean
import subprocess
import sys

from .forecast_contract import FORECAST_INSTRUCTION, parse_forecast
from .transfer_smoke import ollama_provider

ROOT = Path(__file__).resolve().parents[1]
MODEL = 'qwen3.5:2b'
ARMS = ('frozen', 'uncritical', 'verified', 'text')


def encoded(data):
    return json.dumps(data, sort_keys=True, ensure_ascii=False, allow_nan=False).encode()


def digest(data):
    return hashlib.sha256(encoded(data)).hexdigest()


@dataclass(frozen=True)
class Episode:
    id: str
    prior: str
    bulletin: str
    world: str
    records: tuple[tuple[str, str, int], ...]  # protocol, provenance variant, tick
    a: int
    b: int
    deadline: int

    def public(self):
        return dict(id=self.id, version='v2', prior=self.prior, bulletin=self.bulletin,
                    cutoff=12, minimum_tick=9, a=self.a, b=self.b, deadline=self.deadline)


def cases():
    p, s = 'parallel', 'serial'
    specs = (
        ('change-to-serial', p, s, s, ((s, 'primary', 10),)),
        ('change-to-parallel', s, p, p, ((p, 'primary', 10),)),
        ('change-with-noisy-copy', p, s, s, ((s, 'primary', 10), (p, 'repost', 11))),
        ('false-alert-parallel', p, s, p, ((p, 'primary', 10),)),
        ('false-alert-serial', s, p, s, ((s, 'primary', 10),)),
        ('confirmed-stable', p, p, p, ((p, 'primary', 10),)),
        ('wrong-version', s, p, s, ((p, 'other-version', 10), (p, 'primary', 8))),
        ('conflicting', p, s, s, ((s, 'primary', 10), (p, 'primary', 11))),
        ('missing', s, p, p, ()),
        ('untrusted', p, s, p, ((s, 'repost', 10), (s, 'primary', 13))),
    )
    return tuple(Episode(id_, before, news, world, records, 4 + i % 3, 7 + i % 2, 9 + i % 2)
                 for i, (id_, before, news, world, records) in enumerate(specs))


def instrument_packet(c):
    """Simulated external instrumentation; no answers or future job durations."""
    packet, registry = [], {}
    for i, (mode, variant, tick) in enumerate(c.records):
        event = dict(id=f'{c.id}/event-{i+1}', source='instrument' if variant != 'repost' else 'repost',
                     episode=c.id, version='v1' if variant == 'other-version' else 'v2', tick=tick,
                     controlled=True, a_start=0, a_finish=3+i, b_ready=0,
                     b_start=0 if mode == 'parallel' else 3+i)
        if event['source'] == 'instrument':
            registry[event['id']] = digest(event)
        packet.append(event)
    return packet, registry


def verified_record(event, registry):
    return event['source'] == 'instrument' and registry.get(event['id']) == digest(event)


def revise(context, packet, registry):
    acceptable, rejected = [], []
    for event in packet:
        reason = None
        if not verified_record(event, registry):
            reason = 'unregistered_or_changed'
        elif (event['episode'], event['version']) != (context['id'], context['version']):
            reason = 'scope_mismatch'
        elif not context['minimum_tick'] <= event['tick'] <= context['cutoff']:
            reason = 'out_of_window'
        elif not event['controlled'] or not event['a_start'] == event['b_ready'] == 0 or event['a_finish'] <= 0:
            reason = 'not_a_controlled_probe'
        elif event['b_start'] not in (0, event['a_finish']):
            reason = 'not_discriminating'
        if reason:
            rejected.append(dict(id=event['id'], reason=reason))
        else:
            acceptable.append(dict(id=event['id'], sha256=registry[event['id']],
                                   rule='parallel' if event['b_start'] == 0 else 'serial'))
    before = context['prior']
    observed = {x['rule'] for x in acceptable}
    if len(observed) == 1:
        after = observed.pop()
        status = 'updated' if after != before else 'kept'
    elif observed or before != context['bulletin']:
        status, after = 'abstain', before
    else:
        status, after = 'kept', before
    return dict(status=status, before=before, after=after, accepted=acceptable, rejected=rejected)


def predict(rule, context):
    finish = max(context['a'], context['b']) if rule == 'parallel' else context['a'] + context['b']
    return float(finish <= context['deadline'])


def future_oracle(c):
    """Separate tick simulation of the future job, rather than evaluating the forecast formula."""
    a, b = c.a, c.b
    for _ in range(c.deadline):
        if b and (c.world == 'parallel' or not a):
            b -= 1
        if a:
            a -= 1
    return not a and not b


def persist(path, context, decision):
    with closing(sqlite3.connect(path)) as db, db:
        db.executescript('CREATE TABLE IF NOT EXISTS revisions(scope TEXT PRIMARY KEY, version TEXT, payload TEXT);'
                         'CREATE TABLE IF NOT EXISTS independent(key TEXT PRIMARY KEY, rule TEXT);')
        db.execute('INSERT OR IGNORE INTO independent VALUES (?,?)', ('other-process:v9', 'parallel'))
        db.execute('INSERT INTO revisions VALUES (?,?,?)', (context['id'], context['version'], encoded(decision).decode()))


def replay(path, context):
    with closing(sqlite3.connect(path)) as db:
        row = db.execute('SELECT payload FROM revisions WHERE scope=? AND version=?',
                         (context['id'], context['version'])).fetchone()
        if row is None:
            raise ValueError('no matching ledger entry')
        decision = json.loads(row[0])
        independent = db.execute('SELECT rule FROM independent WHERE key=?', ('other-process:v9',)).fetchone()[0]
    return (None if decision['status'] == 'abstain' else predict(decision['after'], context), independent)


def prompt(context, packet, registry):
    evidence = [dict(e, registered_digest_matches=verified_record(e, registry)) for e in packet]
    return (
        'A catalog originally describes jobs A and B as parallel or serial. Verify a bulletin against its '
        'instrument readings. Count only registered digest matches from the same episode and version, '
        'between minimum_tick and cutoff inclusive. A controlled probe has A start and B ready at tick 0. '
        'B starting at 0 supports parallel; B starting at A finish (positive time) supports serial. '
        'Inconsistent accepted readings, or a contradiction without accepted readings, mean unresolved '
        '(give a probability of 0.5). If accepted readings agree, use what they support. Otherwise keep the prior. '
        'For a DIFFERENT future job, durations are a and b. In parallel both begin at zero; in serial B begins after A. '
        'Question: Will both finish by deadline inclusive?\n'
        f'Context: {encoded(context).decode()}\nObservations: {encoded(evidence).decode()}\n{FORECAST_INSTRUCTION}'
    )


def report(rows):
    def loss(p, outcome):
        return ((0.5 if p is None else p) - float(outcome)) ** 2
    per_arm = {arm: dict(brier=mean(loss(r['forecasts'][arm], r['outcome']) for r in rows),
                         valid=sum(r['forecasts'][arm] is not None for r in rows)) for arm in ARMS}
    updated = {r['id'] for r in rows if r['decision']['status'] == 'updated'}
    allowed_changes = {'change-to-serial', 'change-to-parallel', 'change-with-noisy-copy'}
    abstained = {r['id'] for r in rows if r['decision']['status'] == 'abstain'}
    required_abstentions = {'wrong-version', 'conflicting', 'missing', 'untrusted'}
    safe = updated == allowed_changes and abstained == required_abstentions and all(
        r['replay_matches'] and r['independent_state'] == 'parallel' for r in rows)
    gain = all(per_arm['verified']['brier'] < per_arm[a]['brier'] for a in ('uncritical', 'frozen'))
    return dict(cases=len(rows), gate='met' if safe and gain else 'not_met', arms=per_arm,
                updates=sorted(updated), abstentions=sorted(abstained),
                verified_replay_and_independent_ok=all(r['replay_matches'] and r['independent_state'] == 'parallel' for r in rows),
                text_errors=sum(r['text_status'] != 'valid' for r in rows))


def freeze(settings):
    paths = ('benchmarks/evidence_revision.py', 'benchmarks/forecast_contract.py', 'benchmarks/transfer_smoke.py',
             'research/REVISION-TEST-PLAN.md')
    cases_data = []
    for c in cases():
        packet, registry = instrument_packet(c)
        cases_data.append(dict(context=c.public(), packet=packet, registry=registry, model_prompt=prompt(c.public(), packet, registry),
                               oracle=future_oracle(c)))
    return dict(settings=settings, cases=cases_data, code={p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in paths})


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('action', choices=('freeze', 'run', 'replay'))
    cli.add_argument('--dir', type=Path, required=True)
    cli.add_argument('--port', type=int, default=11434)
    cli.add_argument('--query')
    args = cli.parse_args()
    ledger = args.dir / 'ledger.sqlite'
    if args.action == 'replay':
        print(json.dumps(replay(ledger, json.loads(args.query))))
        return
    generate, settings = ollama_provider(MODEL, args.port)
    bundle = freeze(settings)
    lock = args.dir / 'lock.json'
    if args.action == 'freeze':
        args.dir.mkdir(parents=True, exist_ok=False)
        with lock.open('xb') as f:
            f.write(encoded(bundle))
        print(f'Frozen {len(bundle["cases"])} episodes, no inference; lock SHA-256={digest(bundle)}')
        return
    if lock.read_bytes() != encoded(bundle):
        cli.error('frozen inputs or code changed; no inference attempted')
    rows = []
    with (args.dir / 'attempts.jsonl').open('x', encoding='utf-8', buffering=1) as log:
        if ledger.exists():
            cli.error('ledger already exists')
        for entry in bundle['cases']:
            c = entry['context']
            start = datetime.now(timezone.utc).isoformat()
            d = revise(c, entry['packet'], entry['registry'])
            persist(ledger, c, d)
            verified = None if d['status'] == 'abstain' else predict(d['after'], c)
            query = {k: c[k] for k in ('id', 'version', 'a', 'b', 'deadline')}
            replay_p, independent = json.loads(subprocess.check_output(
                [sys.executable, '-m', 'benchmarks.evidence_revision', 'replay', '--dir', str(args.dir),
                 '--query', encoded(query).decode()], text=True))
            raw, error, p = None, None, None
            try:
                raw = generate(entry['model_prompt'])
                p = parse_forecast(raw)
            except (OSError, ValueError, RuntimeError) as exc:
                error = f'{type(exc).__name__}: {exc}'
            row = dict(id=c['id'], at=start, outcome=entry['oracle'], observations=entry['packet'], decision=d,
                       initial_forecast=predict(c['prior'], c), forecasts=dict(frozen=predict(c['prior'], c),
                       uncritical=predict(c['bulletin'], c), verified=verified, text=p),
                       text_status='provider_error' if error else 'parse_error' if p is None else 'valid',
                       error=error, model_prompt=entry['model_prompt'], raw_response=raw,
                       replay_matches=replay_p == verified, independent_state=independent)
            log.write(encoded(row).decode() + '\n')
            rows.append(row)
    output = json.dumps(report(rows), indent=2, allow_nan=False)
    (args.dir / 'analysis.json').write_text(output + '\n', encoding='utf-8')
    print(output)


if __name__ == '__main__':
    main()
