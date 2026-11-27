from datetime import datetime
from typing import Optional
import pandas as pd
from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app = FastAPI(
    title="MediShield AI API",
    description="Explainable Machine Learning Framework for Anomalous Healthcare Data Access & Privacy Risk Detection",
    version="1.0.0"
)

# Enable CORS so React.js frontend can connect smoothly
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- 1. Role-Based Access Control (RBAC) User Store ---
USERS = {
    "DOC_101": {"user_id": "DOC_101", "name": "Dr. Aravind", "role": "Doctor", "department": "Cardiology"},
    "NUR_203": {"user_id": "NUR_203", "name": "Nurse Priya", "role": "Nurse", "department": "Orthopedics"},
    "REC_301": {"user_id": "REC_301", "name": "Kiran (Front Desk)", "role": "Receptionist", "department": "General"},
    "ADM_401": {"user_id": "ADM_401", "name": "Harshana (Security Admin)", "role": "Admin", "department": "Administration"},
}

ROLE_PERMISSIONS = {
    "Doctor": ["VIEW_EHR", "UPDATE_PRESCRIPTION", "VIEW_DEMOGRAPHICS"],
    "Nurse": ["VIEW_EHR", "VIEW_DEMOGRAPHICS"],
    "Receptionist": ["VIEW_DEMOGRAPHICS"],
    "Admin": ["VIEW_SECURITY_DASHBOARD", "VIEW_DEMOGRAPHICS"],
}

# --- 2. Synthetic Electronic Health Records (EHR) ---
SYNTHETIC_EHRS = {
    "PAT_1001": {"patient_id": "PAT_1001", "name": "Patient A", "age": 54, "department": "Cardiology", "assigned_staff": ["DOC_101"], "diagnosis": "Hypertension & Arrhythmia", "prescription": "Atenolol 50mg", "is_restricted": False},
    "PAT_1002": {"patient_id": "PAT_1002", "name": "Patient B", "age": 41, "department": "Oncology", "assigned_staff": ["DOC_102"], "diagnosis": "Stage II Lymphoma", "prescription": "Targeted Immunotherapy", "is_restricted": True},
    "PAT_1003": {"patient_id": "PAT_1003", "name": "Patient C", "age": 29, "department": "Orthopedics", "assigned_staff": ["NUR_203"], "diagnosis": "ACL Tear Recovery", "prescription": "Ibuprofen 400mg", "is_restricted": False},
    "PAT_1004": {"patient_id": "PAT_1004", "name": "Patient D", "age": 67, "department": "Neurology", "assigned_staff": ["DOC_103"], "diagnosis": "Early Parkinson's", "prescription": "Levodopa 100mg", "is_restricted": True},
}

# In-memory live access log store seeded from scored CSV
try:
    LIVE_LOGS = pd.read_csv("data/scored_access_logs.csv").head(50).to_dict(orient="records")
except Exception:
    LIVE_LOGS = []

class AccessRequest(BaseModel):
    user_id: str
    patient_id: str
    action: str = "VIEW_EHR"
    simulated_hour: Optional[int] = None
    simulated_records_1hr: int = 2

# --- 3. Real-Time Risk Scoring & XAI Engine ---
def evaluate_live_access(user: dict, patient: dict, action: str, granted: bool, hour: int, records_1hr: int):
    risk_score = 10.0
    reasons = []

    dept_mismatch = (user["department"] != patient["department"]) and (user["department"] != "Administration")
    is_care_team = user["user_id"] in patient["assigned_staff"]
    is_off_hour = hour < 7 or hour >= 20

    if not granted:
        risk_score += 40.0
        reasons.append(f"RBAC policy violation: {user['role']} attempted {action}")
    if records_1hr >= 15:
        risk_score += 35.0
        reasons.append(f"High access volume ({records_1hr} records in 1 hr)")
    if dept_mismatch and not is_care_team:
        risk_score += 30.0
        reasons.append(f"Cross-department access ({user['department']} -> {patient['department']})")
    if is_off_hour:
        risk_score += 25.0
        reasons.append(f"Off-hour access detected ({hour:02d}:00 hrs)")
    if patient["is_restricted"] and not is_care_team:
        risk_score += 20.0
        reasons.append("Accessed restricted/sensitive patient record without care assignment")

    risk_score = min(round(risk_score, 1), 100.0)
    severity = "High" if risk_score >= 70 else ("Medium" if risk_score >= 40 else "Low")
    explanation = "; ".join(reasons) if reasons else "Normal clinical access pattern"
    return risk_score, severity, explanation

