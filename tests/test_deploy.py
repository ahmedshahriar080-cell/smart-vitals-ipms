"""R7, R11 and T12 (the parts that can be checked without Docker): the container files exist, secrets are not in the repository."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_t12_compose_defines_the_three_services_and_a_health_check():              # R11 (run `docker compose up` for the full test)
    compose = (ROOT / "docker-compose.yml").read_text()
    for service in ("api:", "dashboard:", "simulator:"):
        assert re.search(rf"^  {service}", compose, re.M), service
    assert "healthcheck:" in compose and "/health" in compose
    assert (ROOT / "Dockerfile").exists() and (ROOT / "requirements-app.txt").exists()


def test_secrets_are_kept_out_of_the_repository():                                 # R7
    assert ".env" in (ROOT / ".gitignore").read_text().split()
    example = (ROOT / ".env.example").read_text()
    assert "SECRET_KEY=" in example and "DEVICE_KEY=" in example
    assert "change-me" in example                                                    # placeholders only
    code = "".join(p.read_text() for p in list((ROOT / "app").glob("*.py")) + list((ROOT / "dashboard").glob("*.py")))
    assert not re.search(r"(SECRET_KEY|DEVICE_KEY|password)\s*=\s*['\"][A-Za-z0-9]{12,}['\"]", code)


def test_no_real_patient_data_is_declared_or_included():                           # R7
    card = (ROOT / "data" / "DATA_CARD.md").read_text().lower()
    assert "no real patient data" in card and "simulated" in card
