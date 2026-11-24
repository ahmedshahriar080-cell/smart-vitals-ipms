"""Clinician dashboard: a thin web front end. It holds no patient data of its own: every page asks the API, with the
clinician's token, so the API's access control (R5) applies to everything the dashboard shows."""

# Make `python -m ...` work from the project folder with no set-up: find src/, and read settings from .env if it exists.
import os as _os
import sys as _sys
from pathlib import Path as _Path

_ROOT = _Path(__file__).resolve().parents[1]
for _p in (_ROOT / "src", _ROOT):
    if str(_p) not in _sys.path:
        _sys.path.insert(0, str(_p))
if (_ROOT / ".env").exists():
    for _line in (_ROOT / ".env").read_text().splitlines():
        if "=" in _line and not _line.lstrip().startswith("#"):
            _k, _v = _line.split("=", 1)
            _os.environ.setdefault(_k.strip(), _v.strip())      # real environment variables win over the file
