"""Engines and scoring for the single-delta propagation trial.

Each engine sees only the locked pre-change structure and one revealed member.
No engine can read the sealed cohort key.
"""

import re

STOPWORDS = frozenset('''a an and are as at be been but by can for from has have if in into is it its may
не no not of on or over per return returns same such than that the their then there these this to true false
under up use used uses using was were when where which while who with within without you your'''.split())
KEYWORD_THRESHOLD = 0.2
PARAM_THRESHOLD = 0.5
DOTTED = re.compile(r'[a-z_]{2,}\.[a-z_]{2,}')


def tokens(text):
    return {w for w in re.findall(r'[a-z]{3,}', text.lower()) if w not in STOPWORDS}


def jaccard(left, right):
    if not left and not right:
        return 1.0
    union = left | right
    return len(left & right) / len(union) if union else 1.0


def cohorts(signatures, minimum=2):
    """Group members by a parameter name that appeared after the baseline version."""
    baseline = min(signatures)
    found = {}
    for version in sorted(signatures):
        if version == baseline:
            continue
        for member, params in signatures[version].items():
            before = signatures[baseline].get(member)
            if before is None:
                continue
            for added in set(params) - set(before):
                group = found.setdefault(added, {})
                group.setdefault(member, version)
    return {name: group for name, group in sorted(found.items()) if len(group) >= minimum}


def _flag_none(universe, revealed):
    return set()


def _flag_all(universe, revealed):
    return set(universe) - {revealed}


def _flag_keyword(universe, revealed):
    target = tokens(universe[revealed]['doc'])
    return {m for m, f in universe.items()
            if m != revealed and jaccard(target, tokens(f['doc'])) >= KEYWORD_THRESHOLD}


def _flag_graph(universe, revealed):
    """Typed structure: same declaring container and a matching parameter profile."""
    anchor = universe[revealed]
    return {m for m, f in universe.items()
            if m != revealed and f['container'] == anchor['container']
            and jaccard(set(anchor['params']), set(f['params'])) >= PARAM_THRESHOLD}


def leaf(member):
    return member.rsplit('.', 1)[-1]


def operations(text):
    return set(DOTTED.findall(text.lower()))


def _flag_graph_crossing(universe, revealed):
    """Containment plus two declared relations that cross container boundaries.

    same_leaf: an identically named member declared elsewhere.
    shared_operation: both docstrings name the same dotted underlying operation.
    """
    anchor = universe[revealed]
    anchor_ops = operations(anchor['doc'])
    flagged = _flag_graph(universe, revealed)
    for m, f in universe.items():
        if m == revealed:
            continue
        if leaf(m) == leaf(revealed) and f['container'] != anchor['container']:
            flagged.add(m)
        elif anchor_ops and anchor_ops & operations(f['doc']):
            flagged.add(m)
    return flagged


ENGINES = {'none': _flag_none, 'all': _flag_all, 'keyword': _flag_keyword, 'graph': _flag_graph,
           'graph_crossing': _flag_graph_crossing}


def score_trial(truth, flagged):
    return dict(true_positive=len(truth & flagged), false_positive=len(flagged - truth),
                false_negative=len(truth - flagged))


def rates(counts):
    tp, fp, fn = counts['true_positive'], counts['false_positive'], counts['false_negative']
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return dict(precision=round(precision, 4), recall=round(recall, 4), f1=round(f1, 4), **counts)
