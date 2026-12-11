"""Official PrOntoQA-OOD items, local held-out unary proof-certificate pilot."""

import argparse
from collections import Counter, deque
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import random
import re
from urllib.request import build_opener, ProxyHandler, Request
import zipfile

from augnis.graph import Concept, KnowledgeGraph, Relation, RelationType
from .evidence_composition import exclusive
from .evidence_revision import encoded
from .transfer_smoke import ollama_provider

ROOT = Path(__file__).resolve().parents[1]
MODELS = ('qwen3.5:2b', 'twil-8b-balanced:latest')
ARCHIVE_SHA256 = '0becba04e1e1eb80593709c6a3db2a46badd5587a29587ffaeb68ed5068c9de9'
SOURCE_COMMIT = '0a6412b6fddf46324a1cb96e066dd7b3d89b87d6'
SENTENCE = re.compile(r'(?:(Every|Each) ([a-z]+) is|([A-Za-z]+) (is|are)) ((?:not )?(?:an? )?[a-z]+)')
SCHEMA = {'type': 'object', 'properties': {'premise_ids': {'type': 'array', 'minItems': 1, 'maxItems': 6,
                                                         'items': {'type': 'integer', 'minimum': 1}}},
          'required': ['premise_ids'], 'additionalProperties': False}


@dataclass(frozen=True)
class Parsed:
    premises: tuple[str, ...]
    facts: tuple[tuple[int, str], ...]
    rules: tuple[tuple[int, str, str], ...]
    goal: str


def predicate(value):
    sign = 'not ' if value.startswith('not ') else ''
    value = value.removeprefix('not ').removeprefix('a ').removeprefix('an ')
    if value.endswith('puses'):
        value = value[:-2]
    return sign + value


def parse(facts, query):
    premises = tuple(facts.strip().removesuffix('.').split('. '))
    parsed_goal = SENTENCE.fullmatch(query.removeprefix('Prove: ').removesuffix('.'))
    if not query.startswith('Prove: ') or parsed_goal is None or parsed_goal[4] != 'is':
        raise ValueError(f'not a supported unary query: {query}')
    named = parsed_goal[3]
    atoms, rules = [], []
    for i, sentence in enumerate(premises, 1):
        m = SENTENCE.fullmatch(sentence)
        if m is None:
            raise ValueError(f'not a supported unary premise: {sentence}')
        rhs = predicate(m[5])
        if m[1] or m[4] == 'are':
            rules.append((i, predicate((m[2] or m[3]).lower()), rhs))
        elif m[3] == named:
            atoms.append((i, rhs))
    return Parsed(premises, tuple(atoms), tuple(rules), predicate(parsed_goal[5]))


def checked(parsed, certificate):
    if certificate is None or not 1 <= len(certificate) <= 6 or not all(
            type(i) is int and 1 <= i <= len(parsed.premises) for i in certificate) or len(set(certificate)) != len(certificate):
        return False
    selected = set(certificate)
    active = {atom for i, atom in parsed.facts if i in selected}
    while True:
        new = active | {b for i, a, b in parsed.rules if i in selected and a in active}
        if new == active:
            return parsed.goal in new
        active = new


def forward_certificate(parsed):
    paths = {atom: [i] for i, atom in reversed(parsed.facts)}
    frontier = list(paths)
    while frontier:
        if parsed.goal in paths:
            return paths[parsed.goal]
        following = []
        for i, a, b in parsed.rules:
            if a in frontier and b not in paths:
                paths[b] = paths[a] + [i]
                following.append(b)
        frontier = following
    return None


def graph_certificate(parsed, path):
    graph = KnowledgeGraph(path)
    for node in sorted({p for _, p in parsed.facts} | {r for _, a, b in parsed.rules for r in (a, b)} | {parsed.goal}):
        graph.add_concept(Concept(node, node, 'prontoqa', 'predicate'))
    for i, a, b in parsed.rules:
        graph.add_relation(Relation(a, b, RelationType.SUPPORTS, properties={'premise_id': i}))
    paths = {parsed.goal: []}
    pending = deque([parsed.goal])
    facts = {atom: i for i, atom in reversed(parsed.facts)}
    while pending:
        node = pending.popleft()
        if node in facts:
            return [facts[node], *paths[node]]
        for relation in graph.relations_to(node):
            before = relation.source_id
            if before not in paths:
                paths[before] = [relation.properties['premise_id'], *paths[node]]
                pending.append(before)
    return None


def parse_certificate(raw, n):
    if not isinstance(raw, str):
        return None
    try:
        pairs = json.loads(raw, object_pairs_hook=list)
    except (ValueError, RecursionError):
        return None
    if not isinstance(pairs, list) or len(pairs) != 1 or not isinstance(pairs[0], tuple):
        return None
    key, ids = pairs[0]
    if key != 'premise_ids' or not isinstance(ids, list) or not 1 <= len(ids) <= 6 or not all(
            type(i) is int and 1 <= i <= n for i in ids) or len(set(ids)) != len(ids):
        return None
    return ids


def prompt(parsed, query):
    numbered = '\n'.join(f'{i}. {s}.' for i, s in enumerate(parsed.premises, 1))
    return ('Use the numbered premises to prove the query. Rules can be chained. Explicit negation is not deduced '
            'from missing information. Select only the original premises needed to establish the query. Return only '
            'a JSON object with the field premise_ids, a list of at most six distinct original premise numbers.\n\n'
            + numbered + '\n\nQuery: ' + query)


