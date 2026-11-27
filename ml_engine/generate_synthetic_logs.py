import random
from datetime import datetime, timedelta
import pandas as pd
import numpy as np

# Set seed for reproducible research results
random.seed(42)
np.random.seed(42)

# 1. Define Hospital Staff (Synthetic Users)
STAFF = [
    {"user_id": "DOC_101", "role": "Doctor", "department": "Cardiology", "shift_start": 8, "shift_end": 18},
    {"user_id": "DOC_102", "role": "Doctor", "department": "Oncology", "shift_start": 9, "shift_end": 19},
    {"user_id": "DOC_103", "role": "Doctor", "department": "Neurology", "shift_start": 8, "shift_end": 17},
    {"user_id": "NUR_201", "role": "Nurse", "department": "Cardiology", "shift_start": 7, "shift_end": 19},
    {"user_id": "NUR_202", "role": "Nurse", "department": "Oncology", "shift_start": 19, "shift_end": 7},  # Night shift nurse
    {"user_id": "NUR_203", "role": "Nurse", "department": "Orthopedics", "shift_start": 8, "shift_end": 18},
    {"user_id": "REC_301", "role": "Receptionist", "department": "General", "shift_start": 8, "shift_end": 17},
    {"user_id": "ADM_401", "role": "Admin", "department": "Administration", "shift_start": 9, "shift_end": 18},
]

DEPARTMENTS = ["Cardiology", "Oncology", "Neurology", "Orthopedics", "General"]

# 2. Generate 200 Synthetic Patients assigned to departments and primary care teams
PATIENTS = []
for i in range(1, 201):
    dept = random.choice(DEPARTMENTS)
    dept_staff = [s["user_id"] for s in STAFF if s["department"] == dept]
    PATIENTS.append({
        "patient_id": f"PAT_{1000 + i}",
        "department": dept,
        "assigned_staff": dept_staff,
        "is_restricted": random.random() < 0.12  # 12% sensitive/VIP records
    })

def is_within_shift(hour, start, end):
    if start < end:
        return start <= hour < end
    return hour >= start or hour < end

def generate_dataset(num_normal=1800, num_anomalies=200):
    logs = []
    base_date = datetime(2026, 11, 1, 0, 0, 0)

    # --- A. Generate Normal Clinical Access Logs ---
    for _ in range(num_normal):
        staff = random.choice(STAFF)
        # Pick a patient usually from the same department
        same_dept_patients = [p for p in PATIENTS if p["department"] == staff["department"]]
        patient = random.choice(same_dept_patients if same_dept_patients else PATIENTS)

        day_offset = random.randint(0, 25)
        # Pick hour within staff shift
        if staff["shift_start"] < staff["shift_end"]:
            hour = random.randint(staff["shift_start"], staff["shift_end"] - 1)
        else:
            hour = random.choice(list(range(staff["shift_start"], 24)) + list(range(0, staff["shift_end"])))

        timestamp = base_date + timedelta(days=day_offset, hours=hour, minutes=random.randint(0, 59))
        action = "VIEW_DEMOGRAPHICS" if staff["role"] == "Receptionist" else random.choice(["VIEW_EHR", "UPDATE_PRESCRIPTION", "VIEW_LABS"])

        logs.append({
            "timestamp": timestamp.strftime("%Y-%m-%d %H:%M:%S"),
            "user_id": staff["user_id"],
            "role": staff["role"],
            "user_department": staff["department"],
            "patient_id": patient["patient_id"],
            "patient_department": patient["department"],
            "action": action,
            "access_granted": 1,
            "is_assigned_care_team": 1 if staff["user_id"] in patient["assigned_staff"] else 0,
            "records_accessed_last_1hr": random.randint(1, 6),
            "failed_attempts_last_1hr": 0,
            "is_off_hour": 0,
            "label": 0,  # 0 = Normal
            "anomaly_type": "Normal"
        })

    # --- B. Generate 4 Types of Insider Anomalies ---
    anomaly_types = ["Bulk_Snooping", "Off_Hour_Access", "Cross_Department_Snooping", "Restricted_Probing"]

    for _ in range(num_anomalies):
        atype = random.choice(anomaly_types)
        staff = random.choice(STAFF)
        day_offset = random.randint(0, 25)

        if atype == "Bulk_Snooping":
            # Abnormally high volume of patient records accessed in 1 hour
            patient = random.choice(PATIENTS)
            hour = random.randint(10, 16)
            records_1hr = random.randint(25, 65)
            failed_1hr = random.randint(0, 1)
            off_hour = 0
            granted = 1
            action = "VIEW_EHR"

        elif atype == "Off_Hour_Access":
            # Accessing records outside assigned shift (e.g., 2:00 AM)
            patient = random.choice(PATIENTS)
            hour = 2 if staff["shift_start"] < staff["shift_end"] else 13
            records_1hr = random.randint(5, 15)
            failed_1hr = 0
            off_hour = 1
            granted = 1
            action = "VIEW_EHR"

        elif atype == "Cross_Department_Snooping":
            # Accessing sensitive patients in completely unrelated departments
            other_patients = [p for p in PATIENTS if p["department"] != staff["department"]]
            patient = random.choice(other_patients)
            hour = random.randint(11, 16)
            records_1hr = random.randint(8, 20)
            failed_1hr = random.randint(0, 1)
            off_hour = 0
            granted = 1
            action = "VIEW_EHR"

        else:  # Restricted_Probing
            # Repeated unauthorized attempts on restricted records
            restricted_patients = [p for p in PATIENTS if p["is_restricted"]]
            patient = random.choice(restricted_patients)
            hour = random.randint(9, 17)
            records_1hr = random.randint(4, 12)
            failed_1hr = random.randint(4, 10)
            off_hour = 0
            granted = 0
            action = "VIEW_RESTRICTED_DIAGNOSIS"

        timestamp = base_date + timedelta(days=day_offset, hours=hour, minutes=random.randint(0, 59))

        logs.append({
            "timestamp": timestamp.strftime("%Y-%m-%d %H:%M:%S"),
            "user_id": staff["user_id"],
            "role": staff["role"],
            "user_department": staff["department"],
            "patient_id": patient["patient_id"],
            "patient_department": patient["department"],
            "action": action,
            "access_granted": granted,
            "is_assigned_care_team": 1 if staff["user_id"] in patient["assigned_staff"] else 0,
            "records_accessed_last_1hr": records_1hr,
            "failed_attempts_last_1hr": failed_1hr,
            "is_off_hour": off_hour,
            "label": 1,  # 1 = Anomaly
            "anomaly_type": atype
        })

    df = pd.DataFrame(logs).sample(frac=1, random_state=42).reset_index(drop=True)
    df.insert(0, "log_id", [f"LOG_{10000 + i}" for i in range(len(df))])
    df.to_csv("data/synthetic_ehr_access_logs.csv", index=False)
    print(f"Generated {len(df)} total access logs -> saved to data/synthetic_ehr_access_logs.csv")
    print("\nBreakdown by Anomaly Type:")
    print(df["anomaly_type"].value_counts())

if __name__ == "__main__":
    generate_dataset()