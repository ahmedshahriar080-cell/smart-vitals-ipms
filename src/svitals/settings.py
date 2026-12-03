"""Settings from the project's .env file, so `python -m app.api` and the others work from the project folder with no
set-up. Real environment variables win over the file. Quotes around a value are removed (KEY="value" is the same as KEY=value)."""
import os
from pathlib import Path


def load_env_file(root):
    """Reads <root>/.env (if it exists) into os.environ, without replacing variables that are already set."""
    env = Path(root) / ".env"
    if not env.exists():
        return
    for line in env.read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))
