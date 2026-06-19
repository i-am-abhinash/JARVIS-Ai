import sqlite3
import pytest

def test_memory_manager_schema_creation(memory_manager):
    # Schema should already be created by MemoryManager initialization
    res = memory_manager.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [row["name"] for row in res]
    assert "learned_patterns" in tables
    assert "activity_logs" in tables
    assert "preferences" in tables

def test_memory_manager_execute(memory_manager):
    memory_manager.execute_insert("INSERT INTO preferences (key, value) VALUES (?, ?)", ("test_key", "test_val"))
    res = memory_manager.execute("SELECT value FROM preferences WHERE key = ?", ("test_key",))
    assert len(res) == 1
    assert res[0]["value"] == "test_val"

def test_memory_manager_rollback(memory_manager):
    try:
        with memory_manager.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("INSERT INTO preferences (key, value) VALUES (?, ?)", ("fail_key", "val"))
            # Execute invalid query to trigger rollback
            cursor.execute("INVALID SQL")
    except Exception:
        pass
        
    res = memory_manager.execute("SELECT * FROM preferences WHERE key = 'fail_key'")
    assert len(res) == 0

def test_memory_manager_connection_closure(memory_manager):
    # Context manager should close the connection
    conn = None
    with memory_manager.get_connection() as c:
        conn = c
        
    with pytest.raises(sqlite3.ProgrammingError):
        conn.cursor()
