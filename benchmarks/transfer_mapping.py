"""Frozen hidden-binding comparison over supplied typed knowledge graphs."""

import argparse
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from fractions import Fraction
from pathlib import Path
from statistics import mean
from urllib.request import build_opener, ProxyHandler, Request
import hashlib
import json
import random

from augnis.graph import Concept, KnowledgeGraph, Relation, RelationType
from augnis.mapping import typed_bindings
from .transfer_execution import Case, evaluate, worlds
from .transfer_smoke import ollama_provider

ROOT = Path(__file__).resolve().parents[1]
ROLES = ('r1', 'r2', 'r3', 'r4')
FIELDS = ('A', 'B', 'C', 'D')
MODEL = 'qwen3.5:2b'
SOURCE = {
    'M1': ('A pottery workshop balances two contributions against a deduction and a requirement.',
           ((0, 1, 'supports'), (1, 2, 'precedes'), (2, 3, 'modulates')),
           ['gt', ['sub', ['add', 'r1', 'r2'], 'r3'], 'r4']),
    'M2': ('A ski station compares a larger exposure to the allowance that remains.',
           ((0, 2, 'precedes'), (1, 2, 'modulates'), (2, 3, 'supports')),
           ['gt', ['max', 'r1', 'r2'], ['sub', 'r3', 'r4']]),
    'M3': ('A printing line is restricted by a bottleneck and must match a residual order.',
           ((0, 1, 'modulates'), (0, 2, 'supports'), (2, 3, 'precedes')),
           ['eq', ['sub', 'r3', 'r4'], ['sub', 'r1', ['max', 0, ['sub', 'r1', 'r2']]]]),
}
SCHEMA = {'type': 'object', 'properties': {
    'rule': {'type': 'string', 'enum': [*SOURCE, 'none']},
    'roles': {'type': 'array', 'items': {'type': 'string', 'enum': list(FIELDS)}, 'maxItems': 4},
}, 'required': ['rule', 'roles'], 'additionalProperties': False}


@dataclass(frozen=True)
class Target:
    id: str
    description: str
    edges: tuple[tuple[str, str, str], ...]
    variables: tuple[tuple[int, int, int], ...]
    answer: tuple[str, tuple[str, ...]] | None


def targets():
    rng = random.Random(2027)
    descriptions = ('A reef sensor station issuing reports.', 'A municipal record migration.',
                    'A board game with changing scores.', 'An astronomy observation schedule.',
                    'A seed archive with storage rules.', 'A kitchen order dashboard.',
                    'A library lending counter.', 'A music studio queue.', 'A building maintenance roster.')
    inputs = ((2, 7, 3), (1, 4, 6), (3, 8, 8), (2, 6, 4))
    result = []
    for i, description in enumerate(descriptions):
        rule = tuple(SOURCE)[i % len(SOURCE)]
        binding = tuple(rng.sample(FIELDS, k=len(FIELDS)))
        edges = tuple(sorted((binding[a], binding[b], rel) for a, b, rel in SOURCE[rule][1]))
        variables = tuple(inputs[(j + i) % len(FIELDS)] for j in range(len(FIELDS)))
        result.append(Target(f'T{i+1:02}', description, edges, variables, (rule, binding)))
    result.extend((
        Target('T10', 'A pottery workshop with peer control.',
               (('A', 'B', 'supports'), ('B', 'C', 'precedes'), ('C', 'D', 'contradicts')), inputs, None),
        Target('T11', 'A ski station with a ring of dependent activities.',
               (('A', 'B', 'precedes'), ('B', 'C', 'precedes'), ('C', 'D', 'precedes'), ('D', 'A', 'precedes')), inputs, None),
        Target('T12', 'A printing line where three identical roles report to one controller.',
               (('A', 'D', 'supports'), ('B', 'D', 'supports'), ('C', 'D', 'supports')), inputs, None),
    ))
    return tuple(result)


