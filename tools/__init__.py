"""Evaluation tools for Smart Vitals: the model scorecard, the security door check and the carbon estimate.
Run them from the project folder, for example:  python -m tools.scorecard"""

# Make `python -m tools.<name>` work from the project folder with no set-up: find src/.
import sys as _sys
from pathlib import Path as _Path

_ROOT = _Path(__file__).resolve().parents[1]
for _p in (_ROOT / "src", _ROOT):
    if str(_p) not in _sys.path:
        _sys.path.insert(0, str(_p))
