# MediShield AI
**An Explainable Machine Learning Framework for Anomalous Healthcare Data Access and Privacy Risk Detection**

## Overview
MediShield AI monitors Electronic Health Record (EHR) access logs in real time and applies context-aware behavioral feature engineering with unsupervised machine learning to detect insider snooping, compromised credentials, and privacy policy violations—providing human-readable explanations (XAI) and dynamic 0–100 Privacy Risk Scores.

## Architecture & Modules
1. **User Authentication (RBAC):** Enforces role-level permissions across hospital staff (`Doctor`, `Nurse`, `Receptionist`, `Admin`).
2. **Healthcare Record Management:** Synthetic EHR portal with department and care-team assignments.
3. **Access Log Monitoring:** Real-time interception of patient-record queries with contextual metadata.
4. **AI Anomaly Detection:** Unsupervised outlier benchmarking using **Isolation Forest**, **Local Outlier Factor (LOF)**, and **One-Class SVM**.
5. **Privacy Risk Scoring & XAI:** Translates anomaly scores into 0–100 severity ratings (`Low`, `Medium`, `High`) with feature-level explanations.
6. **Security Dashboard:** Interactive React.js + Recharts portal displaying risk distributions, model metrics, and explainable alert logs.

## Technology Stack
- **Frontend:** React.js, Recharts
- **Backend:** Python, FastAPI
- **Database:** PostgreSQL / Relational Schema
- **Machine Learning & Data:** Scikit-learn, Pandas, NumPy

## Quick Start
1. **Activate Virtual Environment & Run ML Pipeline:**
   ```bash
   python -m venv venv
   .\venv\Scripts\activate
   pip install -r requirements.txt
   python ml_engine/generate_synthetic_logs.py
   python ml_engine/anomaly_detector.py