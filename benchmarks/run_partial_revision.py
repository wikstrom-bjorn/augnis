"""Freeze, run and replay a real-source pathlib partial-revision comparison."""

import argparse
from collections import Counter
from hashlib import sha256
from html import unescape
import itertools
import json
from pathlib import Path
import re
import subprocess
import sys

from benchmarks import partial_revision_trial as trial

VERSIONS = (11, 12, 13, 14)
ALIASES = ('file', 'dir', 'missing', 'linkfile', 'linkdir', 'broken')
METHODS = ('exists', 'is_file', 'is_dir')
MODES = ('default', 'never')
ORACLE_SCRIPT = '''
import itertools, json, pathlib, sys, tempfile
assert sys.implementation.name == 'cpython'
assert sys.platform == 'linux'
with tempfile.TemporaryDirectory() as d:
    p = pathlib.Path(d)
    (p / 'file').touch()
    (p / 'dir').mkdir()
    (p / 'linkfile').symlink_to('file')
    (p / 'linkdir').symlink_to('dir')
    (p / 'broken').symlink_to('missing')
    output = {}
    for a, m, mode in itertools.product(*json.loads(sys.argv[1])):
        method = getattr(p / a, m)
        try:
            value = method() if mode == 'default' else method(follow_symlinks=False)
        except TypeError:
            value = 'TypeError'
        output['/'.join((a, m, mode))] = value
    print(json.dumps(output))
'''


def oracle(executable):
    return json.loads(subprocess.check_output([executable, '-I', '-c', ORACLE_SCRIPT,
                                               json.dumps([ALIASES, METHODS, MODES])], text=True, timeout=15))


def grade(final, value, sources):
    return (type(final['value']) is type(value) and final['value'] == value,
            final['sources'] == sorted(sources))


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def dump(path, obj):
    with path.open('x') as out:
        json.dump(obj, out, indent=2, sort_keys=True)
        out.write('\n')


def docs_and_rows(root):
    docs, rows = {}, []
    for v in VERSIONS:
        page = root / f'3.{v}.html'
        raw = page.read_text()
        for method in METHODS:
            match = re.search(r'<dt[^>]+id="pathlib.Path\.' + method + r'"[\s\S]+?</dd>', raw)
            if match is None:
                raise ValueError(f'Cannot extract {method} in 3.{v}')
            section = ' '.join(unescape(re.sub(r'<[^>]+>', '', match[0])).split())
            source = f'P{v}.{method}'
            url = f'https://docs.python.org/3.{v}/library/pathlib.html#pathlib.Path.{method}'
            docs[source] = dict(url=url, snapshot_sha256=digest(page), excerpt=section)
            explicit_signature = f'Path.{method}(*, follow_symlinks=True)' in section
            changed = 'The follow_symlinks parameter was added.' in section
            if v == 11:
                assert f'Path.{method}()' in section and 'symlink' in section.lower()
                rows += [(method + '.default', v, 'follow', source), (method + '.keyword', v, 'absent', source)]
            elif (v == 12 and method == 'exists') or (v == 13 and method != 'exists'):
                assert explicit_signature and changed and 'follow_symlinks=False' in section
                rows.append((method + '.keyword', v, 'local', source))
            else:
                assert explicit_signature == (v >= (12 if method == 'exists' else 13))
    for a in ALIASES:
        source = f'F.entry.{a}'
        kind = 'link' if a in ('linkfile', 'linkdir', 'broken') else a
        docs[source] = dict(origin='separate fixture entry declaration', alias=a, kind=kind)
        rows.append((f'entry.{a}', 11, kind, source))
    for a, kind in [('linkfile', 'file'), ('linkdir', 'dir'), ('broken', 'missing')]:
        source = f'F.target.{a}'
        docs[source] = dict(origin='separate fixture target declaration', alias=a, kind=kind)
        rows.append((f'target.{a}', 11, kind, source))
    docs['X.entry.linkfile'] = dict(origin='synthetic conflicting report', alias='linkfile', kind='dir')
    docs['X.exists.keyword'] = dict(origin='synthetic conflicting report', kind='absent')
    return docs, rows


def proof_key(v, a, m, mode, actual):
    # Provenance rubric is based on the source roles, independently of tool lookup.
    start = {'exists': 12, 'is_file': 13, 'is_dir': 13}[m]
    if actual == 'TypeError':
        assert mode == 'never' and v < start
        return [f'P11.{m}']
    ids = [f'P{start if mode == "never" else 11}.{m}', f'F.entry.{a}']
    if mode == 'default' and a in {'linkfile', 'linkdir', 'broken'}:
        ids.append(f'F.target.{a}')
    return sorted(ids)


def code_hashes():
    return {p.name: digest(p) for p in (Path(__file__), Path(trial.__file__))}


