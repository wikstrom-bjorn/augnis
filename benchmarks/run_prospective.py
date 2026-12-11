"""Freeze, elicit and later resolve the prospective forecast study.

`freeze` records the questions and release histories. `elicit` locks the three arms'
probabilities. `resolve` may only be run after a question's resolution date and reads
the live source; it never asks a model.
"""

import argparse
from datetime import date, datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from benchmarks import prospective_forecast as pf
from benchmarks.run_verified_answers import OPTIONS, canonical, dump, ollama

MODEL = 'phi3:14b'
PACKAGES = ['requests', 'flask', 'numpy', 'pandas', 'django', 'sqlalchemy', 'pydantic', 'httpx',
            'urllib3', 'pytest', 'rich', 'fastapi', 'attrs', 'scrapy', 'tornado', 'aiohttp',
            'celery', 'click', 'jinja2', 'certifi']
HORIZONS = {'2027-01-31': 51, '2027-03-31': 110}
QUESTION = ('Will the Python package "{item}" publish at least one new release on PyPI '
            'between {start} and {end} inclusive?')
EVIDENCE = ('Verified release history for "{item}" from {source}, retrieved {retrieved}: '
            '{count} releases in the last 365 days, most recent {latest}, current version {version}. '
            'Historical base rate for a {days}-day window: {rate:.0%}.')
CONTRACT = (' Answer with JSON only, exactly one key "probability": a number between 0 and 1, '
            'or null if you refuse to forecast.')
GATE = ('Scored only after every resolution date has passed. Primary comparison: mean Brier of '
        'model_with_evidence against base_rate and model_only on the same resolved questions. A lower '
        'mean Brier alone does not establish better calibration; report mean forecast, outcome balance, '
        'refusals and invalid responses separately, and treat the two horizons as clustered rather than '
        'independent. Any arm whose probabilities are constant is reported as uninformative.')


def code_hashes():
    return {p.name: sha256(p.read_bytes()).hexdigest() for p in (Path(__file__), Path(pf.__file__))}


def pypi(item):
    url = f'https://pypi.org/pypi/{item}/json'
    try:
        with urlopen(Request(url, headers={'Accept': 'application/json'}), timeout=30) as response:
            body = response.read()
    except (HTTPError, URLError, TimeoutError) as exc:
        raise RuntimeError(f'{item}: {exc}') from exc
    payload = json.loads(body)
    dates = sorted({f['upload_time_iso_8601'][:10]
                    for files in payload['releases'].values() for f in files if f.get('upload_time_iso_8601')})
    return dict(url=url, version=payload['info']['version'], release_dates=dates,
                response_sha256=sha256(body).hexdigest())


def freeze(out, port, as_of):
    tags = {m['name']: m['digest'] for m in ollama(port, 'tags')['models']}
    histories, questions = {}, []
    for item in PACKAGES:
        history = pypi(item)
        histories[item] = history
        for end, days in HORIZONS.items():
            recent = [d for d in history['release_dates'] if d > str(date.fromisoformat(as_of).replace(
                year=date.fromisoformat(as_of).year - 1))]
            questions.append(dict(
                id=f'{item}@{end}', item=item, start=as_of, end=end, horizon_days=days,
                question=QUESTION.format(item=item, start=as_of, end=end),
                base_rate=pf.base_rate(history['release_dates'], as_of, days),
                releases_last_365_days=len(recent),
                latest_release=history['release_dates'][-1] if history['release_dates'] else None,
                source=history['url'], source_sha256=history['response_sha256']))
    out.mkdir()
    dump(out / 'lock.json', dict(
        as_of=as_of, horizons=HORIZONS, questions=questions, arms=list(pf.ARMS),
        model={MODEL: tags[MODEL]}, options=OPTIONS, ollama=ollama(port, 'version'),
        hashes=code_hashes(), gate=GATE,
        resolution_rule='A question resolves YES if the live PyPI release history shows an upload dated in '
                        '[start, end]; otherwise NO. Resolution reads the source only and runs no model. '
                        'Resolution may not be run before the end date has passed in UTC.',
        histories=histories))
    print('lock.json', sha256((out / 'lock.json').read_bytes()).hexdigest())
    print('questions', len(questions))


