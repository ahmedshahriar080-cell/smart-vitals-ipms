"""IoT-style sensor feed for Smart Vitals (R2): simulated patients, simulated problems (R9), and an edge device
that keeps messages while the network is down."""

# Make `python -m ...` work from the project folder with no set-up: find src/, and read settings from .env if it exists.
import sys as _sys
from pathlib import Path as _Path

_ROOT = _Path(__file__).resolve().parents[1]
for _p in (_ROOT / "src", _ROOT):
    if str(_p) not in _sys.path:
        _sys.path.insert(0, str(_p))
from svitals.settings import load_env_file as _load_env_file  # noqa: E402  (src/ must be on the path first)

_load_env_file(_ROOT)
