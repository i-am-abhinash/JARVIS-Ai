"""Bounded, reversible adaptation from explicit user-confirmed observations."""
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
import sqlite3
from uuid import uuid4


OPTIONS = {'verbosity': frozenset({'concise','detailed'}),
           'tone': frozenset({'formal','casual'})}


@dataclass(frozen=True)
class Proposal:
    id: str
    scope: str
    name: str
    value: str
    support: int
    total: int


class AdaptiveLearning:
    """Trusted host supplies feedback about a style, never inferred permissions.

    Evidence and learned preferences are scoped and independent of model weights.
    Changes require explicit approval and may be reset. No raw text is stored.
    """
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS learning_observations (
                    scope TEXT NOT NULL, event_id TEXT NOT NULL,
                    name TEXT NOT NULL, value TEXT NOT NULL,
                    accepted INTEGER NOT NULL CHECK(accepted IN (0,1)),
                    PRIMARY KEY(scope,event_id,name)
                );
                CREATE TABLE IF NOT EXISTS learning_active (
                    scope TEXT NOT NULL, name TEXT NOT NULL, value TEXT NOT NULL,
                    PRIMARY KEY(scope,name)
                );
            """)
        self._pending = {}

    @staticmethod
    def _scope(scope):
        if not isinstance(scope, str) or not scope.strip() or len(scope)>128:
            raise ValueError('Invalid learning scope')

    @staticmethod
    def _option(name, value):
        if not isinstance(name,str) or not isinstance(value,str) or value not in OPTIONS.get(name, ()):
            raise ValueError('Unsupported adaptation')

    def observe(self, scope, event_id, name, value, *, accepted, confirmed=False):
        self._scope(scope)
        self._option(name,value)
        if confirmed is not True:
            raise PermissionError('Explicit user feedback required')
        if type(accepted) is not bool or not isinstance(event_id,str) or not event_id.strip() or len(event_id)>128:
            raise ValueError('Invalid observation')
        with closing(sqlite3.connect(self.path)) as db, db:
            cur = db.execute('INSERT OR IGNORE INTO learning_observations VALUES (?,?,?,?,?)',
                             (scope,event_id,name,value,int(accepted)))
            return cur.rowcount == 1

    @staticmethod
    def _candidate(db, scope, name):
        rows = db.execute('SELECT value,COUNT(*),SUM(accepted) FROM learning_observations WHERE scope=? AND name=? GROUP BY value',
                          (scope,name)).fetchall()
        total = sum(n for _,n,_ in rows)
        # Conservative threshold: at least 5 observations and 80% of all
        # observations support one option. This is not a calibrated probability.
        for value, n, support in rows:
            if total>=5 and support>=5 and support*5>=total*4:
                return value,support,total
        return None

    def propose(self, scope, name):
        self._scope(scope)
        if name not in OPTIONS:
            raise ValueError('Unsupported adaptation')
        with closing(sqlite3.connect(self.path)) as db:
            candidate = self._candidate(db,scope,name)
        # At most one outstanding review per scope and preference.
        key = (scope,name)
        self._pending.pop(key,None)
        if candidate is None:
            return None
        if len(self._pending)>=64:
            raise RuntimeError('Too many pending adaptation proposals')
        proposal = Proposal(uuid4().hex,scope,name,*candidate)
        self._pending[key] = proposal
        return proposal

    def apply(self, proposal, *, approved):
        if not isinstance(proposal,Proposal) or type(approved) is not bool:
            raise ValueError('Explicit review decision required')
        self._scope(proposal.scope)
        self._option(proposal.name,proposal.value)
        key = (proposal.scope,proposal.name)
        if self._pending.get(key)!=proposal:
            return False
        del self._pending[key]
        if not approved:
            return False
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute('BEGIN IMMEDIATE')
            if self._candidate(db,proposal.scope,proposal.name)!=(proposal.value,proposal.support,proposal.total):
                return False
            db.execute('INSERT INTO learning_active VALUES (?,?,?) ON CONFLICT(scope,name) DO UPDATE SET value=excluded.value',
                       (proposal.scope,proposal.name,proposal.value))
        return True

    def preferences(self, scope):
        self._scope(scope)
        with closing(sqlite3.connect(self.path)) as db:
            return tuple(db.execute('SELECT name,value FROM learning_active WHERE scope=? ORDER BY name',(scope,)).fetchall())

    def reset(self, scope, name=None, *, forget_evidence=False):
        self._scope(scope)
        if name is not None and name not in OPTIONS:
            raise ValueError('Unsupported adaptation')
        if type(forget_evidence) is not bool:
            raise ValueError('Invalid deletion flag')
        where = 'scope=?' if name is None else 'scope=? AND name=?'
        args = (scope,) if name is None else (scope,name)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute('DELETE FROM learning_active WHERE '+where,args)
            if forget_evidence:
                db.execute('DELETE FROM learning_observations WHERE '+where,args)
        for key in list(self._pending):
            if key[0]==scope and (name is None or key[1]==name):
                del self._pending[key]
