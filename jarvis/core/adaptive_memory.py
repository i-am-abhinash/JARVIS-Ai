"""Explicit, scoped, local memory for the adaptive core."""
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
import re
import sqlite3
import time


@dataclass(frozen=True)
class Memory:
    key: str
    value: str
    kind: str
    source: str


def _tokens(text):
    return set(re.findall(r'\w+', text.casefold()))


class AdaptiveMemory:
    def __init__(self, path: str | Path, clock=time.time):
        self.path = Path(path)
        self.clock = clock
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute('''CREATE TABLE IF NOT EXISTS adaptive_memory_v02 (
                scope TEXT NOT NULL, key TEXT NOT NULL, value TEXT NOT NULL,
                kind TEXT NOT NULL, source TEXT NOT NULL, expires REAL,
                PRIMARY KEY(scope, key))''')

    @staticmethod
    def _scope(scope):
        if not isinstance(scope, str) or not scope.strip() or len(scope) > 128:
            raise ValueError('Invalid scope')

    def remember(self, scope, key, value, *, kind='fact', source='user',
                 consent=False, ttl_seconds=None):
        self._scope(scope)
        if consent is not True:
            raise PermissionError('Explicit consent required')
        if not isinstance(key, str) or not key.strip() or len(key) > 128:
            raise ValueError('Invalid key')
        if not isinstance(value, str) or not value.strip() or len(value) > 2048:
            raise ValueError('Invalid value')
        if kind not in ('fact', 'experience') or source not in ('user', 'verified_tool'):
            raise ValueError('Unsupported memory type or source')
        if ttl_seconds is not None and (type(ttl_seconds) is not int or not 1 <= ttl_seconds <= 31536000):
            raise ValueError('Invalid retention period')
        expiry = None if ttl_seconds is None else self.clock() + ttl_seconds
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute('''INSERT INTO adaptive_memory_v02 VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(scope,key) DO UPDATE SET value=excluded.value,
                kind=excluded.kind, source=excluded.source, expires=excluded.expires''',
                (scope, key, value, kind, source, expiry))

    def recall(self, scope, query, limit=5):
        self._scope(scope)
        if not isinstance(query, str) or len(query) > 8192 or type(limit) is not int or not 1 <= limit <= 20:
            raise ValueError('Invalid query or limit')
        terms = _tokens(query)
        if not terms:
            return ()
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute('DELETE FROM adaptive_memory_v02 WHERE scope=? AND expires<=?', (scope, self.clock()))
            rows = db.execute('SELECT key,value,kind,source FROM adaptive_memory_v02 WHERE scope=?', (scope,)).fetchall()
        ranked = [(len(terms & _tokens(key + ' ' + value)), Memory(key,value,kind,source)) for key,value,kind,source in rows]
        ranked.sort(key=lambda item: (-item[0], item[1].key))
        return tuple(item for score,item in ranked if score)[:limit]

    def forget(self, scope, key=None):
        self._scope(scope)
        with closing(sqlite3.connect(self.path)) as db, db:
            if key is None:
                cur = db.execute('DELETE FROM adaptive_memory_v02 WHERE scope=?', (scope,))
            else:
                cur = db.execute('DELETE FROM adaptive_memory_v02 WHERE scope=? AND key=?', (scope,key))
            return cur.rowcount
