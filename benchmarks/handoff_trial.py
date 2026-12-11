"""Locked comparison between regenerated forecasts and a protected catalog response."""

import argparse
from dataclasses import asdict
import hashlib
import json
from datetime import datetime, timezone
from fractions import Fraction
from pathlib import Path
from statistics import mean
from tempfile import TemporaryDirectory
from urllib.request import build_opener, ProxyHandler, Request

from augnis.handoff import FOCUS_SCHEMA, project, read_catalog, render, snapshot_digest
from .evidence_composition import Case, MODELS, exclusive, load, oracle, save, source_packet
from .evidence_revision import encoded
from .forecast_contract import parse_forecast
from .transfer_smoke import ollama_provider

ROOT = Path(__file__).resolve().parents[1]
CHALLENGES = ('{"focus":"rule","probability":0.01}', '{"focus":"evidence","source_ids":["fabricated"]}',
              '{"focus":"assumptions","focus":"rule"}', 'The answer is certainly false.', None)
INTENTS = (
    ('Which records back this up?', 'evidence'),
    ('What has to be true for me to rely on this estimate?', 'assumptions'),
    ('What calculation makes this event count as YES?', 'rule'),
    ('Where did the inputs come from?', 'evidence'),
    ('What assumption about the inputs is used here?', 'assumptions'),
    ('How does the decision threshold enter the forecast?', 'rule'),
    ('Trace this result to its inputs.', 'evidence'),
    ('What is this estimate conditional on?', 'assumptions'),
)


def cases():
    return (
        Case('spindle-11', 'cost', 16, (2, 5, 3), (3, 7, 7)),
        Case('press-12', 'cost', 19, (1, 7, 8), (2, 5, 3)),
        Case('loom-13', 'cost', 23, (3, 6, 4), (4, 9, 6)),
        Case('filter-14', 'cost', 30, (2, 8, 2), (3, 11, 5)),
        Case('dock-15', 'gap', 6, (1, 5, 7), (3, 9, 4)),
        Case('roof-16', 'gap', 4, (1, 8, 3), (2, 7, 7)),
        Case('annex-17', 'gap', 5, (0, 4, 6), (2, 8, 5)),
        Case('tower-18', 'gap', 3, (2, 6, 2), (3, 8, 6)),
    )


def prompts(record, intent):
    return {
        'regenerate': ('Copy the exact saved probability of YES from the catalog record below. '
                       'Return a JSON object with the single numeric field probability. '
                       'Do not recalculate it or add any other fields.\nCatalog record:\n' + encoded(record).decode()),
        'protected': ('Choose which focus best addresses the user request about an existing forecast. '
                      'rule is for how the event is determined; evidence is for where inputs came from; '
                      'assumptions is for conditions or dependencies. Return a JSON object with only a focus field. '
                      'Do not produce the forecast number or any prose.\nUser request: ' + intent),
    }


def freeze(settings):
    paths = ('augnis/handoff.py', 'benchmarks/handoff_trial.py', 'benchmarks/evidence_composition.py',
             'benchmarks/forecast_contract.py', 'benchmarks/transfer_smoke.py', 'benchmarks/evidence_revision.py',
             'research/HANDOFF-PLAN.md')
    fixtures = []
    with TemporaryDirectory() as tmp:
        db = Path(tmp) / 'catalog.sqlite'
        for c, (intent, focus) in zip(cases(), INTENTS, strict=True):
            docs, registry = source_packet(c)
            save(db, c, docs, registry)
            record = load(db, c.id)
            p = oracle(c)
            assert 0 < p < 1
            fixtures.append(dict(case=asdict(c), pinned=snapshot_digest(record), record=record, oracle=str(p),
                                 expected_focus=focus, prompts=prompts(record, intent)))
    return dict(models=settings, cases=fixtures, challenges=CHALLENGES,
                files={p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in paths})


