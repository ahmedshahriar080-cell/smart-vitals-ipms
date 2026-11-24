"""Rebuilds data/sim_vitals.csv and data/sim_patients.csv. Run:  python -m simulator.build_dataset"""
from pathlib import Path

from simulator.generator import simulate_cohort, to_training_frame

COLUMNS = ["patient_id", "minute", "risk_level", "diabetic", "heart_rate", "spo2", "systolic_bp", "diastolic_bp", "temperature",
           "glucose", "hr_mean5", "spo2_min5", "sbp_mean5", "temp_mean5", "spo2_delta", "hr_delta", "usable", "status"]


def main(patients=150, minutes=600, seed=7, out="data"):
    cohort = simulate_cohort(patients, minutes, seed=seed)
    out = Path(out)
    out.mkdir(exist_ok=True)
    to_training_frame(cohort)[COLUMNS].round(3).to_csv(out / "sim_vitals.csv", index=False)
    cohort.attrs["patients"].to_csv(out / "sim_patients.csv", index=False)
    print("wrote", out / "sim_vitals.csv", "and", out / "sim_patients.csv")


if __name__ == "__main__":
    main()