def make_graph(path, data):
    g = KnowledgeGraph(path)

    def insert(domain, nodes, edges):
        for n in nodes:
            g.add_concept(Concept(f'{domain}:{n}', n, domain, 'role'))
        for a, b, rel in edges:
            g.add_relation(Relation(f'{domain}:{a}', f'{domain}:{b}', RelationType(rel)))

    for id_, (_, edges, _) in SOURCE.items():
        insert(id_, ROLES, [(ROLES[a], ROLES[b], rel) for a, b, rel in edges])
    for t in data:
        insert(t.id, FIELDS, t.edges)
    return g


def structural(graph, target_id):
    target_nodes = tuple(f'{target_id}:{n}' for n in FIELDS)
    matches = []
    for rule in SOURCE:
        roles = tuple(f'{rule}:{r}' for r in ROLES)
        matches.extend((rule, tuple(n.rsplit(':', 1)[-1] for n in assignment))
                       for assignment in typed_bindings(graph, roles, target_nodes))
    return (matches[0] if len(matches) == 1 else None), len(matches)


def forecast(target, selection):
    if selection is None:
        return None
    rule, binding = selection
    return sum((weight for values, weight in worlds(Case(target.id, 'unused', target.variables))
                if evaluate(SOURCE[rule][2], {r: values[FIELDS.index(f)] for r, f in zip(ROLES, binding)})), Fraction(0))


def oracle(target):
    if target.answer is None:
        return None
    rule, binding = target.answer
    result = Fraction(0)
    for values, weight in worlds(Case(target.id, 'unused', target.variables)):
        a, b, c, d = (values[FIELDS.index(f)] for f in binding)
        hit = (a + b > c + d if rule == 'M1' else max(a, b) + d > c if rule == 'M2' else min(a, b) + d == c)
        if hit:
            result += weight
    return result


def parse_mapping(raw):
    def unique(pairs):
        result = dict(pairs)
        if len(result) != len(pairs):
            raise ValueError('duplicate key')
        return result
    try:
        value = json.loads(raw, object_pairs_hook=unique)
    except (ValueError, RecursionError):
        return 'parse_error', None
    if not isinstance(value, dict) or set(value) != {'rule', 'roles'}:
        return 'parse_error', None
    rule, roles = value['rule'], value['roles']
    if rule == 'none' and roles == []:
        return 'abstain', None
    if isinstance(rule, str) and rule in SOURCE and isinstance(roles, list) and len(roles) == 4 and all(
            isinstance(x, str) for x in roles) and set(roles) == set(FIELDS):
        return 'mapped', (rule, tuple(roles))
    return 'parse_error', None


def text_prompt(t):
    def statements(edges):
        return ' '.join(f'{a} {rel} {b}.' for a, b, rel in edges)
    sources = '\n'.join(f'{k}: {d} {statements((ROLES[a], ROLES[b], rel) for a, b, rel in e)}'
                        for k, (d, e, _) in SOURCE.items())
    return (f'Match the target to a source only if all directed typed relations match exactly under a unique '
            f'one-to-one renaming. Preserve the edge direction and relation word.\nSources:\n{sources}\nTarget:\n'
            f'{t.description} {statements(t.edges)}\nReturn only JSON with keys rule and roles. '
            'Put the target IDs in source order r1, r2, r3, r4. '
            'If no unique match exists, return {"rule":"none","roles":[]}.')