def elicit(out, port):
    lock = json.loads((out / 'lock.json').read_text())
    assert lock['hashes'] == code_hashes(), 'code changed after the lock'
    assert ollama(port, 'version') == lock['ollama']
    model = next(iter(lock['model']))
    tags = {m['name']: m['digest'] for m in ollama(port, 'tags')['models']}
    assert {model: tags[model]} == lock['model']
    retrieved = datetime.now(timezone.utc).isoformat(timespec='seconds')
    forecasts, raws = [], []
    for question in lock['questions']:
        history = lock['histories'][question['item']]
        for arm in lock['arms']:
            if arm == 'base_rate':
                forecasts.append(dict(id=question['id'], arm=arm, probability=question['base_rate'],
                                      origin='historical window frequency'))
                continue
            prompt = question['question']
            if arm == 'model_with_evidence':
                prompt += '\n\n' + EVIDENCE.format(
                    item=question['item'], source=question['source'], retrieved=retrieved,
                    count=question['releases_last_365_days'], latest=question['latest_release'],
                    version=history['version'], days=question['horizon_days'], rate=question['base_rate'])
            response = ollama(port, 'generate', {'model': model, 'prompt': prompt + CONTRACT,
                                                 'format': 'json', 'stream': False, 'think': False,
                                                 'options': lock['options']})
            raws.append(dict(id=question['id'], arm=arm, prompt=prompt + CONTRACT, raw=response['response']))
            value = pf.parse_probability(response['response'])
            forecasts.append(dict(id=question['id'], arm=arm, probability=value,
                                  origin='model' if isinstance(value, float) else str(value)))
        print(question['id'], 'elicited', flush=True)
    with (out / 'forecasts.jsonl').open('x') as handle:
        for row in forecasts:
            handle.write(json.dumps(row, sort_keys=True) + '\n')
    dump(out / 'raw-responses.json', raws)
    dump(out / 'commitment.json', dict(
        locked_at=datetime.now(timezone.utc).isoformat(timespec='seconds'),
        forecasts_sha256=sha256((out / 'forecasts.jsonl').read_bytes()).hexdigest(),
        lock_sha256=sha256((out / 'lock.json').read_bytes()).hexdigest(),
        note='Probabilities are fixed from this point. Resolution is mechanical and runs no model.'))
    print('forecasts', sha256((out / 'forecasts.jsonl').read_bytes()).hexdigest())


def resolve(out):
    lock = json.loads((out / 'lock.json').read_text())
    commitment = json.loads((out / 'commitment.json').read_text())
    assert sha256((out / 'forecasts.jsonl').read_bytes()).hexdigest() == commitment['forecasts_sha256']
    assert sha256((out / 'lock.json').read_bytes()).hexdigest() == commitment['lock_sha256']
    today = datetime.now(timezone.utc).date()
    forecasts = [json.loads(line) for line in (out / 'forecasts.jsonl').read_text().splitlines()]
    outcomes, evidence, pending = {}, {}, []
    fetched = {}
    for question in lock['questions']:
        if date.fromisoformat(question['end']) >= today:
            pending.append(question['id'])
            outcomes[question['id']] = None
            continue
        if question['item'] not in fetched:
            fetched[question['item']] = pypi(question['item'])
        dates = fetched[question['item']]['release_dates']
        hits = [d for d in dates if question['start'] <= d <= question['end']]
        outcomes[question['id']] = bool(hits)
        evidence[question['id']] = dict(releases_in_window=hits, source=fetched[question['item']]['url'],
                                        source_sha256=fetched[question['item']]['response_sha256'],
                                        resolved_at=datetime.now(timezone.utc).isoformat(timespec='seconds'))
    # Resolution is derived and is rewritten at each horizon; integrity comes from the
    # forecast and lock hashes checked above, not from this file being write-once.
    report = dict(outcomes=outcomes, evidence=evidence, pending=sorted(pending),
                  resolved_on=datetime.now(timezone.utc).isoformat(timespec='seconds'),
                  scores=pf.score_forecasts(forecasts, outcomes) if evidence else None)
    with (out / 'resolution.json').open('w') as handle:
        json.dump(report, handle, indent=2, sort_keys=True)
        handle.write('\n')
    print('resolved', len(evidence), 'pending', len(pending))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('action', choices=['freeze', 'elicit', 'resolve'])
    p.add_argument('--dir', type=Path, required=True)
    p.add_argument('--port', type=int, default=11439)
    p.add_argument('--as-of', default=date.today().isoformat())
    a = p.parse_args()
    if a.action == 'freeze':
        freeze(a.dir, a.port, a.as_of)
    elif a.action == 'elicit':
        elicit(a.dir, a.port)
    else:
        resolve(a.dir)


if __name__ == '__main__':
    main()
