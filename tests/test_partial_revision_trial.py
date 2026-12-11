import unittest

from benchmarks.partial_revision_trial import FlatRules, RevisionCatalog, answer, guard


class PartialRevisionTest(unittest.TestCase):
    def test_external_oracle_distinguishes_broken_link_from_missing(self):
        import sys
        from benchmarks.run_partial_revision import oracle

        real = oracle(sys.executable)
        self.assertIs(real['broken/exists/default'], False)
        self.assertIs(real['missing/exists/default'], False)
        if sys.version_info.minor >= 12:
            self.assertIs(real['broken/exists/never'], True)
            self.assertIs(real['missing/exists/never'], False)
        else:
            self.assertEqual(real['broken/exists/never'], 'TypeError')

    def test_grade_keeps_value_and_provenance_separate(self):
        from benchmarks.run_partial_revision import grade

        self.assertEqual(grade({'value': True, 'sources': ['A']}, True, ['B']), (True, False))
        self.assertEqual(grade({'value': False, 'sources': ['B']}, True, ['B']), (False, True))

    def test_scoped_version_deltas_do_not_replace_sibling_rules(self):
        rows = [
            ('exists.default', 11, 'follow', 'D1'), ('exists.keyword', 11, 'absent', 'D1'),
            ('is_file.default', 11, 'follow', 'D2'), ('is_file.keyword', 11, 'absent', 'D2'),
            ('exists.keyword', 12, 'local', 'E1'), ('is_file.keyword', 13, 'local', 'E2'),
            ('entry.a', 11, 'link', 'F1'), ('target.a', 11, 'file', 'F2'),
        ]
        for engine in (FlatRules, RevisionCatalog):
            with engine(rows) as store:
                self.assertEqual(answer(store, 12, 'a', 'exists', 'never'), (True, ('E1', 'F1')))
                self.assertEqual(answer(store, 12, 'a', 'is_file', 'never'), ('TypeError', ('D2',)))
                self.assertEqual(answer(store, 12, 'a', 'is_file', 'default'), (True, ('D2', 'F1', 'F2')))
                self.assertEqual(answer(store, 13, 'a', 'is_file', 'never'), (False, ('E2', 'F1')))
                self.assertEqual(answer(store, 11, 'a', 'exists', 'never'), ('TypeError', ('D1',)))

    def test_missing_and_conflicting_evidence_remain_distinct(self):
        rows = [('exists.default', 11, 'follow', 'D1'), ('entry.a', 11, 'link', 'F1'),
                ('entry.b', 11, 'file', 'F2'), ('entry.b', 11, 'missing', 'F3')]
        for engine in (FlatRules, RevisionCatalog):
            with engine(rows) as store:
                self.assertEqual(answer(store, 12, 'a', 'exists', 'default'), ('insufficient', ('D1', 'F1')))
                self.assertEqual(answer(store, 12, 'b', 'exists', 'default'), ('conflict', ('D1', 'F2', 'F3')))

    def test_guard_does_not_render_model_values_or_invent_sources(self):
        expected = guard((True, ('D1', 'F1')), {'D1', 'F1'})
        self.assertEqual(expected, {'value': True, 'sources': ['D1', 'F1']})
        with self.assertRaises(ValueError):
            guard((True, ('forged',)), {'D1'})
        with self.assertRaises(ValueError):
            guard((1, ('D1',)), {'D1'})
