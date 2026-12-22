"""Load only the native package explicitly installed by the owner."""

import os
from pathlib import Path
import sys


def load_assistant():
    sibling = Path(__file__).resolve().parents[3] / "model" / "general_assistant"
    folder = Path(os.environ.get("JARVIS_NATIVE_DIR", sibling)).resolve()
    for name in (
        "arithmetic.py",
        "companion.py",
        "native.py",
        "native.json",
        "intent.py",
        "preferences.py",
    ):
        if not (folder / name).is_file():
            raise FileNotFoundError(
                f"Missing {folder/name}. Set JARVIS_NATIVE_DIR to your trusted general_assistant folder."
            )
    sys.path.insert(0, str(folder))
    try:
        for name in ("arithmetic", "companion", "native", "preferences", "intent"):
            if (
                name in sys.modules
                and Path(sys.modules[name].__file__).resolve().parent != folder
            ):
                raise ImportError(
                    f"Unexpected module {name}. Restart with a clean Python environment."
                )
        import companion

        try:
            companion.native.model()
        except (TypeError, KeyError, ValueError, OverflowError) as exc:
            raise ValueError(
                "Invalid native.json. Restore it from the matching model checkout."
            ) from exc
        return companion.Assistant()
    finally:
        sys.path.remove(str(folder))
