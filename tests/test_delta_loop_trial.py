import sqlite3
import unittest

from benchmarks.delta_loop_trial import DeltaStore, OfflineError, parse_version, run_arm
from benchmarks.run_delta_loop import gate, score


class Provider:
    """Deterministic stand-in for the model and the live source."""

    def __init__(self, claims, truth):
        self.claims, self.truth = claims, truth
        self.model_calls, self.fetches = 0, 0

    def ask(self, package):
        self.model_calls += 1
        claim = self.claims.get(package)
        return '{"version": null}' if claim is None else '{"version": "%s"}' % claim

    def fetch(self, package, allow_network):
        if not allow_network:
            raise OfflineError(package)
        self.fetches += 1
        return self.truth[package], f'https://example.test/{package}'


CLAIMS = {'alpha': '1.0.0', 'beta': '2.0.0', 'gamma': 'not a version', 'delta': '4.4.4'}
TRUTH = {'alpha': '1.9.0', 'beta': '2.0.0', 'gamma': '3.1.0', 'delta': '4.4.4'}


class DeltaLoopTest(unittest.TestCase):
    def test_strict_contract_rejects_prose_and_keeps_abstention_distinct(self):
        self.assertEqual(parse_version('{"version": "1.2.3"}'), '1.2.3')
        self.assertEqual(parse_version('{"version": null}'), None)
        for raw in ('1.2.3', '{"version": "latest"}', '{"version": 2}', '{"v": "1.2"}',
                    '{"version": "1.2.3", "version": "9"}'):
            self.assertEqual(parse_version(raw), 'invalid')

    def test_store_keeps_provenance_and_refuses_a_conflicting_overwrite(self):
        with sqlite3.connect(':memory:') as db:
            store = DeltaStore(db)
            store.record('alpha', model_claim='1.0.0', verified='1.9.0', source='https://example.test/alpha')
            self.assertEqual(store.lookup('alpha'), ('1.9.0', 'https://example.test/alpha'))
            self.assertIsNone(store.lookup('beta'))
            store.record('alpha', model_claim='1.0.0', verified='1.9.0', source='https://example.test/alpha')
            with self.assertRaises(ValueError):
                store.record('alpha', model_claim='1.0.0', verified='9.9.9', source='https://example.test/alpha')

    def test_arms_differ_in_network_cost_and_offline_capability(self):
        series = ['alpha', 'beta', 'alpha', 'gamma']
        offline = ['alpha', 'delta']
        results = {}
        for arm in ('model_only', 'verify_always', 'plain_cache', 'delta_loop'):
            provider = Provider(CLAIMS, TRUTH)
            results[arm] = run_arm(arm, provider, series, offline, TRUTH)

        self.assertEqual(results['verify_always']['online']['fetches'], 4)
        self.assertEqual(results['delta_loop']['online']['fetches'], 3)
        self.assertEqual(results['model_only']['online']['fetches'], 0)
        self.assertEqual(results['verify_always']['online']['correct'], 4)
        self.assertEqual(results['delta_loop']['online']['correct'], 4)
        self.assertEqual(results['model_only']['online']['correct'], 1)

        self.assertEqual(results['delta_loop']['offline']['correct'], 2)
        self.assertEqual(results['plain_cache']['offline']['correct'], 1)
        self.assertEqual(results['plain_cache']['offline']['abstained'], 1)
        self.assertEqual(results['verify_always']['offline']['unavailable'], 2)
        self.assertEqual(results['delta_loop']['offline']['fetches'], 0)
        self.assertEqual(results['delta_loop']['stored_records_disagreeing_with_truth'], 0)

    def test_gate_needs_equal_online_accuracy_cheaper_cost_and_clean_records(self):
        lock = dict(arms=list(('model_only', 'verify_always', 'plain_cache', 'delta_loop')),
                    online_series=['alpha'], offline_series=['alpha'])
        truth = {'alpha': dict(version='1.9.0')}
        attempts = [dict(arm=arm, phase=phase, item='alpha', origin='store',
                         answer='1.9.0' if arm != 'model_only' or phase == 'offline' else '1.0.0')
                    for arm in lock['arms'] for phase in ('online', 'offline')]
        summary = score(lock, truth, attempts)
        self.assertEqual(summary['model_only']['online'], dict(questions=1, wrong=1, from_store=1, from_model=0))
        costs = {'delta_loop': {'online': {'fetches': 1}}, 'verify_always': {'online': {'fetches': 2}}}
        checks = gate(summary, costs, stored_disagreements=0)
        self.assertIs(checks['online_correct_matches_verify_always'], True)
        self.assertIs(checks['online_uses_fewer_fetches'], True)
        self.assertIs(checks['offline_beats_model_only'], False, 'an offline tie must not pass')
        self.assertIs(checks['passed'], False)
        self.assertIs(gate(summary, costs, stored_disagreements=1)['no_stored_record_disagrees'], False)
