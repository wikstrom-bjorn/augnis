"""Frozen experiment: execute a supplied mapping versus describe it to a model."""

import argparse
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from fractions import Fraction
import hashlib
from itertools import product
import json
from math import prod
import operator
from pathlib import Path
from statistics import mean

from .forecast_contract import FORECAST_INSTRUCTION, parse_forecast
from .transfer_smoke import ollama_provider

ROOT = Path(__file__).resolve().parents[1]
MODEL = 'qwen3.5:2b'
ROLES = ('r1', 'r2', 'r3', 'r4')
FIELDS = ('A', 'B', 'C', 'D')
RULES = {
    'streak': ['and', ['eq', 'r4', 1], ['or', ['and', ['eq', 'r1', 1], ['eq', 'r2', 1]],
                                                ['and', ['eq', 'r2', 1], ['eq', 'r3', 1]]]],
    'race': ['lt', ['add', 'r1', 'r2'], ['add', 'r3', 'r4']],
    'overflow': ['or', ['gt', ['add', 'r1', 'r2'], 'r4'],
                 ['gt', ['add', ['max', 0, ['sub', ['add', 'r1', 'r2'], 'r3']], 1], 'r4']],
}
DESCRIPTIONS = {
    'streak': ('In the target, A, B and C are the first three trial results in order, and D is an enable flag. '
               '1 means success for a trial and enabled for the flag. Question: Does activation occur?'),
    'race': ('In the target, A and B are the two stage durations of team X; C and D those of team Y. '
             'Both teams start together. Question: Does X finish strictly before Y?'),
    'overflow': ('In the target, A is starting inventory, B is the first arrival, C is a requested removal '
                 'after the first arrival (remove up to what is available), and D is the safe capacity. '
                 'One additional item arrives after the removal. Question: Is capacity exceeded '
                 'immediately after either arrival?'),
}


@dataclass(frozen=True)
class Case:
    id: str
    family: str
    # (first value, second value, integer weight of first out of ten)
    variables: tuple[tuple[int, int, int], ...]


def cases():
    weights = ((2, 4, 7, 5), (7, 2, 6, 8), (4, 9, 3, 6), (8, 6, 2, 4))
    variants = {
        'streak': [((0, 1),) * 4] * 4,
        'race': [((1, 4), (2, 5), (1, 3), (3, 6)),
                 ((2, 6), (1, 3), (2, 4), (1, 5)),
                 ((1, 3), (1, 6), (3, 7), (1, 3)),
                 ((3, 5), (2, 4), (2, 5), (1, 6))],
        'overflow': [((1, 4), (2, 5), (1, 4), (4, 7)),
                     ((2, 4), (1, 5), (1, 6), (3, 8)),
                     ((1, 3), (2, 4), (1, 5), (4, 6)),
                     ((2, 5), (1, 3), (0, 4), (4, 7))],
    }
    return tuple(Case(f'{fam}-{i + 1}', fam, tuple((*pair, w) for pair, w in zip(v, weights[i])))
                 for fam, configs in variants.items() for i, v in enumerate(configs))


def worlds(case):
    choices = [[(lo, w), (hi, 10 - w)] for lo, hi, w in case.variables]
    for world in product(*choices):
        yield tuple(x for x, _ in world), Fraction(prod(w for _, w in world), 10 ** len(choices))


OPS = {'eq': operator.eq, 'add': operator.add, 'sub': operator.sub, 'lt': operator.lt,
       'gt': operator.gt, 'max': max, 'and': operator.and_, 'or': operator.or_}


def evaluate(tree, bindings):
    if isinstance(tree, str):
        return bindings[tree]
    if isinstance(tree, int):
        return tree
    op, *args = tree
    return OPS[op](*(evaluate(arg, bindings) for arg in args))


def execute(case, *, reverse=False):
    result = Fraction(0)
    for values, weight in worlds(case):
        bindings = dict(zip(ROLES, reversed(values) if reverse else values))
        if evaluate(RULES[case.family], bindings):
            result += weight
    return result


def oracle(case):
    result = Fraction(0)
    # Independent state-transition implementation; does not consult the expression trees.
    for (a, b, c, d), weight in worlds(case):
        if case.family == 'streak':
            streak = 0
            hit = False
            for trial in (a, b, c):
                streak = streak + 1 if trial else 0
                if streak == 2 and d:
                    hit = True
        elif case.family == 'race':
            x, y = [a, b], [c, d]
            while x and y:
                for queue in (x, y):
                    queue[0] -= 1
                    if queue[0] == 0:
                        queue.pop(0)
            hit = not x and bool(y)
        elif case.family == 'overflow':
            inventory, peak = a, None
            for delta in (b, -c, 1):
                inventory = max(0, inventory + delta)
                if delta > 0:
                    peak = inventory if peak is None else max(inventory, peak)
            hit = peak is not None and peak > d
        else:
            raise ValueError(f'unknown family {case.family!r}')
        if hit:
            result += weight
    return result


