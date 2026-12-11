"""Prospective forecasts with mechanical resolution.

Questions are binary and resolve against a live source after a declared date, so no
human adjudicates. Forecasts are locked before the resolution window opens.
"""

import json
import re
from datetime import date

ARMS = ('base_rate', 'model_only', 'model_with_evidence')
PROBABILITY = re.compile(r'0?\.\d+|[01](?:\.0+)?')


def parse_probability(raw):
    """Return a probability in [0, 1], None for an explicit refusal, or 'invalid'."""
    try:
        payload = json.loads(raw, object_pairs_hook=_unique)
    except (ValueError, TypeError):
        return 'invalid'
    if not isinstance(payload, dict) or set(payload) != {'probability'}:
        return 'invalid'
    value = payload['probability']
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return 'invalid'
    value = float(value)
    return value if 0.0 <= value <= 1.0 else 'invalid'


def _unique(pairs):
    out = dict(pairs)
    if len(out) != len(pairs):
        raise ValueError('duplicate key')
    return out


def clamp(probability, floor=0.01):
    """Keep scores finite without letting an arm claim certainty it cannot have."""
    return min(max(probability, floor), 1.0 - floor)


def base_rate(release_dates, as_of, horizon_days, floor=0.01):
    """Share of equal-length past windows that contained at least one release."""
    as_of = date.fromisoformat(as_of)
    days = sorted({date.fromisoformat(d) for d in release_dates if date.fromisoformat(d) <= as_of})
    if not days:
        return floor
    windows, hits, cursor = 0, 0, as_of
    earliest = days[0]
    while cursor - earliest >= date.resolution * horizon_days and windows < 24:
        start = cursor - date.resolution * horizon_days
        windows += 1
        hits += any(start < day <= cursor for day in days)
        cursor = start
    if windows == 0:
        return floor
    return clamp(hits / windows, floor)


def brier(probability, outcome):
    return round((probability - (1.0 if outcome else 0.0)) ** 2, 6)


def score_forecasts(forecasts, outcomes):
    """Brier per arm over resolved questions only; unresolved questions are reported, not scored."""
    per_arm = {}
    for arm in ARMS:
        rows = [(f, outcomes[f['id']]) for f in forecasts
                if f['arm'] == arm and outcomes.get(f['id']) is not None]
        scored = [(f, o) for f, o in rows if isinstance(f['probability'], float)]
        per_arm[arm] = dict(
            resolved=len(rows),
            scored=len(scored),
            unusable=len(rows) - len(scored),
            mean_brier=round(sum(brier(clamp(f['probability']), o) for f, o in scored) / len(scored), 6)
            if scored else None,
            mean_probability=round(sum(f['probability'] for f, _ in scored) / len(scored), 4) if scored else None,
            yes_outcomes=sum(1 for _, o in scored if o),
        )
    return per_arm
