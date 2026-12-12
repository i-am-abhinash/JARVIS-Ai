import sqlite3
import tempfile
import unittest
from contextlib import closing
from dataclasses import replace
from pathlib import Path
from jarvis.core.adaptive_runtime import AdaptiveRuntime
from jarvis.core.adaptive_core import ModelReply
from jarvis.core.model_contract import ModelProfile
from jarvis.core.adaptive_stability import database_ok


class Backend:
    def respond(self,request):
        return ModelReply('candidate','fixture')


class StabilityTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.rt=AdaptiveRuntime(self.root,test_only=True)

    def review(self):
        return self.rt.prepare_task('text_stats',(('text','one two'),))

    def test_health_without_model(self):
        h=self.rt.health()
        self.assertTrue(h.database_ok)
        self.assertEqual(h.unresolved_executions,0)
        self.assertTrue(h.test_only)
        self.assertFalse(h.production_ready)
        self.assertIsNone(h.model_version)

    def test_backup_snapshot_consistent(self):
        self.rt.remember('sorting','array',consent=True)
        backup=self.rt.backup()
        self.assertTrue(database_ok(backup))
        self.rt.remember('sorting','changed',consent=True)
        with closing(sqlite3.connect(backup)) as db:
            self.assertEqual(db.execute('SELECT value FROM adaptive_memory_v02').fetchone()[0],'array')
        self.assertNotEqual(backup,self.rt.backup())
        self.assertEqual(backup.parent,self.rt.root/'backups')

    def test_completed_execution_not_unresolved(self):
        review=self.review()
        self.assertEqual(self.rt.execute(review,approved=True).status,'verified')
        self.assertEqual(self.rt.unresolved_executions(),())
        self.assertEqual(self.rt.execute(review,approved=True).status,'invalid_review')

    def test_forged_review_does_not_consume_original(self):
        review=self.review()
        forged=replace(review,risk=3)
        self.assertEqual(self.rt.execute(forged,approved=True).status,'invalid_review')
        self.assertEqual(self.rt.execute(review,approved=True).status,'verified')

    def test_interruption_persists_and_blocks_new_actions(self):
        review=self.review()
        self.assertTrue(self.rt.journal.begin(review.token))
        reopened=AdaptiveRuntime(self.root,test_only=True)
        self.assertEqual(reopened.unresolved_executions(),(review.token,))
        new=reopened.prepare_task('text_stats',(('text','test'),))
        with self.assertRaises(RuntimeError):
            reopened.execute(new,approved=True)
        with self.assertRaises(PermissionError):
            reopened.acknowledge_execution(review.token)
        self.assertTrue(reopened.acknowledge_execution(review.token,confirmed=True))
        self.assertEqual(reopened.execute(new,approved=True).status,'verified')
        self.assertEqual(reopened.execute(review,approved=True).status,'invalid_review')

    def test_finish_failure_never_retries_file_write(self):
        rt=AdaptiveRuntime(self.root,test_only=True,allow_notes=True)
        review=rt.prepare_task('create_note',(('name','note.txt'),('text','hello')))
        def broken(*args):
            raise OSError('simulated storage failure')
        rt.journal.finish=broken
        with self.assertRaises(OSError):
            rt.execute(review,approved=True)
        self.assertEqual((rt.workspace/'note.txt').read_text(),'hello')
        reopened=AdaptiveRuntime(self.root,test_only=True,allow_notes=True)
        self.assertEqual(reopened.unresolved_executions(),(review.token,))
        self.assertEqual(reopened.execute(review,approved=True).status,'invalid_review')
        self.assertEqual((rt.workspace/'note.txt').read_text(),'hello')

    def test_corrupt_database_not_recreated(self):
        root=self.root/'broken'/'normal'
        root.mkdir(parents=True)
        path=root/'adaptive.db'
        path.write_bytes(b'not a sqlite database')
        with self.assertRaises(RuntimeError):
            AdaptiveRuntime(self.root/'broken')
        self.assertEqual(path.read_bytes(),b'not a sqlite database')

    def test_atomic_feedback_rollback(self):
        self.rt.install_test_model(ModelProfile('fixture',frozenset({'conversation'})),Backend())
        turn=self.rt.ask('hello')
        with closing(sqlite3.connect(self.rt.root/'adaptive.db')) as db, db:
            db.execute('DELETE FROM adaptive_turns WHERE id=?',(turn.id,))
        with self.assertRaises(ValueError):
            self.rt.feedback(turn.id,accepted=True)
        self.assertEqual(self.rt.report().feedback_acceptance.total,0)

    def test_atomic_feedback_success(self):
        self.rt.install_test_model(ModelProfile('fixture',frozenset({'conversation'})),Backend())
        turn=self.rt.ask('hello')
        self.rt.feedback(turn.id,accepted=True)
        self.assertEqual(self.rt.store.feedback_counts(),(1,0))
        self.assertEqual(self.rt.report().feedback_acceptance.rate,1)
        self.assertEqual(self.rt.health().model_version,'fixture')

    def test_test_backups_separate_from_normal(self):
        normal=AdaptiveRuntime(self.root)
        self.assertNotEqual(self.rt.backup().parent,normal.backup().parent)
