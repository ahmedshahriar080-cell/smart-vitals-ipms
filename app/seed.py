"""Creates the demo database: users, patients, assignments. Run: python -m app.seed
Passwords come from the environment (see .env.example); they are hashed before they are stored."""
import os
from pathlib import Path

import pandas as pd

from .db import init_db
from .security import hash_password

DEMO_USERS = [("admin", "admin", "Admin (MedLink)"), ("dr_khan", "clinician", "Dr Khan"), ("dr_obi", "clinician", "Dr Obi")]


def seed(db_path, patients_csv, password=None, n_patients=None):
    password = password or os.environ.get("DEMO_PASSWORD", "change-me-please")
    conn = init_db(db_path)
    ids = {}
    for username, role, name in DEMO_USERS:
        conn.execute("INSERT OR IGNORE INTO users(username, password_hash, role, display_name) VALUES (?,?,?,?)",
                     (username, hash_password(password), role, name))
        ids[username] = conn.execute("SELECT id FROM users WHERE username = ?", (username,)).fetchone()[0]
    patients = pd.read_csv(patients_csv).fillna({"conditions": ""})
    if n_patients:
        patients = patients.head(n_patients)
    for i, p in enumerate(patients.itertuples(index=False)):
        clinician = ids["dr_khan"] if i % 2 == 0 else ids["dr_obi"]          # two clinicians share the patients
        conn.execute("INSERT OR IGNORE INTO patients(id, risk_level, diabetic, conditions, age, clinician_id) VALUES (?,?,?,?,?,?)",
                     (p.patient_id, int(p.risk_level), int(p.diabetic), p.conditions or "", int(p.age), clinician))
        conn.execute("INSERT OR IGNORE INTO patient_state(patient_id) VALUES (?)", (p.patient_id,))
    first = patients.iloc[0]["patient_id"]
    conn.execute("INSERT OR IGNORE INTO users(username, password_hash, role, display_name, patient_id) VALUES (?,?,?,?,?)",
                 (f"patient_{first.lower()}", hash_password(password), "patient", f"Patient {first}", first))
    conn.commit()
    conn.close()
    return len(patients)


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    n = seed(os.environ.get("DATABASE_PATH", root / "data" / "smartvitals.db"), root / "data" / "sim_patients.csv", n_patients=15)
    print("Seeded", n, "patients")
