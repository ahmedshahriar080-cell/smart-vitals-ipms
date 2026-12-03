"""Passwords, tokens and who may see which patient (R5)."""
import hmac
from datetime import datetime, timedelta, timezone

import jwt
from werkzeug.security import check_password_hash, generate_password_hash

MAX_FAILED_LOGINS = 5
LOCKOUT_MINUTES = 5
MAKE_KEY = 'python -c "import secrets; print(secrets.token_hex(32))"'


def is_placeholder(value):
    """True for a missing value or one still copied from .env.example ("change-me..."): those are public, so not secret."""
    return not value or "change-me" in str(value).lower()


def hash_password(password):
    return generate_password_hash(password)          # salted hash: the password itself is never stored


def verify_password(password, password_hash):
    return check_password_hash(password_hash, password)


# Checked against when the username does not exist, so a wrong username takes as long as a wrong password
# and the answer's timing cannot reveal which usernames exist.
DUMMY_HASH = hash_password("no-such-user")


def make_token(user, secret, minutes=60):
    now = datetime.now(timezone.utc)
    payload = {"sub": str(user["id"]), "role": user["role"], "name": user["display_name"],
               "iat": now, "exp": now + timedelta(minutes=minutes)}
    return jwt.encode(payload, secret, algorithm="HS256")


def read_token(token, secret):
    """Returns the payload, or None if the token is missing, forged or out of date."""
    try:
        return jwt.decode(token, secret, algorithms=["HS256"])
    except jwt.PyJWTError:
        return None


def same_secret(a, b):
    """Constant-time comparison, so the device key cannot be guessed by timing."""
    return bool(a) and bool(b) and hmac.compare_digest(str(a), str(b))


def can_view(conn, user, patient_id):
    """admin: every patient. clinician: only assigned patients. patient: only themselves."""
    if user["role"] == "admin":
        return conn.execute("SELECT 1 FROM patients WHERE id = ?", (patient_id,)).fetchone() is not None
    if user["role"] == "clinician":
        return conn.execute("SELECT 1 FROM patients WHERE id = ? AND clinician_id = ?", (patient_id, user["id"])).fetchone() is not None
    return user["role"] == "patient" and user.get("patient_id") == patient_id


def too_many_failed_logins(conn, username, now):
    since = (now - timedelta(minutes=LOCKOUT_MINUTES)).isoformat()
    n = conn.execute("SELECT COUNT(*) FROM login_attempts WHERE username = ? AND at >= ?", (username, since)).fetchone()[0]
    return n >= MAX_FAILED_LOGINS