def freeze(out, root, interpreters):
    docs, rows = docs_and_rows(root)
    versions, actual, cases = {}, {}, []
    for v, exe in zip(VERSIONS, interpreters, strict=True):
        full = subprocess.check_output([exe, '--version'], text=True).strip()
        assert full.startswith(f'Python 3.{v}.')
        versions[v] = dict(version=full, binary_sha256=digest(Path(exe).resolve()))
        actual[v] = oracle(exe)
        for a, m, mode in itertools.product(ALIASES, METHODS, MODES):
            value = actual[v]['/'.join((a, m, mode))]
            cases.append(dict(id=f'{v}/{a}/{m}/{mode}', version=v, alias=a, method=m, mode=mode,
                              corpus='full', value=value, sources=proof_key(v, a, m, mode, value)))
    variants = {
        'withheld_target': [r for r in rows if r[3] != 'F.target.linkfile'],
        'conflicting_entry': rows + [('entry.linkfile', 11, 'dir', 'X.entry.linkfile')],
        'conflicting_delta': rows + [('exists.keyword', 12, 'absent', 'X.exists.keyword')],
    }
    controls = [
        ('withheld_target', 13, 'linkfile', 'is_file', 'default', 'insufficient', ['P11.is_file', 'F.entry.linkfile']),
        ('withheld_target', 13, 'linkfile', 'exists', 'default', 'insufficient', ['P11.exists', 'F.entry.linkfile']),
        ('withheld_target', 13, 'linkfile', 'is_file', 'never', False, ['P13.is_file', 'F.entry.linkfile']),
        ('conflicting_entry', 13, 'linkfile', 'is_file', 'default', 'conflict', ['P11.is_file', 'F.entry.linkfile', 'X.entry.linkfile']),
        ('conflicting_entry', 13, 'file', 'is_file', 'default', True, ['P11.is_file', 'F.entry.file']),
        ('conflicting_delta', 12, 'linkfile', 'exists', 'never', 'conflict', ['P12.exists', 'X.exists.keyword']),
        ('conflicting_delta', 12, 'linkfile', 'exists', 'default', True, ['P11.exists', 'F.entry.linkfile', 'F.target.linkfile']),
        ('conflicting_delta', 12, 'linkfile', 'is_file', 'never', 'TypeError', ['P11.is_file']),
    ]
    for corpus, v, a, m, mode, value, sources in controls:
        world = actual[v]['/'.join((a, m, mode))]
        if value not in ('conflict', 'insufficient'):
            assert type(value) is type(world) and value == world
        cases.append(dict(id=f'{corpus}/{v}/{a}/{m}/{mode}', version=v, alias=a, method=m, mode=mode,
                          corpus=corpus, value=value, runtime_value=world, sources=sorted(sources)))
    out.mkdir()
    dump(out / 'lock.json', dict(cases=cases, sources=docs, corpora={'full': rows, **variants},
                                interpreters=versions, hashes=code_hashes(),
                                gate='Catalogue must improve grounded answerable cases over flat rules without losing correct abstentions or increasing wrong answers. A tie is not a benefit. Descriptive only.'))
    print(digest(out / 'lock.json'), flush=True)


def partition(c):
    if c['corpus'] != 'full':
        return 'stress_controls'
    if c['value'] == 'TypeError':
        return 'unsupported_keyword'
    if len(c['sources']) == 3:
        return 'three_sources'
    return 'two_sources'


def score(lock, attempts):
    cases = {c['id']: c for c in lock['cases']}
    pairs = [(r['arm'], r['id']) for r in attempts]
    assert len(set(pairs)) == len(pairs) and set(pairs) == set(itertools.product(('flat', 'catalogue'), cases))
    result = {}
    for arm in ('flat', 'catalogue'):
        by_group = {}
        for r in (r for r in attempts if r['arm'] == arm):
            c = cases[r['id']]
            correct, source = grade(r['answer'], c['value'], c['sources'])
            for group in ('overall', partition(c)):
                counts = by_group.setdefault(group, Counter())
                counts['cases'] += 1
                counts['exact_value_or_status'] += correct
                counts['exact_proof'] += source
                counts['joint_correct'] += correct and source
                counts['abstention_cases'] += c['value'] in ('conflict', 'insufficient')
                counts['joint_correct_abstention'] += correct and source and c['value'] in ('conflict', 'insufficient')
                counts['wrong_substantive_answer'] += not correct and r['answer']['value'] not in ('conflict', 'insufficient')
        result[arm] = by_group
    return result


def run(out):
    lock = json.loads((out / 'lock.json').read_text())
    assert lock['hashes'] == code_hashes()
    attempts = []
    for name, engine in [('flat', trial.FlatRules), ('catalogue', trial.RevisionCatalog)]:
        for corpus, rows in lock['corpora'].items():
            permitted = {r[3] for r in rows}
            assert permitted <= lock['sources'].keys()
            with engine(rows) as store:
                for c in lock['cases']:
                    if c['corpus'] == corpus:
                        candidate = trial.answer(store, c['version'], c['alias'], c['method'], c['mode'])
                        attempts.append(dict(id=c['id'], arm=name, answer=trial.guard(candidate, permitted)))
    with (out / 'attempts.jsonl').open('x') as f:
        for row in attempts:
            f.write(json.dumps(row, sort_keys=True) + '\n')
    dump(out / 'analysis.json', score(lock, attempts))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('action', choices=['freeze', 'run', 'score'])
    p.add_argument('--dir', type=Path, required=True)
    p.add_argument('--sources', type=Path)
    p.add_argument('--interpreters', nargs=4)
    a = p.parse_args()
    if a.action == 'freeze':
        if a.sources is None or a.interpreters is None:
            p.error('freeze needs --sources and four --interpreters in 3.11 to 3.14 order')
        freeze(a.dir, a.sources, a.interpreters)
    elif a.action == 'run':
        run(a.dir)
    else:
        lock = json.loads((a.dir / 'lock.json').read_text())
        attempts = [json.loads(line) for line in (a.dir / 'attempts.jsonl').read_text().splitlines()]
        result = score(lock, attempts)
        assert json.loads((a.dir / 'analysis.json').read_text()) == result
        print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
