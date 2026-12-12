import tempfile
import unittest
from pathlib import Path
from jarvis.core.adaptive_memory import AdaptiveMemory


class MemoryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / 'memory.db'
        self.now = 100
        self.mem = AdaptiveMemory(self.path, lambda: self.now)

    def test_consent(self):
        with self.assertRaises(PermissionError):
            self.mem.remember('a','python','secret')
        self.assertEqual(self.mem.recall('a','python'), ())

    def test_persistence_and_scope(self):
        self.mem.remember('a','python','prefer Python',consent=True)
        reopened = AdaptiveMemory(self.path, lambda: self.now)
        self.assertEqual(reopened.recall('a','python')[0].value,'prefer Python')
        self.assertEqual(reopened.recall('b','python'), ())

    def test_expiry(self):
        self.mem.remember('a','python','temporary',consent=True,ttl_seconds=2)
        self.now += 2
        self.assertEqual(self.mem.recall('a','python'), ())

    def test_revision_and_delete(self):
        self.mem.remember('a','python','old',consent=True)
        self.mem.remember('a','python','new',consent=True)
        self.mem.remember('b','python','other',consent=True)
        self.assertEqual(self.mem.recall('a','python')[0].value,'new')
        self.assertEqual(self.mem.forget('a','python'),1)
        self.assertEqual(self.mem.recall('a','python'), ())
        self.assertEqual(self.mem.recall('b','python')[0].value,'other')

    def test_rank_and_limit(self):
        self.mem.remember('a','python','array sort',consent=True)
        self.mem.remember('a','java','array',consent=True)
        self.assertEqual(self.mem.recall('a','python array',1)[0].key,'python')
        self.assertEqual(self.mem.recall('a','unrelated'), ())

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            self.mem.remember('','x','y',consent=True)
        with self.assertRaises(ValueError):
            self.mem.remember('a','x','y',consent=True,ttl_seconds=-1)
        with self.assertRaises(ValueError):
            self.mem.recall('a','python',0)
