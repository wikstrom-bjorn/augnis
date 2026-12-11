"""Frozen synthetic reserve for the hand-authored mapping contrast."""

import argparse
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from statistics import mean
from typing import TypedDict


class FamilyResult(TypedDict):
    matched: int
    brier: dict[str, float] | None
    gains: dict[str, float] | None

from .forecast_contract import FORECAST_INSTRUCTION
from .transfer_smoke import ARMS, ollama_provider, run

FAMILIES = ('quorum', 'capacity', 'parity', 'reachability')
SOURCE = (
    'Source A: A guild ratifies a rule if enough members vote for it.\n'
    'Source B: A canning line ships only as many tins as both demand and its machine limit allow.\n'
    'Source C: Each flip reverses a coin; a second flip restores its prior face.\n'
    'Source D: A courier can deliver if at least one route remains open end to end.'
)
MODEL = 'qwen3.5:2b'
ROOT = Path(__file__).resolve().parents[1]
LOCK_FILES = ('benchmarks/transfer_reserve.py', 'benchmarks/transfer_smoke.py',
              'benchmarks/forecast_contract.py', 'research/TRANSFER-RESERVE-PLAN.md')


@dataclass(frozen=True)
class ReserveCase:
    id: str
    family: str
    facts: str
    question: str
    inputs: tuple[int, ...]

    @property
    def outcome(self):
        a, b, c = self.inputs
        if self.family == 'quorum':
            return a + b >= c
        if self.family == 'capacity':
            return min(a, b) >= c
        if self.family == 'parity':
            return (a + b + c) % 2 == 1
        if self.family == 'reachability':
            # After the first link of one route is cut, traverse the remaining links.
            edges = [(1, 3)] + [edge for enabled, edge in zip((a, b, c), ((0, 2), (2, 3), (0, 3))) if enabled]
            reached = {0}
            while (new := reached | {j for i, j in edges if i in reached}) != reached:
                reached = new
            return 3 in reached
        raise ValueError(f'unknown mechanism {self.family!r}')


def reserve_cases():
    templates = (
        ('quorum', ('reef monitoring alerts', 'studio access requests', 'municipal grant reviews', 'museum loan requests'),
         'A panel authorizes {name} if and only if it receives at least {c} endorsements. It already has {a} endorsements and receives {b} new endorsements from different panelists.',
         'Will the panel authorize the request now?', ((4, 2, 6), (4, 2, 7), (0, 3, 2), (7, 0, 8))),
        ('capacity', ('storage lockers', 'simulator seats', 'workshop vouchers', 'library tablets'),
         'A service allocates {name}, one per participating applicant. There are {a} applicants who will accept, and only {b} units are available. The service fills every request it can.',
         'Will at least {c} units be allocated?', ((9, 4, 5), (4, 9, 5), (7, 5, 5), (5, 7, 5))),
        ('parity', ('garden indicator', 'archive lamp', 'museum display', 'studio sign'),
         'The {name} is initially off. Each accepted command toggles the device, with no other changes. Three controllers issue {a}, {b} and {c} accepted commands respectively; all commands execute.',
         'Is the device on at the end?', ((2, 4, 1), (3, 2, 1), (1, 1, 1), (4, 1, 1))),
        ('reachability', ('water distribution network', 'board-game tunnel map', 'warehouse routing grid', 'toy tram map'),
         'A {name} has directed links. S to A has been cut, but A to T is open. S to B is {a}, B to T is {b}, and S to T is {c}. These are the only links.',
         'Can something travel from S to T after the cut?', ((1, 1, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1))),
    )
    cases = []
    for family, names, facts, question, inputs in templates:
        for idx, (name, values) in enumerate(zip(names, inputs), 1):
            a, b, c = values
            shown = tuple('open' if v else 'closed' for v in values) if family == 'reachability' else values
            cases.append(ReserveCase(f'{family}-{idx}', family,
                                     facts.format(name=name, a=shown[0], b=shown[1], c=shown[2]),
                                     question.format(c=c), values))
    return tuple(cases)


