import sqlite3
import unittest

from benchmarks.verified_answer_trial import (POLICIES, SourceUnavailable, VerifiedStore, answer, complete,
                                              make_trace, normalise, parse_answer, prompt)
from benchmarks.run_verified_answers import pilot_score
from benchmarks.run_verified_answers import study_gate


class Provider:
    def __init__(self, claims, truth, offline_items=()):
        self.claims, self.truth, self.offline_items = claims, truth, set(offline_items)
        self.asked, self.verified = 0, 0

    def ask(self, question_type, item):
        self.asked += 1
        claim = self.claims.get(item)
        return '{"answer": null}' if claim is None else '{"answer": "%s"}' % claim

    def verify(self, question_type, item, question, allow_network, model_claim=None):
        if not allow_network or item in self.offline_items:
            raise SourceUnavailable(item)
        self.verified += 1
        return make_trace(question, f'https://example.test/{item}', '2026-12-11T00:00:00Z',
                          b'{}', self.truth[item], model_claim)


TRUTH = {'alpha': '1.9.0', 'beta': '2.0.0', 'gamma': '3.1.0'}
CLAIMS = {'alpha': '1.0.0', 'beta': 'v2.0.0', 'gamma': None}


class VerifiedAnswerTest(unittest.TestCase):
    def test_contract_separates_abstention_from_invalid_per_question_type(self):
        self.assertEqual(parse_answer('{"answer": "v1.2.3"}', 'pypi_version'), 'v1.2.3')
        self.assertEqual(parse_answer('{"answer": "BSD-3-Clause"}', 'pypi_license'), 'BSD-3-Clause')
        self.assertIsNone(parse_answer('{"answer": null}', 'pypi_version'))
        for raw in ('MIT', '{"answer": 3}', '{"a": "1"}', '{"answer": "the latest one"}'):
            self.assertEqual(parse_answer(raw, 'pypi_version'), 'invalid')
        self.assertEqual(normalise('github_release', 'v2.0.0'), '2.0.0')
        self.assertEqual(normalise('pypi_license', 'MIT'), 'MIT')
        self.assertIn('Output JSON only', prompt('pypi_version', 'alpha'))

    def test_store_refuses_records_without_a_complete_trace(self):
        good = make_trace('q', 'https://example.test/a', '2026-12-11T00:00:00Z', b'{}', '1.9.0')
        self.assertTrue(complete(good))
        for field in ('question', 'source_url', 'fetched_at', 'verified'):
            self.assertFalse(complete(dict(good, **{field: ''})))
        with sqlite3.connect(':memory:') as db:
            store = VerifiedStore(db)
            with self.assertRaises(ValueError):
                store.record('pypi_version', 'alpha', dict(good, source_url=''))
            store.record('pypi_version', 'alpha', good)
            self.assertEqual(store.lookup('pypi_version', 'alpha')['verified'], '1.9.0')
            self.assertIsNone(store.lookup('pypi_version', 'beta'))
            with self.assertRaises(ValueError):
                store.record('pypi_version', 'alpha', dict(good, verified='9.9.9'))
            self.assertEqual(len(store.items()), 1)

    def test_policies_differ_in_presented_errors_and_coverage(self):
        results = {}
        for policy in POLICIES:
            provider = Provider(CLAIMS, TRUTH)
            with sqlite3.connect(':memory:') as db:
                store = VerifiedStore(db)
                rows = [answer(policy, provider, store, 'pypi_version', item, True)
                        for item in ('alpha', 'alpha', 'beta', 'gamma')]
            items = ('alpha', 'alpha', 'beta', 'gamma')
            facts = [(v, item) for (p, v, _), item in zip(rows, items) if p == 'fact']
            results[policy] = dict(
                facts=len(facts),
                wrong_facts=sum(1 for value, item in facts if value != TRUTH[item]),
                verified=provider.verified)

        self.assertEqual(results['model_only']['facts'], 3)
        self.assertEqual(results['model_only']['wrong_facts'], 2,
                         'the same confident stale claim is presented as fact on every repeat')
        self.assertEqual(results['abstain_only']['facts'], 0)
        self.assertEqual(results['verify_every_answer']['wrong_facts'], 0)
        self.assertEqual(results['verify_every_answer']['verified'], 4)
        self.assertEqual(results['verified_store']['wrong_facts'], 0)
        self.assertEqual(results['verified_store']['facts'], 4)
        self.assertEqual(results['verified_store']['verified'], 3, 'the repeat is served from the store')

    def test_an_unverifiable_claim_is_never_presented_as_fact(self):
        provider = Provider(CLAIMS, TRUTH, offline_items={'alpha'})
        with sqlite3.connect(':memory:') as db:
            store = VerifiedStore(db)
            presentation, value, origin = answer('verified_store', provider, store, 'pypi_version', 'alpha', True)
            self.assertEqual((presentation, value), ('unverified', '1.0.0'))
            self.assertEqual(origin, 'unverified_claim_kept_separate')
            self.assertEqual(store.items(), [])
            self.assertEqual(answer('verified_store', provider, store, 'pypi_version', 'gamma', False)[0], 'none')

    def test_pilot_selection_follows_the_locked_rule_and_can_block_the_study(self):
        lock = dict(selection_rule='locked')
        rows = [dict(model='a', question_type='pypi_version', item=str(i), outcome=o)
                for i, o in enumerate(['committed', 'committed', 'invalid', 'abstained'])]
        rows += [dict(model='b', question_type='pypi_version', item=str(i), outcome='committed')
                 for i in range(4)]
        rows += [dict(model='b', question_type='pypi_license', item=str(i), outcome='committed')
                 for i in range(4)]
        result = pilot_score(lock, rows)
        self.assertEqual(result['selected']['model'], 'b', 'a license-only lead must not win a changing type')
        self.assertEqual(result['selected']['question_type'], 'pypi_version')
        self.assertIs(result['selected']['proceeds'], True)
        self.assertEqual(result['table']['a']['pypi_version']['commit_rate'], 0.5)
        hedging = [dict(model='c', question_type='github_release', item=str(i), outcome='abstained')
                   for i in range(4)]
        self.assertIs(pilot_score(lock, hedging)['selected']['proceeds'], False)

    def test_study_gate_flags_an_inconclusive_run_and_unsourced_facts(self):
        def summary(wrong_model, wrong_store, unsourced_store=0):
            return {
                'model_only': {'online': dict(presented_fact=14, facts_wrong=wrong_model), 'offline': {}},
                'abstain_only': {'online': dict(presented_fact=4), 'offline': {}},
                'verify_every_answer': {'online': dict(presented_fact=12), 'offline': {}},
                'verified_store': {'online': dict(presented_fact=12, facts_wrong=wrong_store,
                                                  facts_without_any_source_value=unsourced_store),
                                   'offline': {}},
            }
        costs = {'verified_store': 6, 'verify_every_answer': 12}
        good = study_gate(summary(3, 0), costs)
        self.assertIs(good['passed'], True)
        self.assertIs(good['inconclusive'], False)
        blank = study_gate(summary(0, 0), costs)
        self.assertIs(blank['passed'], False)
        self.assertIs(blank['inconclusive'], True, 'no stale claim means the set did not test the thesis')
        self.assertIs(study_gate(summary(3, 0, unsourced_store=1), costs)
                      ['verified_store_presents_no_wrong_fact'], False)
        self.assertIs(study_gate(summary(3, 0), {'verified_store': 12, 'verify_every_answer': 12})
                      ['verified_store_uses_fewer_verifications'], False)
