"""Freeze, run and score the single-delta propagation study with a double lock.

Lock A: the pre-change universe, engines, trial rule, gate and code hashes.
Lock B: the sealed cohort key, present in Lock A only as a SHA-256 digest.
Flags are computed from Lock A alone; the key is opened afterwards for scoring.
"""

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from benchmarks import propagation_trial as engine

BASELINE = 11
VERSIONS = (11, 12, 13, 14)
MODULE_SETS = {
    'set-a': ['pathlib', 'os', 'shutil', 'zipfile', 'tarfile', 'subprocess', 'socket', 'json', 'sqlite3',
              'inspect', 'traceback', 'ast', 'gzip', 'bz2', 'lzma', 'tempfile', 'glob', 'stat',
              'datetime', 'random', 'itertools', 'functools', 're', 'math', 'csv', 'configparser', 'logging'],
    # Disjoint from set-a so that cohorts are unseen when a relation hypothesis is carried over.
    'set-b': ['http.client', 'http.cookiejar', 'urllib.request', 'urllib.parse', 'smtplib', 'ftplib',
              'email.message', 'email.utils', 'xml.etree.ElementTree', 'html.parser', 'unittest',
              'unittest.mock', 'doctest', 'pdb', 'dataclasses', 'enum', 'typing', 'collections', 'heapq',
              'bisect', 'struct', 'pickle', 'copy', 'textwrap', 'string', 'difflib', 'filecmp', 'fnmatch',
              'shlex', 'pprint', 'codecs', 'locale', 'calendar', 'zoneinfo', 'decimal', 'fractions',
              'statistics', 'hashlib', 'hmac', 'secrets', 'base64', 'binascii', 'uuid', 'ipaddress',
              'selectors', 'signal', 'threading', 'queue', 'multiprocessing', 'concurrent.futures',
              'asyncio', 'contextlib', 'abc', 'operator', 'warnings', 'weakref', 'importlib.metadata',
              'sysconfig', 'mimetypes', 'platform', 'getpass', 'plistlib', 'graphlib', 'tomllib', 'zipapp'],
}
INTROSPECT = '''
import importlib, inspect, json, sys

def profile(obj):
    try:
        params = [p.name for p in inspect.signature(obj).parameters.values()
                  if p.kind not in (p.VAR_POSITIONAL, p.VAR_KEYWORD) and p.name not in ('self', 'cls')]
    except (ValueError, TypeError):
        return None
    return {'params': params, 'doc': ' '.join((inspect.getdoc(obj) or '').split())[:600]}

out = {}
for name in json.loads(sys.argv[1]):
    try:
        module = importlib.import_module(name)
    except Exception:
        continue
    for attr in sorted(vars(module)):
        if attr.startswith('_'):
            continue
        obj = getattr(module, attr, None)
        if inspect.isclass(obj) and getattr(obj, '__module__', None) == name:
            for method in sorted(vars(obj)):
                if method.startswith('_'):
                    continue
                found = profile(vars(obj)[method])
                if found and callable(vars(obj)[method]):
                    out[f'{name}.{attr}.{method}'] = dict(found, container=f'{name}.{attr}')
        elif inspect.isroutine(obj) and getattr(obj, '__module__', None) == name:
            found = profile(obj)
            if found:
                out[f'{name}.{attr}'] = dict(found, container=name)
print(json.dumps(out, sort_keys=True))
'''


def introspect(executable, version, modules):
    text = subprocess.check_output([executable, '--version'], text=True).strip()
    assert text.startswith(f'Python 3.{version}.'), text
    members = json.loads(subprocess.check_output(
        [executable, '-I', '-c', INTROSPECT, json.dumps(modules)], text=True, timeout=180))
    return text, members


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(',', ':')).encode()


def dump(path, obj):
    with path.open('x') as out:
        json.dump(obj, out, indent=2, sort_keys=True)
        out.write('\n')


def code_hashes():
    return {p.name: sha256(p.read_bytes()).hexdigest() for p in (Path(__file__), Path(engine.__file__))}


def trials(key):
    return [dict(cohort=name, revealed=member, truth=sorted(set(group) - {member}))
            for name, group in sorted(key.items()) for member in sorted(group)]