def prompt(case):
    quantities = ' '.join(f'{name}: value {a} with weight {w}/10 or value {b} with weight {10 - w}/10.'
                          for name, (a, b, w) in zip(FIELDS, case.variables))
    return (
        'The four target variables are sampled independently. Calculate the probability that the supplied '
        'rule evaluates to true. Use the specified binding. Prefix operators in the rule have their ordinary '
        'meanings (lt and gt are strict, eq is equality).\n'
        f'{DESCRIPTIONS[case.family]}\n{quantities}\n'
        'Mapping: r1=A, r2=B, r3=C, r4=D.\n'
        f'Rule: {json.dumps(RULES[case.family])}\n{FORECAST_INSTRUCTION}'
    )


def score(rows):
    arms = ('prompt_only', 'symbolic', 'reversed_binding')
    groups = {f: [r for r in rows if r['family'] == f and r['prompt_only'] is not None] for f in RULES}
    per_family = {f: {a: mean((r[a] - r['oracle']) ** 2 for r in group) for a in arms} if group else None
                  for f, group in groups.items()}
    scored = [s for s in per_family.values() if s is not None]
    macro = {a: mean(s[a] for s in scored) for a in arms} if len(scored) == len(RULES) else None
    max_error = max(abs(r['symbolic'] - r['oracle']) for r in rows)
    wins = sum(s['symbolic'] < s['prompt_only'] for s in scored)
    gain = macro['prompt_only'] - macro['symbolic'] if macro else None
    enough = all(len(g) >= 3 for g in groups.values())
    positive = max_error <= 1e-12 and wins >= 2 and gain is not None and gain >= 0.01
    return dict(decision='insufficient_coverage' if not enough else 'positive_signal' if positive else 'not_met',
                cases=len(rows), matched={f: len(g) for f, g in groups.items()}, family_mse=per_family,
                macro_mse=macro, improvement=gain, family_wins=wins, max_symbolic_absolute_error=max_error,
                constant_50_macro_mse=mean(mean((0.5 - r['oracle']) ** 2 for r in g) for g in groups.values()) if macro else None,
                model_status=dict(valid=sum(r['prompt_only'] is not None for r in rows),
                                  parse_error=sum(r.get('status') == 'parse_error' for r in rows),
                                  provider_error=sum(r.get('status') == 'provider_error' for r in rows)))


def fingerprint(settings):
    files = ('benchmarks/transfer_execution.py', 'benchmarks/transfer_smoke.py', 'benchmarks/forecast_contract.py',
             'research/TRANSFER-EXECUTION-PLAN.md')
    bundle = {'files': {p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in files}, 'settings': settings,
              'cases': [dict(asdict(c), prompt=prompt(c), rule=RULES[c.family], oracle=str(oracle(c))) for c in cases()]}
    return json.dumps(bundle, sort_keys=True, indent=2, allow_nan=False).encode()


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('action', choices=('freeze', 'run'))
    cli.add_argument('--dir', type=Path, required=True)
    cli.add_argument('--port', type=int, default=11434)
    args = cli.parse_args()
    generate, settings = ollama_provider(MODEL, args.port)
    bundle = fingerprint(settings)
    lock = args.dir / 'lock.json'
    if args.action == 'freeze':
        args.dir.mkdir(parents=True, exist_ok=False)
        with lock.open('xb') as f:
            f.write(bundle)
        print(f'Frozen {len(cases())} cases without model inference, SHA-256={hashlib.sha256(bundle).hexdigest()}')
        return
    if bundle != lock.read_bytes():
        cli.error('frozen inputs or code changed; no inference attempted')
    records = []
    with (args.dir / 'attempts.jsonl').open('x', encoding='utf-8', buffering=1) as log:
        for c in cases():
            started = datetime.now(timezone.utc).isoformat()
            actual_prompt = prompt(c)
            raw, error = None, None
            try:
                raw = generate(actual_prompt)
            except (OSError, ValueError, RuntimeError) as exc:
                error = f'{type(exc).__name__}: {exc}'
            p = None if raw is None else parse_forecast(raw)
            exact, symbolic, reverse = oracle(c), execute(c), execute(c, reverse=True)
            row = dict(id=c.id, family=c.family, prompt=actual_prompt, raw_response=raw, at=started,
                       status='provider_error' if error else 'parse_error' if p is None else 'valid', error=error,
                       prompt_only=p, oracle=float(exact), symbolic=float(symbolic), reversed_binding=float(reverse),
                       fractions=[str(exact), str(symbolic), str(reverse)])
            records.append(row)
            log.write(json.dumps(row, ensure_ascii=False, allow_nan=False) + '\n')
    report = json.dumps(score(records), indent=2, allow_nan=False)
    (args.dir / 'analysis.json').write_text(report + '\n', encoding='utf-8')
    print(report)


if __name__ == '__main__':
    main()
