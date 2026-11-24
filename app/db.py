"""SQLite storage (R5, R6). Parameterised queries only: no SQL is ever built from user input."""
import sqlite3
from pathlib import Path

SCHEMA = """
PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY, username TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('clinician','admin','patient')), display_name TEXT NOT NULL,
    patient_id TEXT REFERENCES patients(id));
CREATE TABLE IF NOT EXISTS patients (
    id TEXT PRIMARY KEY, risk_level INTEGER NOT NULL, diabetic INTEGER NOT NULL, conditions TEXT NOT NULL DEFAULT '',
    age INTEGER, clinician_id INTEGER REFERENCES users(id));
CREATE TABLE IF NOT EXISTS readings (
    id INTEGER PRIMARY KEY, msg_id TEXT UNIQUE NOT NULL, patient_id TEXT NOT NULL REFERENCES patients(id),
    measured_at TEXT NOT NULL, received_at TEXT NOT NULL,
    heart_rate REAL, spo2 REAL, systolic_bp REAL, diastolic_bp REAL, temperature REAL, glucose REAL,
    status TEXT NOT NULL, source TEXT NOT NULL, p_critical REAL, flags TEXT NOT NULL DEFAULT '');
CREATE INDEX IF NOT EXISTS idx_readings_patient_time ON readings(patient_id, measured_at);
CREATE TABLE IF NOT EXISTS alerts (
    id INTEGER PRIMARY KEY, patient_id TEXT NOT NULL REFERENCES patients(id), clinician_id INTEGER REFERENCES users(id),
    reading_id INTEGER NOT NULL REFERENCES readings(id), created_at TEXT NOT NULL, measured_at TEXT NOT NULL,
    vitals TEXT NOT NULL, reasons TEXT NOT NULL, p_critical REAL, source TEXT NOT NULL, flags TEXT NOT NULL DEFAULT '',
    acknowledged_by INTEGER REFERENCES users(id), acknowledged_at TEXT, escalated_at TEXT);
CREATE INDEX IF NOT EXISTS idx_alerts_patient ON alerts(patient_id, created_at);
CREATE TABLE IF NOT EXISTS patient_state (
    patient_id TEXT PRIMARY KEY REFERENCES patients(id), consec_critical INTEGER NOT NULL DEFAULT 0,
    episode_open INTEGER NOT NULL DEFAULT 0, noncritical_streak INTEGER NOT NULL DEFAULT 0,
    last_measured_at TEXT, last_seen_at TEXT);
CREATE TABLE IF NOT EXISTS thresholds (
    patient_id TEXT NOT NULL REFERENCES patients(id), vital TEXT NOT NULL,
    warn_low REAL, warn_high REAL, crit_low REAL, crit_high REAL, set_by INTEGER REFERENCES users(id), set_at TEXT NOT NULL,
    PRIMARY KEY (patient_id, vital));
CREATE TABLE IF NOT EXISTS notifications (
    id INTEGER PRIMARY KEY, created_at TEXT NOT NULL, recipient_id INTEGER REFERENCES users(id), subject TEXT NOT NULL,
    body TEXT NOT NULL, alert_id INTEGER REFERENCES alerts(id));
CREATE TABLE IF NOT EXISTS audit_log (
    id INTEGER PRIMARY KEY, at TEXT NOT NULL, user_id INTEGER, username TEXT, action TEXT NOT NULL, patient_id TEXT, detail TEXT);
CREATE TABLE IF NOT EXISTS login_attempts (username TEXT NOT NULL, at TEXT NOT NULL);
"""


def connect(path):
    if str(path) != ":memory:":
        Path(path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(path):
    conn = connect(path)
    conn.executescript(SCHEMA)
    conn.commit()
    return conn
