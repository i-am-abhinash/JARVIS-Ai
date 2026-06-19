import pytest
import tempfile
import os
from jarvis.memory.memory_manager import MemoryManager

@pytest.fixture
def memory_manager():
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    
    mm = MemoryManager(path)
    yield mm
    
    if os.path.exists(path):
        try:
            os.remove(path)
        except:
            pass
