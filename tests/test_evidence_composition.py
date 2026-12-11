import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from benchmarks import evidence_composition as study


class EvidenceCompositionTest(unittest.TestCase):
    def test_exact_result_needs_both_verified_independent_sources(self):
        cases = study.cases()
        self.assertEqual(len(cases), 8)
        for case in cases:
            with self.subTest(case=case.id):
                docs, registry = study.source_packet(case)
                self.assertEqual(len({record['origin'] for record in docs}), 2)
                self.assertTrue(0 < study.oracle(case) < 1)
                self.assertEqual(study.derive(case, docs, registry), study.oracle(case))
                self.assertIsNone(study.derive(case, docs[:1], registry))
                self.assertIsNone(study.derive(case, docs[1:], registry))
                damaged = [dict(docs[0], issued_tick=4), docs[1]]
                self.assertIsNone(study.derive(case, damaged, registry))
                duplicate = [docs[0], dict(docs[1], origin=docs[0]['origin'])]
                self.assertIsNone(study.derive(case, duplicate, study.registry_for(duplicate)))

    def test_catalog_projection_separates_premises_from_saved_derivation(self):
        case = study.cases()[0]
        docs, registry = study.source_packet(case)
        with TemporaryDirectory() as tmp:
            file = Path(tmp) / 'catalog.sqlite'
            study.save(file, case, docs, registry)
            snap = study.load(file, case.id)
        text, handoff = study.prompt(snap, False), study.prompt(snap, True)
        self.assertNotIn('Catalog derivation:', text)
        self.assertIn('Catalog derivation:', handoff)
        for doc in docs:
            self.assertIn(doc['id'], text)
            self.assertIn(doc['id'], handoff)
