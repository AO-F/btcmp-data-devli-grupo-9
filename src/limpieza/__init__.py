"""Módulos de limpieza (`sucio` -> `limpio`) por dominio."""

import sys
from pathlib import Path

_SRC = str(Path(__file__).resolve().parent.parent)
if _SRC not in sys.path:
    sys.path.insert(0, _SRC)
