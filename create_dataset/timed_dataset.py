import random
import time
import os
from datetime import datetime
from typing import Dict

import numpy as np
import pandas as pd
from faker import Faker

# ----------------------------
# CONFIG
# ----------------------------
SEED = 42
random.seed(SEED)
np.random.seed(SEED)
fake = Faker()
Faker.seed(SEED)

INTERVAL_SECONDS = 2      # time between readings
DURATION_SECONDS = 60     # TOTAL RUN TIME (e.g. 60 seconds)
OUTPUT_CSV = "create_dataset/live_device_data.csv"

# ----------------------------
# HELPERS
# ----------------------------
def clamp(x, lo, hi):
    return max(lo, min(hi, x))

def get_age_range(profile):
    if profile == "Elderly": return (65, 95)
    if profile == "Athlete": return (18, 40)
    return (18, 80)

def get_bmi_range(profile):
    if profile == "Obese": return (30.0, 45.0)
    if profile == "Athlete": return (19.0, 24.5)
    return (18.5, 29.9)

def calculate_bp(age, profile, bmi):
    sys = 110 + (age - 20) * 0.5
    dia = 70 + (age - 20) * 0.2

    if bmi > 25:
        sys += (bmi - 25) * 1.5
        dia += (bmi - 25) * 0.9

    if profile in ["Hypertensive", "Cardiac", "Diabetic"]:
        sys += 15
        dia += 10

    return (
        clamp(int(sys + np.random.normal(0, 5)), 90, 220),
        clamp(int(dia + np.random.normal(0, 3)), 60, 140)
    )

# ----------------------------
# PATIENT GENERATOR
# ----------------------------
PROFILE_TYPES = [
    "Healthy", "Athlete", "Sedentary",
    "Obese", "Diabetic", "Hypertensive", "Cardiac", "Elderly"
]

def generate_patient(pid: int) -> Dict:
    profile = random.choice(PROFILE_TYPES)
    gender = random.choice(["Male", "Female"])

    age_min, age_max = get_age_range(profile)
    dob = fake.date_of_birth(minimum_age=age_min, maximum_age=age_max)
    age = int((datetime.now().date() - dob).days / 365.25)

    height = int(np.random.normal(175 if gender == "Male" else 162, 7))
    bmi = round(np.random.uniform(*get_bmi_range(profile)), 1)

    if profile == "Athlete":
        hr = int(np.random.normal(55, 5))
    elif profile in ["Cardiac", "Obese", "Sedentary"]:
        hr = int(np.random.normal(85, 10))
    else:
        hr = int(np.random.normal(72, 8))

    spo2 = round(np.random.uniform(96, 100), 1)
    sys, dia = calculate_bp(age, profile, bmi)

    return {
        "PatientID": pid,
        "HeartRate_bpm": hr,
        "SpO2": spo2,
        "BP_Sys": sys,
        "BP_Dia": dia
    }

# ----------------------------
# LIVE DEVICE SIMULATION (AUTO STOP)
# ----------------------------
def simulate_device_live(patient, interval, duration, out_file):
    print(f"\n📡 Live device started for {duration} seconds")
    print(f"📁 Writing to: {out_file}\n")

    start_time = time.time()
    file_exists = os.path.exists(out_file)

    hr = patient["HeartRate_bpm"]
    spo2 = patient["SpO2"]
    sys = patient["BP_Sys"]
    dia = patient["BP_Dia"]

    while time.time() - start_time < duration:
        record = {
            "PatientID": patient["PatientID"],
            "Timestamp": datetime.utcnow().isoformat(),
            "HeartRate_bpm": clamp(hr + random.randint(-2, 2), 40, 180),
            "SpO2": round(clamp(spo2 + random.uniform(-0.3, 0.3), 85, 100), 1),
            "BP_Sys": clamp(sys + random.randint(-3, 3), 90, 220),
            "BP_Dia": clamp(dia + random.randint(-2, 2), 60, 140),
        }

        # Print live
        print(record)

        # Append to CSV
        df = pd.DataFrame([record])
        df.to_csv(out_file, mode="a", header=not file_exists, index=False)
        file_exists = True

        time.sleep(interval)

    print("\n✅ Simulation completed automatically")

# ----------------------------
# MAIN
# ----------------------------
if __name__ == "__main__":
    patient = generate_patient(1)

    simulate_device_live(
        patient=patient,
        interval=INTERVAL_SECONDS,
        duration=DURATION_SECONDS,
        out_file=OUTPUT_CSV
    )
