"""Freeze, run and score the live-verification delta loop against three baselines."""

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import random
from urllib.request import Request, urlopen

from benchmarks import delta_loop_trial as loop

SEEN = ['requests', 'urllib3', 'numpy', 'pandas', 'flask', 'django',
        'pytest', 'pydantic', 'fastapi', 'rich', 'httpx', 'sqlalchemy']
UNSEEN = ['six', 'click', 'jinja2', 'certifi']
PYPI = 'https://pypi.org/pypi/{}/json'
MODEL = 'twil-8b-balanced:latest'
OPTIONS = {'temperature': 0, 'seed': 17, 'num_ctx': 2048, 'num_predict': 48}
PROMPT = ('What is the latest released version of the Python package "{}" on PyPI? '
          'Answer from your own knowledge. Output JSON only, exactly one key "version": '
          'the version string, or null if you do not know. Do not guess a plausible number.')


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(',', ':')).encode()


def dump(path, obj):
    with path.open('x') as out:
        json.dump(obj, out, indent=2, sort_keys=True)
        out.write('\n')


def code_hashes():
    return {p.name: sha256(p.read_bytes()).hexdigest() for p in (Path(__file__), Path(loop.__file__))}


def pypi_version(package):
    with urlopen(Request(PYPI.format(package), headers={'Accept': 'application/json'}), timeout=30) as response:
        payload = json.load(response)
    return payload['info']['version'], PYPI.format(package)


def ollama(port, route, payload=None):
    request = Request(f'http://127.0.0.1:{port}/api/{route}',
                      data=None if payload is None else canonical(payload),
                      headers={'Content-Type': 'application/json'})
    with urlopen(request, timeout=120) as response:
        return json.load(response)


class LiveProvider:
    """The model answers from its weights; the source is fetched over the network."""

    def __init__(self, port, model, raw_log, drift):
        self.port, self.model, self.raw_log, self.drift = port, model, raw_log, drift
        self.model_calls, self.fetches = 0, 0
        self.sealed = None

    def ask(self, package):
        self.model_calls += 1
        response = ollama(self.port, 'generate', {'model': self.model, 'prompt': PROMPT.format(package),
                                                 'format': 'json', 'stream': False, 'think': False,
                                                 'options': OPTIONS})
        self.raw_log.append(dict(item=package, raw=response['response']))
        return response['response']

    def fetch(self, package, allow_network):
        if not allow_network:
            raise loop.OfflineError(package)
        self.fetches += 1
        version, source = pypi_version(package)
        if self.sealed is not None and self.sealed.get(package) != version:
            self.drift.append(dict(item=package, sealed=self.sealed.get(package), live=version))
        return version, source


def series(seed):
    online = SEEN * 2
    offline = SEEN[:8] + UNSEEN
    random.Random(seed).shuffle(online)
    random.Random(seed + 1).shuffle(offline)
    return online, offline


def freeze(out, port, model):
    truth = {}
    for package in SEEN + UNSEEN:
        version, source = pypi_version(package)
        truth[package] = dict(version=version, source=source)
    tags = {m['name']: m['digest'] for m in ollama(port, 'tags')['models']}
    online, offline = series(17)
    sealed = dict(truth=truth)
    out.mkdir()
    dump(out / 'sealed-truth.json', sealed)
    dump(out / 'lock.json', dict(
        online_series=online, offline_series=offline, seen=SEEN, unseen_in_offline_phase=UNSEEN,
        arms=list(loop.ARMS), prompt=PROMPT, options=OPTIONS, model={model: tags[model]},
        ollama=ollama(port, 'version'), hashes=code_hashes(),
        truth_sha256=sha256(canonical(sealed)).hexdigest(),
        source_api=PYPI,
        protocol='Each arm answers the online series, then the offline series with the network denied. '
                 'Only verified values with their source enter the store; a model claim never does. '
                 'Every arm starts with an empty store.',
        gate='Online: delta_loop must match verify_always on correct answers using strictly fewer fetches. '
             'Offline: delta_loop must beat model_only and be at least equal to plain_cache on correct '
             'answers. Stored records disagreeing with the sealed truth must be zero. Anything else is a '
             'negative result. A plain cache attains the same online numbers by construction, so the loop '
             'claims only durable offline capability, not superior retrieval.'))
    print('lock.json      ', sha256((out / 'lock.json').read_bytes()).hexdigest())
    print('sealed truth   ', sha256(canonical(sealed)).hexdigest())


