"""Release-candidate persistence helpers; no automatic replay of actions."""
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
import sqlite3
from uuid import uuid4


@dataclass(frozen=True)
class Health:
    database_ok: bool
    unresolved_executions: int | None
    model_version: str | None
    test_only: bool
    telemetry_errors: int
    production_ready: bool = False


class RuntimeJournal:
    """Local single-host journal. An interrupted attempt is uncertain, not retryable."""
    def __init__(self,path):
        self.path=Path(path)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS runtime_execution_journal (
                token TEXT PRIMARY KEY, status TEXT NOT NULL
            )""")

    def begin(self,token):
        with closing(sqlite3.connect(self.path)) as db, db:
            cur=db.execute("INSERT OR IGNORE INTO runtime_execution_journal VALUES (?, 'pending')",(token,))
            return cur.rowcount==1

    def finish(self,token,status):
        if status not in ('verified','failed','denied','expired','invalid_review'):
            raise ValueError('Invalid execution outcome')
        with closing(sqlite3.connect(self.path)) as db, db:
            cur=db.execute("UPDATE runtime_execution_journal SET status=? WHERE token=? AND status='pending'",(status,token))
            if cur.rowcount!=1:
                raise RuntimeError('No pending execution')

    def unresolved(self):
        with closing(sqlite3.connect(self.path)) as db:
            return tuple(row[0] for row in db.execute("SELECT token FROM runtime_execution_journal WHERE status='pending' ORDER BY token"))

    def acknowledge(self,token,*,confirmed=False):
        if confirmed is not True:
            raise PermissionError('Inspect possible side effects before acknowledgment')
        with closing(sqlite3.connect(self.path)) as db, db:
            return db.execute("UPDATE runtime_execution_journal SET status='acknowledged' WHERE token=? AND status='pending'",(token,)).rowcount==1


def database_ok(path):
    try:
        uri=Path(path).resolve().as_uri()+'?mode=ro'
        with closing(sqlite3.connect(uri,uri=True)) as db:
            return db.execute('PRAGMA quick_check').fetchall()==[('ok',)]
    except (OSError,sqlite3.Error):
        return False


def backup_database(source,directory):
    """Create a new consistent SQLite snapshot, never overwrite a backup."""
    source=Path(source).resolve(strict=True)
    directory=Path(directory)
    directory.mkdir(parents=True,exist_ok=True)
    dest=directory/('adaptive-'+uuid4().hex+'.db')
    with dest.open('xb'):
        pass
    try:
        with closing(sqlite3.connect(source.as_uri()+'?mode=ro',uri=True)) as src, closing(sqlite3.connect(dest)) as dst:
            src.backup(dst)
        if not database_ok(dest):
            raise RuntimeError('Backup integrity check failed')
        return dest
    except BaseException:
        dest.unlink(missing_ok=True)
        raise
