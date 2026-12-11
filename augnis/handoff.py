"""Read an authoritative forecast separately from model-selected explanation focus.

The caller must pin the expected snapshot hash through a trusted channel. A hash
checks integrity against that pin, not factual accuracy of the catalog inputs.
"""

from contextlib import closing
from dataclasses import dataclass
from fractions import Fraction
import hashlib
import hmac
import json
from pathlib import Path
import re
import sqlite3

FOCUSES = ('rule', 'evidence', 'assumptions')
FOCUS_SCHEMA = {'type': 'object', 'properties': {'focus': {'type': 'string', 'enum': list(FOCUSES)}},
                'required': ['focus'], 'additionalProperties': False}


def snapshot_digest(record: dict) -> str:
    data = json.dumps(record, sort_keys=True, ensure_ascii=False, allow_nan=False).encode()
    return hashlib.sha256(data).hexdigest()


@dataclass(frozen=True, slots=True)
class SourceRef:
    id: str
    origin: str
    sha256: str


@dataclass(frozen=True, slots=True)
class ForecastSnapshot:
    case_id: str
    probability: Fraction
    sha256: str
    sources: tuple[SourceRef, ...]
    rule: str
    threshold: int
    assumption: str


def project(record: dict, case_id: str, expected_sha256: str) -> ForecastSnapshot:
    """Verify a pinned composition-catalog record and create an immutable snapshot."""
    actual = snapshot_digest(record)
    if not re.fullmatch(r'[0-9a-f]{64}', expected_sha256) or not hmac.compare_digest(actual, expected_sha256):
        raise ValueError('catalog snapshot does not match the trusted pin')
    try:
        d = record['derivation']
        p = Fraction(d['probability'])
        sources = record['premises']
        ids = tuple(s['id'] for s in sources)
        origins = tuple(s['origin'] for s in sources)
        if (record['id'] != case_id or not isinstance(d['probability'], str) or not 0 <= p <= 1 or
                len(ids) != 2 or set(ids) != {f'{case_id}/X', f'{case_id}/Y'} or
                tuple(d['source_ids']) != ids or set(d['source_digests']) != set(ids) or
                any(not isinstance(o, str) or not o for o in origins) or len(set(origins)) != 2 or
                any(s['scope'] != case_id or s['id'] != f"{case_id}/{s['variable']}" for s in sources) or
                not isinstance(record['rule'], str) or not isinstance(record['independence'], str) or
                type(record['threshold']) is not int):
            raise ValueError('invalid forecast scope, fields or provenance')
        refs = []
        for s in sources:
            sha = snapshot_digest(s)
            if sha != d['source_digests'][s['id']]:
                raise ValueError('source record does not match its provenance digest')
            refs.append(SourceRef(s['id'], s['origin'], sha))
        return ForecastSnapshot(case_id, p, actual, tuple(refs), record['rule'], record['threshold'],
                                record['independence'])
    except (KeyError, TypeError, ZeroDivisionError, AttributeError) as exc:
        raise ValueError('invalid catalog record') from exc


def read_catalog(path: Path, case_id: str, expected_sha256: str) -> ForecastSnapshot:
    with closing(sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True)) as db:
        row = db.execute('SELECT payload FROM catalog WHERE id=?', (case_id,)).fetchone()
    if row is None:
        raise ValueError('no matching catalog record')
    return project(json.loads(row[0]), case_id, expected_sha256)


def parse_focus(raw: str | None) -> str | None:
    """The model may select exactly one whitelisted focus; no free text is returned."""
    if not isinstance(raw, str) or len(raw) > 1024:
        return None
    try:
        pairs = json.loads(raw, object_pairs_hook=list)
    except (ValueError, RecursionError):
        return None
    if not isinstance(pairs, list) or len(pairs) != 1 or not isinstance(pairs[0], tuple):
        return None
    key, focus = pairs[0]
    return focus if key == 'focus' and isinstance(focus, str) and focus in FOCUSES else None


def render(snapshot: ForecastSnapshot, raw_focus: str | None) -> dict:
    """Return canonical forecast fields and deterministically grounded explanation."""
    focus = parse_focus(raw_focus)
    focus_used = focus or 'rule'
    texts = {
        'rule': f'{snapshot.rule} Threshold: {snapshot.threshold}.',
        'evidence': 'The calculation uses ' + ' and '.join(f'{r.id} ({r.origin})' for r in snapshot.sources) + '.',
        'assumptions': snapshot.assumption + ' The forecast is conditional on the supplied rule and inputs.',
    }
    return {
        'forecast': {
            'case_id': snapshot.case_id,
            'probability': float(snapshot.probability),
            'probability_exact': str(snapshot.probability),
            'snapshot_sha256': snapshot.sha256,
            'sources': [{'id': s.id, 'origin': s.origin, 'sha256': s.sha256} for s in snapshot.sources],
        },
        'explanation': {'status': 'selected' if focus is not None else 'fallback',
                        'focus': focus_used, 'text': texts[focus_used]},
    }