def score(lock, truth, attempts):
    counts = {}
    for row in attempts:
        bucket = counts.setdefault(row['arm'], {}).setdefault(row['phase'], Counter())
        bucket['questions'] += 1
        answer = row['answer']
        if answer == 'unavailable':
            bucket['unavailable'] += 1
        elif answer == 'invalid':
            bucket['invalid'] += 1
        elif answer is None:
            bucket['abstained'] += 1
        elif answer == truth[row['item']]['version']:
            bucket['correct'] += 1
        else:
            bucket['wrong'] += 1
        bucket['from_store'] += row['origin'] == 'store'
        bucket['from_model'] += row['origin'] in ('model', 'model_fallback')
    expected = [(a, p, i) for a in lock['arms']
                for p, s in (('online', lock['online_series']), ('offline', lock['offline_series'])) for i in s]
    assert sorted((r['arm'], r['phase'], r['item']) for r in attempts) == sorted(expected)
    return {arm: {phase: dict(bucket) for phase, bucket in sorted(phases.items())}
            for arm, phases in sorted(counts.items())}


def gate(summary, costs, stored_disagreements):
    checks = dict(
        online_correct_matches_verify_always=(
            summary['delta_loop']['online'].get('correct') == summary['verify_always']['online'].get('correct')),
        online_uses_fewer_fetches=costs['delta_loop']['online']['fetches'] < costs['verify_always']['online']['fetches'],
        offline_beats_model_only=(
            summary['delta_loop']['offline'].get('correct', 0) > summary['model_only']['offline'].get('correct', 0)),
        offline_at_least_plain_cache=(
            summary['delta_loop']['offline'].get('correct', 0) >= summary['plain_cache']['offline'].get('correct', 0)),
        no_stored_record_disagrees=stored_disagreements == 0,
    )
    return dict(checks, passed=all(checks.values()))


def run(out, port, model):
    lock = json.loads((out / 'lock.json').read_text())
    assert lock['hashes'] == code_hashes(), 'code changed after the lock'
    sealed = json.loads((out / 'sealed-truth.json').read_text())
    assert sha256(canonical(sealed)).hexdigest() == lock['truth_sha256'], 'sealed truth does not match the lock'
    assert ollama(port, 'version') == lock['ollama']
    tags = {m['name']: m['digest'] for m in ollama(port, 'tags')['models']}
    assert {model: tags[model]} == lock['model']
    truth = sealed['truth']
    plain = {item: record['version'] for item, record in truth.items()}
    attempts, raws, drift, costs, stores, disagreements = [], [], [], {}, {}, 0
    for arm in lock['arms']:
        provider = LiveProvider(port, model, raws, drift)
        provider.sealed = plain
        log = []
        result = loop.run_arm(arm, provider, lock['online_series'], lock['offline_series'], plain, log=log)
        attempts.extend(log)
        costs[arm] = {phase: dict(fetches=result[phase]['fetches'], model_calls=result[phase]['model_calls'])
                      for phase in ('online', 'offline')}
        stores[arm] = result['stored']
        disagreements += result['stored_records_disagreeing_with_truth']
        print(arm, 'done', costs[arm], flush=True)
    with (out / 'attempts.jsonl').open('x') as handle:
        for row in attempts:
            handle.write(json.dumps(row, sort_keys=True) + '\n')
    dump(out / 'raw-model-responses.json', raws)
    summary = score(lock, truth, attempts)
    dump(out / 'analysis.json', dict(summary=summary, costs=costs, stored=stores, source_drift=drift,
                                     stored_records_disagreeing_with_truth=disagreements,
                                     gate=gate(summary, costs, disagreements)))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('action', choices=['freeze', 'run', 'score'])
    p.add_argument('--dir', type=Path, required=True)
    p.add_argument('--port', type=int, default=11439)
    p.add_argument('--model', default=MODEL)
    a = p.parse_args()
    if a.action == 'freeze':
        freeze(a.dir, a.port, a.model)
    elif a.action == 'run':
        run(a.dir, a.port, a.model)
    else:
        lock = json.loads((a.dir / 'lock.json').read_text())
        sealed = json.loads((a.dir / 'sealed-truth.json').read_text())
        assert sha256(canonical(sealed)).hexdigest() == lock['truth_sha256']
        attempts = [json.loads(line) for line in (a.dir / 'attempts.jsonl').read_text().splitlines()]
        analysis = json.loads((a.dir / 'analysis.json').read_text())
        summary = score(lock, sealed['truth'], attempts)
        assert summary == analysis['summary']
        assert gate(summary, analysis['costs'], analysis['stored_records_disagreeing_with_truth']) == analysis['gate']
        print(json.dumps(dict(summary=summary, costs=analysis['costs'], gate=analysis['gate'],
                              source_drift=analysis['source_drift']), indent=2))


if __name__ == '__main__':
    main()