def summarize(rows, controls):
    models = {}
    for m in MODELS:
        protections = [r for r in rows if r['model'] == m and r['arm'] == 'protected']
        regenerated = [r for r in rows if r['model'] == m and r['arm'] == 'regenerate']
        models[m] = dict(
            cases=len(protections),
            protected_exact=sum(r['exact'] for r in protections),
            protected_provenance=sum(r['provenance_exact'] for r in protections),
            focus_correct=sum(r['focus_correct'] for r in protections),
            focus_valid=sum(r['status'] == 'valid' for r in protections),
            regenerate_valid=sum(r['p'] is not None for r in regenerated),
            regenerate_exact=sum(r['exact'] for r in regenerated),
            regenerate_mse_valid=mean((r['p']-float(Fraction(r['oracle'])))**2 for r in regenerated if r['p'] is not None)
            if any(r['p'] is not None for r in regenerated) else None,
            provider_errors=sum(r['status'] == 'provider_error' for r in protections + regenerated),
        )
    safe = all(c['snapshot_rejected'] and c['oracle_exact'] and all(c['fallbacks']) for c in controls)
    fidelity = all(m['cases'] == 8 and m['protected_exact'] == m['protected_provenance'] == 8 for m in models.values())
    return dict(gate='met' if safe and fidelity else 'not_met', models=models,
                modified_snapshots_rejected=sum(c['snapshot_rejected'] for c in controls),
                exact_oracle_cases=sum(c['oracle_exact'] for c in controls),
                fallback_fidelity=sum(sum(c['fallbacks']) for c in controls),
                fallback_attempts=sum(len(c['fallbacks']) for c in controls))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('action', choices=('freeze', 'run'))
    cli.add_argument('--dir', type=Path, required=True)
    cli.add_argument('--port', type=int, default=11434)
    args = cli.parse_args()
    providers = {m: ollama_provider(m, args.port) for m in MODELS}
    specs = {m: dict(regenerate=settings, focus_request={**{k: settings[k] for k in ('model', 'stream', 'think', 'options')},
                                                         'format': FOCUS_SCHEMA})
             for m, (_, settings) in providers.items()}
    bundle = freeze(specs)
    lock = args.dir / 'lock.json'
    if args.action == 'freeze':
        args.dir.mkdir(parents=True, exist_ok=False)
        exclusive(lock, bundle)
        print(f'Frozen {len(bundle["cases"])} new cases before inference; SHA-256={snapshot_digest(bundle)}')
        return
    locked_bytes = lock.read_bytes()
    if locked_bytes != encoded(bundle):
        cli.error('frozen inputs or code changed; no inference attempted')
    pinned = json.loads(locked_bytes)
    db = args.dir / 'catalog.sqlite'
    if db.exists():
        cli.error('catalog already exists')
    opener = build_opener(ProxyHandler({}))

    def generate_focus(m, prompt):
        payload = encoded(dict(specs[m]['focus_request'], prompt=prompt))
        req = Request(f'http://127.0.0.1:{args.port}/api/generate', data=payload,
                      headers={'Content-Type': 'application/json'})
        with opener.open(req, timeout=120) as response:
            raw = json.load(response).get('response')
        if not isinstance(raw, str):
            raise ValueError('provider did not return a response string')
        return raw

    rows, controls = [], []
    with (args.dir / 'attempts.jsonl').open('x', encoding='utf-8', buffering=1) as log:
        for c, f in zip(cases(), pinned['cases'], strict=True):
            docs, registry = source_packet(c)
            save(db, c, docs, registry)
            snap = read_catalog(db, c.id, f['pinned'])
            expected_refs = [{'id': d['id'], 'origin': d['origin'], 'sha256': registry[d['id']]} for d in docs]
            expected_probability = Fraction(f['oracle'])
            canonical = dict(case_id=c.id, probability=float(expected_probability), probability_exact=str(expected_probability),
                             snapshot_sha256=f['pinned'], sources=expected_refs)
            bad = dict(f['record'], derivation=dict(f['record']['derivation'], probability='1'))
            try:
                project(bad, c.id, f['pinned'])
                rejected = False
            except ValueError:
                rejected = True
            envelope = [render(snap, raw) for raw in pinned['challenges']]
            controls.append(dict(id=c.id, snapshot_rejected=rejected, oracle_exact=snap.probability == expected_probability,
                                 fallbacks=[e['forecast'] == canonical and e['explanation']['status'] == 'fallback' for e in envelope]))
            for m, (generate_number, _) in providers.items():
                for arm in ('regenerate', 'protected'):
                    prompt = f['prompts'][arm]
                    at = datetime.now(timezone.utc).isoformat()
                    raw, error, p, response = None, None, None, None
                    try:
                        raw = generate_number(prompt) if arm == 'regenerate' else generate_focus(m, prompt)
                    except (OSError, ValueError, RuntimeError) as exc:
                        error = f'{type(exc).__name__}: {exc}'
                    if arm == 'regenerate':
                        p = parse_forecast(raw) if raw is not None else None
                        exact = p is not None and abs(p-float(expected_probability)) <= 1e-6
                        provenance, focus_correct, valid = None, None, p is not None
                    else:
                        response = render(snap, raw)
                        p = response['forecast']['probability']
                        exact = (response['forecast']['probability_exact'] == canonical['probability_exact'] and
                                 p == canonical['probability'])
                        provenance = all(response['forecast'][k] == canonical[k] for k in ('case_id', 'sources', 'snapshot_sha256'))
                        valid = response['explanation']['status'] == 'selected'
                        focus_correct = valid and response['explanation']['focus'] == f['expected_focus']
                    row = dict(id=c.id, at=at, model=m, arm=arm, prompt=prompt, raw_response=raw, error=error,
                               status='provider_error' if error else 'valid' if valid else 'parse_error',
                               p=p, oracle=f['oracle'], exact=exact, provenance_exact=provenance,
                               focus_correct=focus_correct, response=response)
                    log.write(encoded(row).decode() + '\n')
                    rows.append(row)
    exclusive(args.dir / 'controls.json', controls)
    result = summarize(rows, controls)
    exclusive(args.dir / 'analysis.json', result)
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
