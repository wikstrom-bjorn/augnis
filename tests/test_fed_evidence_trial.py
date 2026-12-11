import unittest

from benchmarks.fed_evidence_trial import catalog, rule, grade, parse_answer


class EvidenceTrialTest(unittest.TestCase):
    def test_revision_and_scope(self):
        rows = [
            ('iorb', '2024-08-01', '2024-07-31', 'A', '5.4'),
            ('iorb', '2024-09-19', '2024-09-18', 'B', '4.9'),
            ('range', '2024-09-19', '2024-09-18', 'C', '4.75/5'),
            ('iorb', '2024-09-19', '2024-09-20', 'D', '8'),
        ]
        with catalog(rows) as select:
            for day, expected in [('2024-09-18', ('5.4', 'A')), ('2024-09-19', ('4.9', 'B'))]:
                self.assertEqual(select('iorb', day), expected)
                self.assertEqual(rule(rows, 'iorb', day), expected)
            self.assertEqual(select('effr', '2024-09-19'), (None, None))
        with catalog(rows + [('iorb', '2024-09-19', '2024-09-18', 'E', '7')]) as select:
            self.assertEqual(select('iorb', '2024-09-19'), (None, None))

    def test_strict_contract_and_provenance(self):
        self.assertEqual(parse_answer('{"value":"4.90", "source":"I20240918"}', 'iorb'), ('4.9', 'I20240918'))
        self.assertEqual(parse_answer('{"value":null, "source":null}', 'iorb'), (None, None))
        for raw in ('bad', '{"value":"4.9","value":"5","source":"B"}', '{"value":null,"source":"B"}'):
            self.assertIsNone(parse_answer(raw, 'iorb'))
        g = {'value': '4.9', 'source': 'B'}
        self.assertEqual(grade(('4.9', 'A'), g), 'unsupported')
        self.assertEqual(grade(('4.9', 'B'), g), 'grounded')
        self.assertEqual(grade((None, None), g), 'missed')
        self.assertEqual(grade(None, g), 'invalid')
        self.assertEqual(grade((None, None), {'value': None, 'source': None}), 'abstained')
