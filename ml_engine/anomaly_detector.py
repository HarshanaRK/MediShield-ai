import time
import pandas as pd
import numpy as np
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import IsolationForest
from sklearn.neighbors import LocalOutlierFactor
from sklearn.svm import OneClassSVM
from sklearn.metrics import precision_score, recall_score, f1_score, roc_auc_score, confusion_matrix

# 1. Context-Aware Feature Engineering
def engineer_features(df: pd.DataFrame):
    data = df.copy()
    data["timestamp"] = pd.to_datetime(data["timestamp"])
    data["hour"] = data["timestamp"].dt.hour
    data["is_weekend"] = (data["timestamp"].dt.dayofweek >= 5).astype(int)

    # Context feature: Does user's department match the patient's department?
    data["department_mismatch"] = (
        (data["user_department"] != data["patient_department"]) &
        (data["user_department"] != "Administration")
    ).astype(int)

    # Encode role and action numerically
    role_map = {"Doctor": 1, "Nurse": 2, "Receptionist": 3, "Admin": 4}
    action_map = {"VIEW_DEMOGRAPHICS": 1, "VIEW_EHR": 2, "VIEW_LABS": 3, "UPDATE_PRESCRIPTION": 4, "VIEW_RESTRICTED_DIAGNOSIS": 5}
    data["role_code"] = data["role"].map(role_map).fillna(0)
    data["action_code"] = data["action"].map(action_map).fillna(0)

    feature_cols = [
        "role_code",
        "action_code",
        "department_mismatch",
        "is_assigned_care_team",
        "records_accessed_last_1hr",
        "failed_attempts_last_1hr",
        "is_off_hour",
        "is_weekend",
        "access_granted"
    ]
    return data, feature_cols

# 2. Explainable AI (XAI) & Privacy Risk Score Generator
def generate_risk_and_explanation(row, raw_anomaly_score, min_score, max_score):
    # Normalize anomaly score to 0 - 100 scale (higher = riskier)
    if max_score == min_score:
        norm_score = 50.0
    else:
        norm_score = ((max_score - raw_anomaly_score) / (max_score - min_score)) * 100.0
    risk_score = round(float(np.clip(norm_score, 0, 100)), 1)

    if risk_score >= 70:
        severity = "High"
    elif risk_score >= 40:
        severity = "Medium"
    else:
        severity = "Low"

    # Identify human-readable contributing reasons
    reasons = []
    if row["records_accessed_last_1hr"] >= 15:
        reasons.append(f"High access volume ({row['records_accessed_last_1hr']} records in 1 hr)")
    if row["department_mismatch"] == 1 and row["is_assigned_care_team"] == 0:
        reasons.append(f"Cross-department access ({row['user_department']} -> {row['patient_department']})")
    if row["is_off_hour"] == 1:
        reasons.append("Access outside assigned shift hours")
    if row["failed_attempts_last_1hr"] >= 3:
        reasons.append(f"Repeated restricted access failures ({row['failed_attempts_last_1hr']} attempts)")
    if row["is_assigned_care_team"] == 0 and not reasons:
        reasons.append("User not part of patient's assigned care team")

    explanation = "; ".join(reasons) if reasons else "Normal clinical access pattern"
    return risk_score, severity, explanation

# 3. Train, Benchmark & Save Scored Results
def run_benchmark():
    df = pd.read_csv("data/synthetic_ehr_access_logs.csv")
    data, feature_cols = engineer_features(df)

    # Split: Train unsupervised models on 70% of NORMAL logs only
    normal_df = data[data["label"] == 0]
    train_normal = normal_df.sample(frac=0.7, random_state=42)
    test_df = data.drop(train_normal.index).reset_index(drop=True)

    scaler = StandardScaler()
    X_train = scaler.fit_transform(train_normal[feature_cols])
    X_test = scaler.transform(test_df[feature_cols])
    y_test = test_df["label"].values

    models = {
        "Isolation Forest": IsolationForest(n_estimators=150, contamination=0.08, random_state=42),
        "Local Outlier Factor (LOF)": LocalOutlierFactor(n_neighbors=20, novelty=True, contamination=0.08),
        "One-Class SVM": OneClassSVM(kernel="rbf", gamma="scale", nu=0.08)
    }

    results = []
    best_scores = None

    print("=== MediShield AI: Unsupervised Model Benchmark (Test Set) ===\n")
    for name, model in models.items():
        model.fit(X_train)

        t0 = time.perf_counter()
        raw_preds = model.predict(X_test)  # -1 = anomaly, 1 = normal
        decision_scores = model.decision_function(X_test)  # lower = more anomalous
        elapsed_ms = ((time.perf_counter() - t0) / len(X_test)) * 1000

        y_pred = np.where(raw_preds == -1, 1, 0)
        tn, fp, fn, tp = confusion_matrix(y_test, y_pred).ravel()
        fpr = fp / (fp + tn)

        prec = precision_score(y_test, y_pred, zero_division=0)
        rec = recall_score(y_test, y_pred, zero_division=0)
        f1 = f1_score(y_test, y_pred, zero_division=0)
        auc = roc_auc_score(y_test, -decision_scores)

        results.append({
            "Model": name,
            "Precision": round(prec, 4),
            "Recall": round(rec, 4),
            "F1-Score": round(f1, 4),
            "FPR": round(fpr, 4),
            "ROC-AUC": round(auc, 4),
            "Latency (ms/log)": round(elapsed_ms, 4)
        })

        if name == "Isolation Forest":
            best_scores = decision_scores

    results_df = pd.DataFrame(results)
    print(results_df.to_string(index=False))
    results_df.to_csv("data/model_benchmark_results.csv", index=False)

    # Generate Risk Scores & XAI Explanations using Isolation Forest scores
    min_s, max_s = best_scores.min(), best_scores.max()
    risk_scores, severities, explanations = [], [], []
    for idx, row in test_df.iterrows():
        r_score, sev, exp = generate_risk_and_explanation(row, best_scores[idx], min_s, max_s)
        risk_scores.append(r_score)
        severities.append(sev)
        explanations.append(exp)

    test_df["privacy_risk_score"] = risk_scores
    test_df["risk_severity"] = severities
    test_df["xai_explanation"] = explanations
    test_df.to_csv("data/scored_access_logs.csv", index=False)
    print("\nSaved benchmark metrics -> data/model_benchmark_results.csv")
    print("Saved scored & explained logs -> data/scored_access_logs.csv")

if __name__ == "__main__":
    run_benchmark()