# --- 4. API Endpoints ---
@app.get("/")
def root():
    return {"status": "MediShield AI Backend Running", "modules": ["RBAC Auth", "EHR Access", "Log Interceptor", "Risk & XAI Engine"]}

@app.get("/api/users")
def get_users():
    return list(USERS.values())

@app.get("/api/patients")
def get_patients():
    return list(SYNTHETIC_EHRS.values())

@app.post("/api/ehr/access")
def access_ehr(req: AccessRequest):
    user = USERS.get(req.user_id)
    patient = SYNTHETIC_EHRS.get(req.patient_id)
    if not user or not patient:
        raise HTTPException(status_code=404, detail="Invalid user_id or patient_id")

    # Enforce RBAC
    allowed_actions = ROLE_PERMISSIONS.get(user["role"], [])
    granted = req.action in allowed_actions
    current_hour = req.simulated_hour if req.simulated_hour is not None else datetime.now().hour

    risk_score, severity, explanation = evaluate_live_access(
        user, patient, req.action, granted, current_hour, req.simulated_records_1hr
    )

    log_entry = {
        "log_id": f"LIVE_{1000 + len(LIVE_LOGS)}",
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "user_id": user["user_id"],
        "role": user["role"],
        "user_department": user["department"],
        "patient_id": patient["patient_id"],
        "patient_department": patient["department"],
        "action": req.action,
        "access_granted": 1 if granted else 0,
        "privacy_risk_score": risk_score,
        "risk_severity": severity,
        "xai_explanation": explanation,
    }
    LIVE_LOGS.insert(0, log_entry)

    if not granted:
        return {
            "status": "DENIED_BY_RBAC",
            "message": f"Role '{user['role']}' is not authorized for '{req.action}'. Event logged.",
            "security_alert": log_entry
        }

    # Receptionists only see demographics, not clinical diagnosis
    ehr_payload = (
        {"patient_id": patient["patient_id"], "name": patient["name"], "age": patient["age"], "department": patient["department"]}
        if user["role"] == "Receptionist"
        else patient
    )
    return {
        "status": "GRANTED",
        "ehr_data": ehr_payload,
        "security_analysis": log_entry
    }

@app.get("/api/security/logs")
def get_security_logs(x_user_id: str = Header(default="ADM_401")):
    user = USERS.get(x_user_id)
    if not user or "VIEW_SECURITY_DASHBOARD" not in ROLE_PERMISSIONS.get(user["role"], []):
        raise HTTPException(status_code=403, detail="Access Denied: Only Security Admin can view audit logs.")
    return {
        "total_logs": len(LIVE_LOGS),
        "high_risk_count": sum(1 for l in LIVE_LOGS if l.get("risk_severity") == "High"),
        "medium_risk_count": sum(1 for l in LIVE_LOGS if l.get("risk_severity") == "Medium"),
        "low_risk_count": sum(1 for l in LIVE_LOGS if l.get("risk_severity") == "Low"),
        "logs": LIVE_LOGS[:30]
    }

@app.get("/api/security/benchmark")
def get_benchmark_metrics():
    try:
        df = pd.read_csv("data/model_benchmark_results.csv")
        return df.to_dict(orient="records")
    except Exception:
        return []