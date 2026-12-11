import copy
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from augnis.handoff import project, read_catalog, render
from benchmarks import evidence_composition as source


class HandoffTest(unittest.TestCase):
    def snapshot(self):
        c = source.cases()[0]
        docs, registry = source.source_packet(c)
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / 'catalog.sqlite'
            source.save(path, c, docs, registry)
            snap = read_catalog(path, c.id, source.digest(source.load(path, c.id)))
        return snap

    def test_numeric_fields_and_sources_cannot_be_overwritten(self):
        snap = self.snapshot()
        base = render(snap, None)
        for raw in ('{"focus":"rule","probability":0.01}', '{"focus":"evidence","source_ids":["invented"]}',
                    '{"focus":"assumptions","focus":"rule"}', 'explain freely', None):
            with self.subTest(raw=raw):
                result = render(snap, raw)
                self.assertEqual(result['forecast'], base['forecast'])
                self.assertEqual(result['explanation']['status'], 'fallback')
        changed_focus = render(snap, '{"focus":"evidence"}')
        self.assertEqual(changed_focus['forecast'], base['forecast'])
        self.assertEqual(changed_focus['explanation']['focus'], 'evidence')
        self.assertIn(snap.sources[0].id, changed_focus['explanation']['text'])

    def test_tampering_and_source_hash_disagreement_fail_closed(self):
        c = source.cases()[0]
        docs, registry = source.source_packet(c)
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / 'catalog.sqlite'
            source.save(path, c, docs, registry)
            record = source.load(path, c.id)
        prior = source.digest(record)
        changed = copy.deepcopy(record)
        changed['derivation']['probability'] = '1/100'
        with self.assertRaises(ValueError):
            project(changed, c.id, prior)
        changed = copy.deepcopy(record)
        changed['premises'][0]['issued_tick'] = 2
        with self.assertRaises(ValueError):
            project(changed, c.id, source.digest(changed))
