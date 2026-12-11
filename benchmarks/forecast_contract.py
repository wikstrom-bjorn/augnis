"""Strict model-output contract for future Augnis research runs."""

import json

FORECAST_INSTRUCTION = (
    'Return only a JSON object {"probability": 0.35}, using your own '
    'numeric probability of YES in [0, 1]. Do not include any other fields or text.'
)


def parse_forecast(response: str) -> float | None:
    """Return a probability or None for invalid model output; never repair it."""
    try:
        pairs = json.loads(response, object_pairs_hook=list)
    except (ValueError, RecursionError):
        return None
    if not isinstance(pairs, list) or len(pairs) != 1:
        return None
    pair = pairs[0]
    if not isinstance(pair, tuple) or pair[0] != "probability":
        return None
    value = pair[1]
    if type(value) not in (int, float) or not 0 <= value <= 1:
        return None
    return float(value)