def freeze(out, interpreters, module_set, primary):
    modules = MODULE_SETS[module_set]
    runtimes, signatures, universe = {}, {}, None
    for version, executable in zip(VERSIONS, interpreters, strict=True):
        text, members = introspect(executable, version, modules)
        runtimes[version] = text
        signatures[version] = {m: f['params'] for m, f in members.items()}
        if version == BASELINE:
            universe = {m: dict(container=f['container'], params=f['params'], doc=f['doc'])
                        for m, f in members.items()}
    key = engine.cohorts(signatures)
    assert universe is not None and key and all(set(g) <= set(universe) for g in key.values())
    out.mkdir()
    sealed = dict(cohorts=key, runtimes=runtimes, baseline=BASELINE)
    dump(out / 'sealed-oracle.json', sealed)
    dump(out / 'lock.json', dict(
        universe=universe, module_set=module_set, modules=modules, versions=list(VERSIONS),
        baseline_runtime=runtimes[BASELINE], engines=sorted(engine.ENGINES), primary=primary,
        hashes=code_hashes(), oracle_sha256=sha256(canonical(sealed)).hexdigest(),
        thresholds=dict(keyword=engine.KEYWORD_THRESHOLD, parameters=engine.PARAM_THRESHOLD),
        trial_rule='One trial per cohort member: reveal that member only, flag any other universe member as '
                   'possibly stale, and score against the cohort\'s remaining members.',
        gate=f'The {primary} engine must reach a strictly higher micro F1 than every other engine, and must not '
             'have lower recall than keyword in any cohort. A tie or any cohort recall loss is a negative '
             'result and is reported as such. Members and trials within a cohort are not independent.'))
    print('lock.json      ', sha256((out / 'lock.json').read_bytes()).hexdigest())
    print('sealed oracle  ', sha256(canonical(sealed)).hexdigest())


def score(lock, key, attempts):
    rows = {(a['engine'], a['cohort'], a['revealed']): set(a['flagged']) for a in attempts}
    expected = [(name, t['cohort'], t['revealed']) for name in lock['engines'] for t in trials(key)]
    assert len(rows) == len(attempts) == len(expected) and set(rows) == set(expected)
    metrics = {}
    for name in lock['engines']:
        micro, by_cohort = Counter(), {}
        for t in trials(key):
            counts = engine.score_trial(set(t['truth']), rows[(name, t['cohort'], t['revealed'])])
            micro.update(counts)
            by_cohort.setdefault(t['cohort'], Counter()).update(counts)
        metrics[name] = dict(micro=engine.rates(dict(micro)),
                             by_cohort={c: engine.rates(dict(v)) for c, v in sorted(by_cohort.items())})
    # Locks written before the primary engine was configurable keep their original analysis shape,
    # so already published artifacts continue to verify byte for byte.
    legacy = 'primary' not in lock
    primary = lock.get('primary', 'graph')
    under_test, keyword = metrics[primary], metrics['keyword']
    beats = all(under_test['micro']['f1'] > metrics[n]['micro']['f1'] for n in metrics if n != primary)
    checks = {'graph_micro_f1_beats_all_baselines' if legacy else 'primary_micro_f1_beats_every_other_engine': beats,
              'no_cohort_recall_loss_against_keyword': all(
                  under_test['by_cohort'][c]['recall'] >= keyword['by_cohort'][c]['recall']
                  for c in under_test['by_cohort'])}
    result = dict(engines=metrics, gate=dict(checks, passed=all(checks.values())))
    return result if legacy else dict(result, primary=primary)


def run(out):
    lock = json.loads((out / 'lock.json').read_text())
    assert lock['hashes'] == code_hashes(), 'code changed after the lock'
    universe = lock['universe']
    attempts = []
    # Engines read only the locked universe; the sealed key supplies trial identities and is opened here.
    sealed = json.loads((out / 'sealed-oracle.json').read_text())
    assert sha256(canonical(sealed)).hexdigest() == lock['oracle_sha256'], 'sealed key does not match the lock'
    for name in lock['engines']:
        flag = engine.ENGINES[name]
        for t in trials(sealed['cohorts']):
            flagged = flag(universe, t['revealed'])
            assert t['revealed'] not in flagged and flagged <= set(universe)
            attempts.append(dict(engine=name, cohort=t['cohort'], revealed=t['revealed'], flagged=sorted(flagged)))
    with (out / 'attempts.jsonl').open('x') as handle:
        for row in attempts:
            handle.write(json.dumps(row, sort_keys=True) + '\n')
    dump(out / 'analysis.json', score(lock, sealed['cohorts'], attempts))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('action', choices=['freeze', 'run', 'score'])
    p.add_argument('--dir', type=Path, required=True)
    p.add_argument('--interpreters', nargs=4)
    p.add_argument('--modules', choices=sorted(MODULE_SETS), default='set-a')
    p.add_argument('--primary', choices=sorted(engine.ENGINES), default='graph')
    a = p.parse_args()
    if a.action == 'freeze':
        if a.interpreters is None:
            p.error('freeze needs four --interpreters in 3.11 to 3.14 order')
        freeze(a.dir, a.interpreters, a.modules, a.primary)
    elif a.action == 'run':
        run(a.dir)
    else:
        lock = json.loads((a.dir / 'lock.json').read_text())
        sealed = json.loads((a.dir / 'sealed-oracle.json').read_text())
        assert sha256(canonical(sealed)).hexdigest() == lock['oracle_sha256']
        attempts = [json.loads(line) for line in (a.dir / 'attempts.jsonl').read_text().splitlines()]
        result = score(lock, sealed['cohorts'], attempts)
        assert json.loads((a.dir / 'analysis.json').read_text()) == result
        print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
