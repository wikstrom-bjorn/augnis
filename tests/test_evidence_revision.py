import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from benchmarks import evidence_revision as r


class EvidenceRevisionTest(unittest.TestCase):
    def test_accepts_verified_change_and_reloads_without_context(self):
        c = r.cases()[0]
        packet, registry = r.instrument_packet(c)
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / 'ledger.sqlite'
            decision = r.revise(c.public(), packet, registry)
            self.assertEqual((decision['status'], decision['after']), ('updated', 'serial'))
            r.persist(path, c.public(), decision)
            self.assertEqual(r.replay(path, c.public()), (0.0, 'parallel'))

    def test_tampering_wrong_scope_and_conflicting_records_do_not_update(self):
        cases = {c.id: c for c in r.cases()}
        for id_ in ('wrong-version', 'conflicting', 'missing', 'untrusted'):
            case = cases[id_]
            packet, registry = r.instrument_packet(case)
            with self.subTest(id=id_):
                d = r.revise(case.public(), packet, registry)
                self.assertEqual(d['status'], 'abstain')
                self.assertEqual(d['before'], d['after'])
        c = r.cases()[0]
        packet, registry = r.instrument_packet(c)
        packet[0]['b_start'] = 0
        self.assertEqual(r.revise(c.public(), packet, registry)['status'], 'abstain')
