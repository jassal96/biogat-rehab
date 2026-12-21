"""Ensure src/ is importable in tests regardless of whether the biogat
package is pip-installed in editable mode."""
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parent / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))