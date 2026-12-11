import unittest

from benchmarks.prospective_forecast import base_rate, brier, clamp, parse_probability, score_forecasts


class ProspectiveForecastTest(unittest.TestCase):
    def test_probability_contract_separates_refusal_from_invalid(self):
        self.assertEqual(parse_probability('{"probability": 0.35}'), 0.35)
        self.assertEqual(parse_probability('{"probability": 1}'), 1.0)
        self.assertIsNone(parse_probability('{"probability": null}'))
        for raw in ('0.35', '{"probability": "0.35"}', '{"probability": 1.4}', '{"probability": -0.1}',
                    '{"probability": true}', '{"p": 0.5}', '{"probability": 0.2, "probability": 0.9}'):
            self.assertEqual(parse_probability(raw), 'invalid', raw)

    def test_base_rate_counts_past_windows_and_never_claims_certainty(self):
        monthly = [f'2026-{m:02d}-15' for m in range(1, 13)]
        self.assertEqual(base_rate(monthly, '2026-12-31', 30), 0.99)
        self.assertEqual(base_rate([], '2026-12-31', 30), 0.01)
        sparse = ['2024-01-10', '2026-11-10']
        rate = base_rate(sparse, '2026-12-31', 30)
        self.assertGreater(rate, 0.0)
        self.assertLess(rate, 0.5)
        self.assertEqual(base_rate(['2027-06-01'], '2026-12-31', 30), 0.01,
                         'releases after the as-of date must not be counted')
        self.assertEqual(clamp(1.0), 0.99)

    def test_scoring_ignores_unresolved_and_reports_unusable_forecasts(self):
        forecasts = [
            dict(id='a', arm='base_rate', probability=0.5), dict(id='b', arm='base_rate', probability=0.5),
            dict(id='a', arm='model_only', probability=0.9), dict(id='b', arm='model_only', probability='invalid'),
            dict(id='a', arm='model_with_evidence', probability=0.9),
            dict(id='b', arm='model_with_evidence', probability=0.1),
        ]
        scores = score_forecasts(forecasts, {'a': True, 'b': False, 'c': None})
        self.assertEqual(scores['base_rate']['scored'], 2)
        self.assertEqual(scores['base_rate']['mean_brier'], 0.25)
        self.assertEqual(scores['model_only']['resolved'], 2)
        self.assertEqual(scores['model_only']['unusable'], 1, 'an invalid forecast is not silently dropped')
        self.assertEqual(scores['model_only']['mean_brier'], brier(0.9, True))
        self.assertEqual(scores['model_with_evidence']['yes_outcomes'], 1)
        self.assertLess(scores['model_with_evidence']['mean_brier'], scores['base_rate']['mean_brier'])
        self.assertIsNone(score_forecasts(forecasts, {'a': None, 'b': None})['base_rate']['mean_brier'])
