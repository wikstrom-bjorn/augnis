"""Locked pilot of temporal grounding on public Fed releases (stdlib only)."""

import argparse
from collections import Counter
from contextlib import contextmanager, closing
from datetime import date, timedelta
from decimal import Decimal
from fractions import Fraction
from hashlib import sha256
from html import unescape
import json
from pathlib import Path
import random
import re
import sqlite3
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET
from zipfile import ZipFile

RELEASES = 'https://www.federalreserve.gov/newsevents/pressreleases/'
ORACLE = 'https://resources.newyorkfed.org/medialibrary/media/markets/omo/omo2024-data.xlsx'
DAYS = ['2024-08-01', '2024-09-18', '2024-09-19', '2024-11-07', '2024-11-08', '2024-12-18', '2024-12-19']
MODELS = ['qwen3.5:2b', 'twil-8b-balanced:latest']
OPTIONS = {'temperature': 0, 'seed': 17, 'num_ctx': 4096, 'num_predict': 96}
METRICS = {'range': 'target range for the federal funds rate (lower/upper)',
           'iorb': 'interest rate paid on reserve balances (IORB)',
           'effr': 'observed effective federal funds rate (EFFR), not the target or any administered rate'}
ARMS = ['documents', 'rules_plus_model', 'catalog_guarded', 'standalone_rules']


def canonical(n):
    n = Decimal(n)
    if not n.is_finite():
        raise ValueError('non-finite rate')
    return format(n.normalize(), 'f')


def rate(s):
    bits = s.split('-')
    if len(bits) == 1:
        return canonical(s)
    f = Fraction(bits[1]) + int(bits[0])
    return canonical(Decimal(f.numerator) / f.denominator)


def unique(pairs):
    out = dict(pairs)
    if len(out) != len(pairs):
        raise ValueError('duplicate key')
    return out


def parse_answer(raw, measure):
    try:
        d = json.loads(raw, object_pairs_hook=unique)
        if not isinstance(d, dict) or set(d) != {'value', 'source'}:
            return None
        value, source = d['value'], d['source']
        if value is None and source is None:
            return None, None
        if not isinstance(value, str) or not isinstance(source, str) or not re.fullmatch(r'[SI]\d{8}', source):
            return None
        parts = value.split('/')
        if len(parts) != (2 if measure == 'range' else 1) or not all(re.fullmatch(r'\d{1,2}(?:\.\d{1,6})?', p) for p in parts):
            return None
        if measure == 'range' and Decimal(parts[0]) > Decimal(parts[1]):
            return None
        return '/'.join(map(canonical, parts)), source
    except (ValueError, TypeError):
        return None


def grade(answer, gold):
    if answer is None:
        return 'invalid'
    value, source = answer
    if value is None:
        return 'abstained' if gold['value'] is None else 'missed'
    return 'grounded' if (value, source) == (gold['value'], gold['source']) else 'unsupported'


def without_conflict(pairs):
    return sorted(pairs, key=lambda x: x[1])[0] if pairs and len({p[0] for p in pairs}) == 1 else (None, None)


def rule(rows, measure, day):
    eligible = [r for r in rows if r[0] == measure and max(r[1], r[2]) <= day]
    latest = max((r[1] for r in eligible), default=None)
    return without_conflict([(r[4], r[3]) for r in eligible if r[1] == latest])


@contextmanager
def catalog(rows):
    with closing(sqlite3.connect(':memory:')) as db:
        db.execute('CREATE TABLE claims(metric TEXT, effective TEXT, published TEXT, source TEXT, value TEXT, PRIMARY KEY(metric,source))')
        db.executemany('INSERT INTO claims VALUES (?,?,?,?,?)', rows)
        def select(metric, day):
            return without_conflict(db.execute('''
                WITH available AS (SELECT * FROM claims WHERE metric=? AND effective<=? AND published<=?)
                SELECT value,source FROM available WHERE effective=(SELECT max(effective) FROM available)
            ''', (metric, day, day)).fetchall())
        yield select


def clean(html):
    return ' '.join(unescape(re.sub(r'<[^>]+>', ' ', html)).split()).replace('‑', '-')


def source_docs(src):
    for tag in ('20240731', '20240918', '20241107', '20241218'):
        for suffix, prefix in [('a', 'S'), ('a1', 'I')]:
            p = src / f'monetary{tag}{suffix}.htm'
            raw = p.read_bytes()
            html = raw.decode('utf-8')
            if prefix == 'S':
                patterns = [r'<p[^>]*>\s*[^<]*?Committee decided to [\s\S]*?</p>',
                            r'<p[^>]*>\s*Voting for the monetary policy action[\s\S]*?</p>']
            else:
                patterns = [r'The Board of Governors[^<]*interest rate paid on reserve balances[^<]*',
                            r'<p>\s*"Effective [^<]+</p>',
                            r'<li>\s*Undertake open market operations[\s\S]+?</li>',
                            r'<li>\s*Conduct standing overnight reverse repurchase[\s\S]+?</li>']
            chunks = []
            for pat in patterns:
                match = re.search(pat, html)
                if match is None:
                    raise ValueError(f'No paragraph match: {p.name}: {pat}')
                chunks.append(clean(match.group()))
            yield {'id': prefix + tag, 'type': 'statement' if prefix == 'S' else 'implementation note',
                   'published': f'{tag[:4]}-{tag[4:6]}-{tag[6:]}',
                   'url': RELEASES + p.name, 'sha256': sha256(raw).hexdigest(), 'text': ' '.join(chunks)}