def analyze(rows):
    summary = {}
    for arm in ('structure', 'text', 'shuffle'):
        results = [r for r in rows if r['arm'] == arm]
        infit = [r for r in results if r['expected'] is not None]
        nofit = [r for r in results if r['expected'] is None]
        summary[arm] = dict(
            mappings_correct=sum(r['selection'] == r['expected'] for r in infit), in_library=len(infit),
            abstained_no_fit=sum(r['status'] == 'abstain' for r in nofit), no_fit=len(nofit),
            parse_errors=sum(r['status'] == 'parse_error' for r in results),
            provider_errors=sum(r['status'] == 'provider_error' for r in results),
            mse=mean(((0.5 if r['p'] is None else float(Fraction(r['p']))) - float(Fraction(r['oracle']))) ** 2 for r in infit),
        )
    s = summary['structure']
    positive = s['mappings_correct'] >= 8 and s['abstained_no_fit'] == 3 and all(
        s['mappings_correct'] > summary[a]['mappings_correct'] and s['mse'] < summary[a]['mse'] for a in ('text', 'shuffle'))
    return {'decision': 'positive_signal' if positive else 'not_met', 'arms': summary}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('action', choices=('freeze', 'run'))
    cli.add_argument('--dir', type=Path, required=True)
    cli.add_argument('--port', type=int, default=11434)
    args = cli.parse_args()
    _, settings = ollama_provider(MODEL, args.port)
    request_spec = {**{k: settings[k] for k in ('model', 'stream', 'think', 'options')}, 'format': SCHEMA}
    data = targets()
    paths = ('benchmarks/transfer_mapping.py', 'augnis/mapping.py', 'augnis/graph.py',
             'benchmarks/transfer_execution.py', 'benchmarks/transfer_smoke.py', 'research/TRANSFER-MAPPING-PLAN.md')
    bundle = json.dumps(dict(sources=SOURCE, targets=[dict(asdict(t), prompt=text_prompt(t), oracle=str(oracle(t))) for t in data],
                             model_digest=settings['model_digest'], ollama_version=settings['ollama_version'],
                             request_spec=request_spec, shuffle_seed=109,
                             hashes={p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in paths}),
                        indent=2, sort_keys=True, allow_nan=False).encode()
    lock = args.dir / 'lock.json'
    if args.action == 'freeze':
        args.dir.mkdir(parents=True, exist_ok=False)
        with lock.open('xb') as f:
            f.write(bundle)
        print(f'Frozen {len(data)} cases without inference, SHA-256={hashlib.sha256(bundle).hexdigest()}')
        return
    if lock.read_bytes() != bundle:
        cli.error('frozen inputs or code changed; no inference attempted')
    opener = build_opener(ProxyHandler({}))
    rng = random.Random(109)
    rows = []
    with (args.dir / 'attempts.jsonl').open('x', encoding='utf-8', buffering=1) as log:
        graph = make_graph(args.dir / 'graph', data)
        for t in data:
            choice, count = structural(graph, t.id)
            random_choice = (rng.choice(tuple(SOURCE)), tuple(rng.sample(FIELDS, k=len(FIELDS))))
            at = datetime.now(timezone.utc).isoformat()
            raw, error, text_choice = None, None, None
            try:
                request = Request(f'http://127.0.0.1:{args.port}/api/generate',
                                  data=json.dumps(dict(request_spec, prompt=text_prompt(t))).encode(),
                                  headers={'Content-Type': 'application/json'})
                with opener.open(request, timeout=120) as response:
                    raw = json.load(response).get('response')
                if not isinstance(raw, str):
                    raise ValueError('provider did not return a response string')
                status, text_choice = parse_mapping(raw)
            except (OSError, ValueError, RuntimeError) as exc:
                error, status = f'{type(exc).__name__}: {exc}', 'provider_error'
            for arm, selected, state in (('structure', choice, 'mapped' if choice else 'abstain'),
                                         ('text', text_choice, status), ('shuffle', random_choice, 'mapped')):
                p, exact = forecast(t, selected), oracle(t)
                r = dict(target=t.id, arm=arm, status=state, selection=selected, expected=t.answer,
                         oracle=str(exact) if exact is not None else None, p=str(p) if p is not None else None,
                         at=at, prompt=text_prompt(t) if arm == 'text' else None, raw_response=raw if arm == 'text' else None,
                         error=error if arm == 'text' else None, structural_matches=count if arm == 'structure' else None)
                rows.append(r)
                log.write(json.dumps(r, ensure_ascii=False, allow_nan=False) + '\n')
    result = json.dumps(analyze(rows), indent=2, allow_nan=False)
    (args.dir / 'analysis.json').write_text(result + '\n', encoding='utf-8')
    print(result)


if __name__ == '__main__':
    main()