def prompt_for(case, arm):
    idx = FAMILIES.index(case.family)
    if arm == 'facts':
        mapping = 'No candidate mapping supplied.'
    elif arm in ('correct_mapping', 'wrong_mapping'):
        source = 'ABCD'[(idx + (arm == 'wrong_mapping')) % len(FAMILIES)]
        mapping = f'Candidate mapping: the target system has the same dependency rule as Source {source}.'
    else:
        raise ValueError(f'unknown arm {arm!r}')
    return (f'{SOURCE}\n\nTarget: {case.facts}\n\n{mapping}\n'
            'Treat candidate mappings as hypotheses; prefer the stated facts if they conflict.\n\n'
            f'{case.question}\n{FORECAST_INSTRUCTION}')


def analyze(rows):
    groups = {f: {} for f in FAMILIES}
    coverage = {arm: {'attempted': 0, 'valid': 0} for arm in ARMS}
    for row in rows:
        arm, p = row['arm'], row['probability']
        case = groups[row['family']].setdefault(row['case_id'], {'outcome': row['outcome']})
        if arm in case or row['outcome'] != case['outcome']:
            raise ValueError('duplicate arm or inconsistent outcome')
        case[arm] = p
        coverage[arm]['attempted'] += 1
        coverage[arm]['valid'] += p is not None
    controls = ('facts', 'wrong_mapping')
    per_family: dict[str, FamilyResult] = {}
    for family, cases in groups.items():
        matched = [c for c in cases.values() if all(c.get(arm) is not None for arm in ARMS)]
        scores = {a: mean((c[a] - c['outcome']) ** 2 for c in matched) for a in ARMS} if matched else None
        gains = {a: scores[a] - scores['correct_mapping'] for a in controls} if scores else None
        per_family[family] = dict(matched=len(matched), brier=scores, gains=gains)
    enough = all(f['matched'] >= 3 for f in per_family.values())
    scores_by_family = [f['brier'] for f in per_family.values() if f['brier'] is not None]
    macro = {a: mean(s[a] for s in scores_by_family) for a in ARMS} if len(scores_by_family) == len(FAMILIES) else None
    macro_gains = {a: macro[a] - macro['correct_mapping'] for a in controls} if macro else None
    wins = sum(f['gains'] is not None and all(x > 0 for x in f['gains'].values()) for f in per_family.values())
    positive = enough and wins >= 3 and macro_gains is not None and all(g >= 0.05 for g in macro_gains.values())
    return dict(decision='positive_signal' if positive else 'not_met' if enough else 'insufficient_coverage',
                coverage=coverage, families=per_family, macro_brier=macro, macro_gains=macro_gains,
                families_beating_both=wins, constant_50_macro_brier=0.25 if macro else None)


def freeze_payload(cases, settings):
    return {
        'study': 'transfer-reserve-v1', 'settings': settings,
        'files': {path: hashlib.sha256((ROOT / path).read_bytes()).hexdigest() for path in LOCK_FILES},
        'cases': [dict(asdict(c), inputs=list(c.inputs), outcome=c.outcome,
                       prompts={arm: prompt_for(c, arm) for arm in ARMS}) for c in cases],
    }


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('action', choices=('freeze', 'run'))
    cli.add_argument('--lock', type=Path, required=True)
    cli.add_argument('--output', type=Path)
    cli.add_argument('--port', type=int, default=11434)
    args = cli.parse_args()
    if args.action == 'run' and args.output is None:
        cli.error('--output is required for run')
    generate, settings = ollama_provider(MODEL, args.port)
    cases = reserve_cases()
    payload = freeze_payload(cases, settings)
    if args.action == 'freeze':
        args.lock.parent.mkdir(parents=True, exist_ok=True)
        with args.lock.open('x', encoding='utf-8') as file:
            json.dump(dict(frozen_at=datetime.now(timezone.utc).isoformat(), payload=payload), file,
                      ensure_ascii=False, indent=2)
        print(f'Frozen {len(cases)} cases, no inference: {args.lock}')
        return
    locked = args.lock.read_bytes()
    if json.loads(locked)['payload'] != payload:
        cli.error('the candidate no longer matches the frozen protocol; no inference attempted')
    settings['lock_sha256'] = hashlib.sha256(locked).hexdigest()
    run(args.output, cases, generate, settings, prompt_builder=prompt_for, study=payload['study'])
    rows = [json.loads(line) for line in (args.output / 'attempts.jsonl').read_text(encoding='utf-8').splitlines()]
    result = json.dumps(analyze(rows), indent=2)
    (args.output / 'reserve-analysis.json').write_text(result + '\n', encoding='utf-8')
    print(result)


if __name__ == '__main__':
    main()