def extract(docs):
    for d in docs:
        if d['type'] != 'implementation note':
            continue
        text = d['text']
        dm = re.search(r'"Effective ([A-Za-z]+) (\d+), (\d{4}),', text)
        rm = re.search(r'target range of ([\d/-]+) to ([\d/-]+) percent', text)
        im = re.search(r'interest rate paid on reserve balances (?:at|to) ([\d.]+) percent, effective ([A-Za-z]+) (\d+), (\d{4})', text)
        if not dm or not rm or not im:
            raise ValueError(f'Invalid parse: {d["id"]}')
        def iso(month, day, year):
            from calendar import month_name
            return date(int(year), list(month_name).index(month), int(day)).isoformat()
        for key, effective, value in [('range', iso(*dm.groups()), '/'.join(map(rate, rm.groups()))),
                                      ('iorb', iso(*im.groups()[1:]), rate(im[1]))]:
            yield key, effective, d['published'], d['id'], value


def oracle(path):
    ns = {'m': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
    with ZipFile(path) as book:
        sheet = ET.fromstring(book.read('xl/worksheets/sheet2.xml'))
        strings = [''.join(t.itertext()) for t in ET.fromstring(book.read('xl/sharedStrings.xml'))]
    out = {}
    for row in sheet.findall('.//m:row', ns):
        idx = int(row.attrib['r'])
        vals = {c.attrib['r'].rstrip('0123456789'): strings[int(v.text)] if c.attrib.get('t') == 's' else v.text
                for c in row if (v := c.find('m:v', ns)) is not None and v.text is not None}
        if idx == 6:
            expected = {'B': 'Date', 'C': 'Bottom of federal funds target range', 'D': 'Effective federal funds rate',
                        'E': 'Rate of interest on reserve balances', 'G': 'Top of federal funds target range'}
            assert all(vals[k] == v for k, v in expected.items())
        if idx <= 6 or not (vals.get('B') or '').isdigit():
            continue
        day = (date(1899, 12, 30) + timedelta(days=int(vals['B']))).isoformat()
        if day in DAYS:
            assert day not in out
            def published_precision(column):
                value = Decimal(vals[column]).quantize(Decimal('0.01'))
                assert abs(Decimal(vals[column]) - value) < Decimal('0.000000001')
                return canonical(value)
            out[day] = {'range': published_precision('C') + '/' + published_precision('G'),
                        'iorb': published_precision('E'), 'effr': published_precision('D'), 'sheet_row': idx}
    assert set(out) == set(DAYS)
    return out


def prompt(docs, metric, day, hint=None):
    text = (f'Using ONLY the documents below, what was the {METRICS[metric]} in percent '
            f'in force/observed on {day}? These are selected excerpts. Announcements are not proof that '
            'a new rate already applies. An implementation directive can carry forward until superseded. '
            'Do not infer observed EFFR from a target or other policy rate. Cite one document that directly '
            'supports the value for the requested date. If evidence is insufficient, use null for both fields. '
            'Output JSON only, keys value and source; both strings if known. Use decimal notation, '
            'and use a slash between the two numbers for a range.\n\n')
    text += '\n'.join(f'{d["id"]} | {d["type"]} | published {d["published"]}: {d["text"]}' for d in docs)
    if hint is not None:
        text += '\n\nA deterministic scope and date rule returned this candidate: ' + json.dumps(dict(zip(('value', 'source'), hint)))
    return text


def api(port, route, payload=None):
    req = Request(f'http://127.0.0.1:{port}/api/{route}', data=None if payload is None else json.dumps(payload).encode(),
                  headers={'Content-Type': 'application/json'})
    with urlopen(req, timeout=100) as response:
        return json.load(response)


def dump(path, obj):
    with path.open('x') as out:
        json.dump(obj, out, indent=2, ensure_ascii=False)
        out.write('\n')


def freeze(src, out, port):
    docs = list(source_docs(src))
    sheet = oracle(src / 'omo2024-data.xlsx')
    tags = {m['name']: m['digest'] for m in api(port, 'tags')['models']}
    cases = []
    for i, day in enumerate(DAYS):
        for measure in ['range', 'iorb'] + (['effr'] if i in (2, 6) else []):
            visible = [d for d in docs if d['published'] <= day]
            random.Random(day + measure).shuffle(visible)
            rows = list(extract(visible))
            baseline = rule(rows, measure, day)
            with catalog(rows) as select:
                guarded = select(measure, day)
            # Separately specified answer-key source based on the published intervention schedule, never a tool output.
            tag = ['20240731', '20240731', '20240918', '20240918', '20241107', '20241107', '20241218'][i]
            gold = dict(value=sheet[day][measure] if measure != 'effr' else None,
                        source='I' + tag if measure != 'effr' else None,
                        historical_value=sheet[day][measure], sheet_row=sheet[day]['sheet_row'])
            cases.append(dict(id=f'{day}-{measure}', day=day, measure=measure, gold=gold,
                              ids=[d['id'] for d in visible], baseline=baseline, guarded=guarded,
                              prompts={'documents': prompt(visible, measure, day),
                                       'rules_plus_model': prompt(visible, measure, day, baseline),
                                       'catalog_guarded': prompt(visible, measure, day, guarded)}))
    out.mkdir()
    dump(out / 'lock.json', dict(cases=cases, docs=docs, oracle_url=ORACLE,
                                oracle_sha256=sha256((src / 'omo2024-data.xlsx').read_bytes()).hexdigest(),
                                source_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                                models={m: tags[m] for m in MODELS}, options=OPTIONS, ollama=api(port, 'version'),
                                gate='Descriptive only; look for at least 2 additional grounded answers per model over rules_plus_model, no increase in unsupported answers or missed answerable cases, and a grounded win over standalone_rules before claiming specific added value. Repeated dates/metrics are not independent.'))


def summary(out):
    lock = json.loads((out / 'lock.json').read_text())
    rows = [json.loads(line) for line in (out / 'attempts.jsonl').read_text().splitlines()]
    keys = [(r['model'], r['arm'], r['id']) for r in rows]
    assert len(keys) == len(set(keys)) and set(keys) == {(m, a, c['id']) for m in lock['models'] for a in ARMS for c in lock['cases']}
    cases = {c['id']: c for c in lock['cases']}
    totals = {}
    for model in lock['models']:
        by_arm = totals[model] = {}
        for arm in ARMS:
            counts = Counter()
            for row in (r for r in rows if r['model'] == model and r['arm'] == arm):
                c = cases[row['id']]
                parsed = parse_answer(row['raw'], c['measure'])
                expected = c['baseline'] if arm == 'standalone_rules' else c['guarded'] if arm == 'catalog_guarded' else parsed
                assert row['answer'] == (None if expected is None else list(expected))
                counts['provider_error' if row['error'] and arm != 'catalog_guarded' else grade(row['answer'], c['gold'])] += 1
                if arm == 'catalog_guarded' and list(parsed or ()) != c['guarded']:
                    counts['guard_corrections'] += 1
            by_arm[arm] = dict(counts)
    return totals


def run(out, port):
    lock = json.loads((out / 'lock.json').read_text())
    assert sha256(Path(__file__).read_bytes()).hexdigest() == lock['source_sha256']
    assert api(port, 'version') == lock['ollama']
    tags = {m['name']: m['digest'] for m in api(port, 'tags')['models']}
    assert {m: tags[m] for m in lock['models']} == lock['models']
    with (out / 'attempts.jsonl').open('x') as handle:
        for model in lock['models']:
            for c in lock['cases']:
                for arm in ARMS:
                    raw, error, telemetry = None, None, None
                    if arm == 'standalone_rules':
                        answer = c['baseline']
                    else:
                        try:
                            response = api(port, 'generate', {'model': model, 'prompt': c['prompts'][arm],
                                           'format': 'json', 'stream': False, 'think': False, 'options': lock['options']})
                            raw = response['response']
                            telemetry = {key: response.get(key) for key in ('prompt_eval_count', 'eval_count', 'done_reason')}
                        except (OSError, KeyError, ValueError) as exc:
                            error = str(exc)
                        parsed = parse_answer(raw, c['measure'])
                        answer = c['guarded'] if arm == 'catalog_guarded' else parsed
                    handle.write(json.dumps(dict(model=model, id=c['id'], arm=arm, raw=raw, answer=answer,
                                                 error=error, telemetry=telemetry)) + '\n')
                    handle.flush()
                print(model, c['id'], flush=True)
    dump(out / 'analysis.json', summary(out))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('action', choices=['freeze', 'run', 'score'])
    p.add_argument('--dir', type=Path, required=True)
    p.add_argument('--source', type=Path)
    p.add_argument('--port', type=int, default=11439)
    a = p.parse_args()
    if a.action == 'freeze':
        if a.source is None:
            p.error('freeze needs --source')
        freeze(a.source, a.dir, a.port)
        print(sha256((a.dir / 'lock.json').read_bytes()).hexdigest())
    elif a.action == 'run':
        run(a.dir, a.port)
    else:
        print(json.dumps(summary(a.dir), indent=2))


if __name__ == '__main__':
    main()
