import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from benchmarks import transfer_smoke as study


class TransferSmokeTest(unittest.TestCase):
    def test_artifacts_match_cases_without_scoring_format_failure(self):
        cases = study.dev_cases()
        self.assertEqual([case.outcome for case in cases], [False, True, True, False])
        self.assertEqual(len({case.family for case in cases}), 2)
        for case in cases:
            prompts = [study.prompt_for(case, arm) for arm in study.ARMS]
            self.assertTrue(all(case.facts in prompt for prompt in prompts))
            self.assertEqual(len(set(prompts)), 3)
        with TemporaryDirectory() as tmp:
            folder = Path(tmp) / 'run'
            responses = iter(['0–100%'] + ['{"probability": 0.5}'] * 11)
            result = study.run(folder, cases, lambda _: next(responses), {'model': 'test-double'})
            rows = [json.loads(line) for line in (folder / 'attempts.jsonl').read_text().splitlines()]
            self.assertEqual(len(rows), 12)
            self.assertEqual(len({(r['case_id'], r['arm']) for r in rows}), 12)
            self.assertEqual(rows[0]['raw_response'], '0–100%')
            self.assertEqual(rows[0]['status'], 'parse_error')
            self.assertIsNone(rows[0]['probability'])
            self.assertEqual(result['complete_cases'], 3)
            self.assertEqual(sum(r['valid'] for r in result['arms'].values()), 11)
            self.assertTrue(all(r['matched_brier'] == 0.25 for r in result['arms'].values()))
            self.assertEqual(json.loads((folder / 'manifest.json').read_text())['settings']['model'], 'test-double')
