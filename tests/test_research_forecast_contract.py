import unittest

from benchmarks.forecast_contract import parse_forecast


class ResearchForecastContractTest(unittest.TestCase):
    def test_strict_contract_does_not_score_prompt_echo(self):
        samples = {
            'Probability range is 0–100%. My final estimate is 35%.': None,
            '{"probability": 0.35}': 0.35,
            '{"probability": 0}': 0,
            '{"probability": 1}': 1,
            '{"probability": 35}': None,
            '{"probability": true}': None,
            '{"probability": "0.35"}': None,
            '{"probability": NaN}': None,
            '{"probability": 1e9999}': None,
            '{"probability": 0.2, "probability": 0.8}': None,
            '{"probability": 0.35, "other": 10}': None,
            '```json\n{"probability": 0.35}\n```': None,
        }
        for response, expected in samples.items():
            with self.subTest(response=response):
                self.assertEqual(parse_forecast(response), expected)
