import unittest

from benchmarks.run_verified_answers_v2 import gate


def cell(model_wrong, store_wrong=0, store_cover=(10, 5), verify_cover=10, abstain_cover=0):
    online, offline = store_cover
    return {
        'model_only': {'online': dict(presented_fact=14, facts_wrong=model_wrong), 'offline': {}},
        'abstain_only': {'online': dict(presented_fact=abstain_cover), 'offline': {}},
        'verify_every_answer': {'online': dict(presented_fact=verify_cover), 'offline': {}},
        'verified_store': {'online': dict(presented_fact=online, facts_wrong=store_wrong),
                           'offline': dict(presented_fact=offline)},
    }


COSTS = {'verified_store': {'online': 5, 'offline': 0}, 'verify_every_answer': {'online': 10, 'offline': 0},
         'model_only': {'online': 0, 'offline': 0}, 'abstain_only': {'online': 0, 'offline': 0}}


class PhaseScopedGateTest(unittest.TestCase):
    def test_offline_coverage_no_longer_breaks_the_cost_condition(self):
        summary = {f'm{i}|t{i}': cell(3) for i in range(3)}
        checks = gate(summary, {name: COSTS for name in summary})
        self.assertIs(checks['passed'], True)
        for name in summary:
            self.assertIs(checks['cells'][name]['equal_online_coverage'], True,
                          'total coverage may exceed verify_every; online coverage must match')
            self.assertIs(checks['cells'][name]['fewer_online_verifications'], True)

    def test_an_uninformative_cell_is_excluded_and_can_block_the_pass(self):
        summary = {'a|t': cell(3), 'b|t': cell(0), 'c|t': cell(2)}
        checks = gate(summary, {name: COSTS for name in summary})
        self.assertEqual(checks['informative_cells'], ['a|t', 'c|t'])
        self.assertIs(checks['cells']['b|t']['informative'], False)
        self.assertIs(checks['cells']['b|t']['passed'], False)
        self.assertIs(checks['passed'], False, 'fewer than three informative cells cannot pass')

    def test_a_single_wrong_stored_fact_fails_its_cell(self):
        summary = {f'm{i}|t{i}': cell(3) for i in range(3)}
        summary['m0|t0'] = cell(3, store_wrong=1)
        checks = gate(summary, {name: COSTS for name in summary})
        self.assertIs(checks['cells']['m0|t0']['no_wrong_or_unsourced_fact'], False)
        self.assertIs(checks['passed'], False)

    def test_equal_online_verifications_fail_the_cost_condition(self):
        summary = {f'm{i}|t{i}': cell(3) for i in range(3)}
        costs = {name: COSTS for name in summary}
        costs['m1|t1'] = dict(COSTS, verified_store={'online': 10, 'offline': 0})
        checks = gate(summary, costs)
        self.assertIs(checks['cells']['m1|t1']['fewer_online_verifications'], False)
        self.assertIs(checks['passed'], False)
