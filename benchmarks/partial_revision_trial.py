"""Paired partial-revision trial with equally guarded flat and indexed rules."""

import sqlite3


def resolve(visible):
    if not visible:
        return 'insufficient', ()
    values = {row[0] for row in visible}
    return (next(iter(values)) if len(values) == 1 else 'conflict',
            tuple(sorted({source for _, source in visible})))


class FlatRules:
    """Stateless per-query filtering over all typed facts; combines rules."""

    def __init__(self, rows):
        self.rows = tuple(tuple(row) for row in rows)
        self.examined = 0

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return None

    def get(self, key, version):
        self.examined += len(self.rows)
        candidates = [r for r in self.rows if r[0] == key and r[1] <= version]
        cutoff = max((r[1] for r in candidates), default=None)
        return resolve([(r[2], r[3]) for r in candidates if r[1] == cutoff])


class RevisionCatalog:
    """Versioned per-field catalogue with independently indexed resolution."""

    def __init__(self, rows):
        self.rows = rows
        self.examined = 0

    def __enter__(self):
        self.db = sqlite3.connect(':memory:')
        self.db.executescript('''
            CREATE TABLE evidence(field TEXT, version INTEGER, value TEXT, source TEXT,
                                  PRIMARY KEY(field, version, source));
        ''')
        self.db.executemany('INSERT INTO evidence VALUES (?,?,?,?)', self.rows)
        return self

    def __exit__(self, *_):
        self.db.close()

    def get(self, key, version):
        rows = self.db.execute('''SELECT value, source FROM evidence WHERE field=? AND version=(
            SELECT max(version) FROM evidence WHERE field=? AND version<=?)''',
                               (key, key, version)).fetchall()
        self.examined += len(rows)
        return resolve(rows)


def answer(store, version, alias, method, mode):
    if method not in ('exists', 'is_file', 'is_dir') or mode not in ('default', 'never'):
        raise ValueError('query outside benchmark grammar')
    evidence = set()

    def read(field):
        val, ids = store.get(field, version)
        evidence.update(ids)
        return val

    def out(value):
        return value, tuple(sorted(evidence))

    rule = read(method + ('.default' if mode == 'default' else '.keyword'))
    if rule == 'absent':
        return out('TypeError')
    if rule in ('insufficient', 'conflict'):
        return out(rule)
    if rule not in ('follow', 'local'):
        raise ValueError('unexpected rule')
    kind = read('entry.' + alias)
    if kind == 'link' and rule == 'follow':
        kind = read('target.' + alias)
    if kind in ('insufficient', 'conflict'):
        return out(kind)
    if kind not in ('link', 'file', 'dir', 'missing'):
        raise ValueError('unexpected entry kind')
    return out(kind != 'missing' if method == 'exists' else kind == {'is_file': 'file', 'is_dir': 'dir'}[method])


def guard(candidate, permitted):
    value, sources = candidate
    if not (type(value) is bool or (isinstance(value, str) and value in ('TypeError', 'insufficient', 'conflict'))):
        raise ValueError('invalid type or status')
    if not isinstance(sources, tuple) or tuple(sorted(set(sources))) != sources or not set(sources) <= permitted:
        raise ValueError('invalid or unknown provenance')
    if not sources and value != 'insufficient':
        raise ValueError('missing provenance')
    return {'value': value, 'sources': list(sources)}
