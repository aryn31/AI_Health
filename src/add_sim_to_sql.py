# Directly add data to the sql database

import random
import time
from datetime import datetime
import os
import numpy as np
from sqlalchemy import create_engine, text


INTERVAL_SECONDS = 2          # time between readings
DURATION_SECONDS = 120         # total run time
PATIENT_ID = 1                # patient already present in DB


DB_URI = os.getenv("DATABASE_URI", "mysql+pymysql://root:sql_my1country@localhost:3306/BTP")
engine = create_engine(DB_URI)

def clamp(x, lo, hi):
    return max(lo, min(hi, x))

def fetch_patient_baseline(engine, patient_id):
    """
    Fetch baseline patient info from existing Patients table.
    """
    query = text("""
        SELECT DOB, BMI
        FROM Patients
        WHERE PatientID = :pid
    """)
    with engine.connect() as conn:
        row = conn.execute(query, {"pid": patient_id}).fetchone()

    if row is None:
        raise ValueError(f"Patient {patient_id} not found in database.")

    return {
        "PatientID": patient_id,
        "DOB": row[0],
        "BMI": float(row[1]) if row[1] is not None else 25.0
    }

def insert_wearable_data(engine, record):
    """
    Insert one wearable/device reading into WearableData table.
    """
    query = text("""
        INSERT INTO WearableData (
            PatientID,
            Timestamp,
            HeartRate_bpm,
            SpO2,
            BP_Sys,
            BP_Dia,
            StressLevel
        )
        VALUES (
            :pid, :ts, :hr, :spo2, :sys, :dia, :stress
        )
    """)
    with engine.begin() as conn:
        conn.execute(query, {
            "pid": record["PatientID"],
            "ts": record["Timestamp"],
            "hr": record["HeartRate_bpm"],
            "spo2": record["SpO2"],
            "sys": record["BP_Sys"],
            "dia": record["BP_Dia"],
            "stress": record["StressLevel"]
        })

# =====================================================
# DEVICE SIMULATION → DATABASE
# =====================================================
def simulate_device_to_db(engine, patient_id, interval, duration):
    """
    Simulates a wearable device and inserts data into DB.
    """
    baseline = fetch_patient_baseline(engine, patient_id)

    # baseline vitals (fixed starting point)
    hr = int(np.random.normal(75, 8))
    spo2 = round(np.random.uniform(96, 99), 1)
    sys = int(np.random.normal(120, 10))
    dia = int(np.random.normal(80, 6))

    start_time = time.time()

    print(f"\n📡 Streaming live data for Patient {patient_id}")
    print(f"⏱ Duration: {duration} seconds\n")

    while time.time() - start_time < duration:
        record = {
            "PatientID": patient_id,
            "Timestamp": datetime.utcnow(),
            "HeartRate_bpm": clamp(hr + random.randint(-2, 2), 40, 180),
            "SpO2": round(clamp(spo2 + random.uniform(-0.3, 0.3), 85, 100), 1),
            "BP_Sys": clamp(sys + random.randint(-3, 3), 90, 220),
            "BP_Dia": clamp(dia + random.randint(-2, 2), 60, 140),
            "StressLevel": random.choice([1, 2, 3])
        }

        insert_wearable_data(engine, record)
        print("✔ Inserted:", record)

        time.sleep(interval)

    print("\n✅ Device simulation completed")



if __name__ == "__main__":
    simulate_device_to_db(
        engine=engine,
        patient_id=PATIENT_ID,
        interval=INTERVAL_SECONDS,
        duration=DURATION_SECONDS
    )