def get_cases(archive):
    if hashlib.sha256(archive.read_bytes()).hexdigest() != ARCHIVE_SHA256:
        raise ValueError('dataset does not match the pinned official archive')
    rng = random.Random(4027)
    with zipfile.ZipFile(archive) as z:
        cases = []
        for hops in (3, 5):
            file = f'1hop_ProofsOnly_{hops}testhops_random_noadj.json'
            data = json.loads(z.read(file))
            if len(data) != 100:
                raise ValueError('unexpected upstream count')
            for id_ in rng.sample(sorted(data), 12):
                item = data[id_]['test_example']
                parsed = parse(item['question'], item['query'])
                cases.append(dict(id=f'{hops}hop/{id_}', upstream_file=file, upstream_id=id_, hops=hops,
                                  question=item['question'], query=item['query'], prompt=prompt(parsed, item['query'])))
    return cases


def summarize(rows):
    out = {}
    for m in MODELS:
        out[m] = {}
        for hops in (3, 5, 'all'):
            subset = [r for r in rows if r['model'] == m and (hops == 'all' or r['hops'] == hops)]
            out[m][str(hops)] = dict(n=len(subset), model=sum(r['model_valid_proof'] for r in subset),
                                     augnis=sum(r['augnis_valid_proof'] for r in subset),
                                     plain=sum(r['plain_valid_proof'] for r in subset),
                                     repaired=sum(r['augnis_source'] == 'graph' and r['augnis_valid_proof'] for r in subset),
                                     model_status=dict(Counter(r['status'] for r in subset)))
    return out


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('action', choices=('freeze', 'run'))
    cli.add_argument('--dir', required=True, type=Path)
    cli.add_argument('--dataset', required=True, type=Path)
    cli.add_argument('--port', type=int, default=11434)
    args = cli.parse_args()
    models = {}
    for name in MODELS:
        _, settings = ollama_provider(name, args.port)
        req = {key: settings[key] for key in ('model', 'stream', 'think')}
        req.update(format=SCHEMA, options=dict(settings['options'], num_predict=128))
        models[name] = dict(digest=settings['model_digest'], ollama_version=settings['ollama_version'], request=req)
    paths = ('benchmarks/prontoqa_trial.py', 'benchmarks/transfer_smoke.py', 'benchmarks/evidence_revision.py',
             'benchmarks/evidence_composition.py', 'benchmarks/forecast_contract.py', 'augnis/graph.py', 'research/PRONTOQA-PLAN.md')
    cases = get_cases(args.dataset)
    bundle = dict(models=models, archive_sha256=ARCHIVE_SHA256, source_commit=SOURCE_COMMIT,
                  cases=cases, files={p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in paths})
    lock = args.dir / 'lock.json'
    data = encoded(bundle)
    if args.action == 'freeze':
        args.dir.mkdir(parents=True, exist_ok=False)
        exclusive(lock, bundle)
        print(f'Frozen {len(bundle["cases"])} official examples, SHA-256={hashlib.sha256(data).hexdigest()}')
        return
    if data != lock.read_bytes():
        cli.error('frozen inputs or code changed; no inference attempted')
    opener = build_opener(ProxyHandler({}))
    rows = []
    with (args.dir / 'attempts.jsonl').open('x', encoding='utf-8', buffering=1) as log:
        for item in bundle['cases']:
            parsed = parse(item['question'], item['query'])
            direct = forward_certificate(parsed)
            graph = graph_certificate(parsed, args.dir / 'graphs' / item['id'])
            plain_ok, graph_ok = checked(parsed, direct), checked(parsed, graph)
            for name in MODELS:
                at = datetime.now(timezone.utc).isoformat()
                raw, ids, error = None, None, None
                try:
                    body = dict(models[name]['request'], prompt=item['prompt'])
                    req = Request(f'http://127.0.0.1:{args.port}/api/generate', data=encoded(body),
                                  headers={'Content-Type': 'application/json'})
                    with opener.open(req, timeout=120) as res:
                        raw = json.load(res).get('response')
                    if not isinstance(raw, str):
                        raise ValueError('missing model response string')
                    ids = parse_certificate(raw, len(parsed.premises))
                except (OSError, ValueError, RuntimeError) as exc:
                    error = f'{type(exc).__name__}: {exc}'
                ok = checked(parsed, ids)
                status = 'provider_error' if error else 'format_error' if ids is None else 'proved' if ok else 'unproved'
                row = dict(id=item['id'], hops=item['hops'], model=name, at=at, prompt=item['prompt'], raw_response=raw,
                           error=error, status=status, model_certificate=ids, model_valid_proof=ok,
                           augnis_certificate=ids if ok else graph, augnis_valid_proof=ok or graph_ok,
                           augnis_source='model' if ok else 'graph' if graph_ok else None,
                           plain_certificate=direct, plain_valid_proof=plain_ok)
                log.write(encoded(row).decode() + '\n')
                rows.append(row)
    analysis = summarize(rows)
    exclusive(args.dir / 'analysis.json', analysis)
    print(json.dumps(analysis, indent=2))


if __name__ == '__main__':
    main()
