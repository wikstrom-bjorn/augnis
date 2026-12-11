import unittest
from tempfile import TemporaryDirectory
from pathlib import Path

from benchmarks import transfer_mapping as study


class HiddenMappingTest(unittest.TestCase):
    def test_graph_matcher_recovers_permutations_and_abstains(self):
        targets = study.targets()
        self.assertEqual(len(targets), 12)
        self.assertEqual(sum(t.answer is None for t in targets), 3)
        with TemporaryDirectory() as tmp:
            graph = study.make_graph(Path(tmp), targets)
            for t in targets:
                with self.subTest(target=t.id):
                    answer, count = study.structural(graph, t.id)
                    self.assertEqual(answer, t.answer)
                    if answer:
                        self.assertEqual(count, 1)
                        self.assertEqual(study.forecast(t, answer), study.oracle(t))
                    else:
                        self.assertNotEqual(count, 1)

    def test_mapping_parser_distinguishes_abstention_from_invalid_output(self):
        self.assertEqual(study.parse_mapping('{"rule":"none","roles":[]}'), ('abstain', None))
        self.assertEqual(study.parse_mapping('{"rule":"M1","roles":["D","B","C","A"]}'),
                         ('mapped', ('M1', ('D', 'B', 'C', 'A'))))
        for raw in ('{"rule":"M1","roles":["D","D","C","A"]}',
                    '{"rule":"M1","rule":"none","roles":[]}', 'No rule',
                    '{"rule":"none","roles":["A"]}'):
            self.assertEqual(study.parse_mapping(raw), ('parse_error', None))
