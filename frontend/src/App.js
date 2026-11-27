import React, { useState, useEffect } from "react";
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell, CartesianGrid
} from "recharts";

const API_BASE = "http://127.0.0.1:8000";

export default function App() {
  const [users, setUsers] = useState([]);
  const [patients, setPatients] = useState([]);
  const [selectedUser, setSelectedUser] = useState("DOC_101");
  const [selectedPatient, setSelectedPatient] = useState("PAT_1001");
  const [action, setAction] = useState("VIEW_EHR");
  const [simHour, setSimHour] = useState(11);
  const [simVolume, setSimVolume] = useState(2);

  const [accessResponse, setAccessResponse] = useState(null);
  const [securityData, setSecurityData] = useState({ total_logs: 0, high_risk_count: 0, medium_risk_count: 0, low_risk_count: 0, logs: [] });
  const [benchmarks, setBenchmarks] = useState([]);

  const fetchAll = async () => {
    try {
      const [uRes, pRes, sRes, bRes] = await Promise.all([
        fetch(`${API_BASE}/api/users`).then(r => r.json()),
        fetch(`${API_BASE}/api/patients`).then(r => r.json()),
        fetch(`${API_BASE}/api/security/logs`, { headers: { "x-user-id": "ADM_401" } }).then(r => r.json()),
        fetch(`${API_BASE}/api/security/benchmark`).then(r => r.json())
      ]);
      setUsers(uRes);
      setPatients(pRes);
      setSecurityData(sRes);
      setBenchmarks(bRes);
    } catch (err) {
      console.error("Backend not reachable:", err);
    }
  };

  useEffect(() => {
    fetchAll();
  }, []);

  const handleSimulateAccess = async (e) => {
    e.preventDefault();
    const res = await fetch(`${API_BASE}/api/ehr/access`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        user_id: selectedUser,
        patient_id: selectedPatient,
        action: action,
        simulated_hour: Number(simHour),
        simulated_records_1hr: Number(simVolume)
      })
    });
    const data = await res.json();
    setAccessResponse(data);
    fetchAll();
  };

  const chartData = [
    { name: "Low Risk", count: securityData.low_risk_count, color: "#16a34a" },
    { name: "Medium Risk", count: securityData.medium_risk_count, color: "#d97706" },
    { name: "High Risk", count: securityData.high_risk_count, color: "#dc2626" }
  ];

  const badgeStyle = (sev) => ({
    padding: "3px 10px",
    borderRadius: "12px",
    fontSize: "12px",
    fontWeight: "bold",
    color: "#fff",
    backgroundColor: sev === "High" ? "#dc2626" : sev === "Medium" ? "#d97706" : "#16a34a"
  });

  return (
    <div style={{ fontFamily: "Segoe UI, sans-serif", backgroundColor: "#f1f5f9", minHeight: "100vh", padding: "20px" }}>
      {/* Header */}
      <div style={{ backgroundColor: "#0b1d3a", color: "#fff", padding: "18px 24px", borderRadius: "10px", marginBottom: "20px", display: "flex", justifyContent: "space-between", alignItems: "center" }}>
        <div>
          <h1 style={{ margin: 0, fontSize: "22px", color: "#facc15" }}>MediShield AI</h1>
          <p style={{ margin: "4px 0 0", fontSize: "13px", color: "#cbd5e1" }}>
            Explainable Machine Learning Framework for Anomalous Healthcare Data Access & Privacy Risk Detection
          </p>
        </div>
        <span style={{ backgroundColor: "#1e3a8a", padding: "6px 12px", borderRadius: "6px", fontSize: "12px" }}>
          RBAC + XAI Monitor Active
        </span>
      </div>

      {/* Top Grid: EHR Access Simulator + Risk Distribution Chart */}
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "20px", marginBottom: "20px" }}>
        {/* Left: Clinical EHR Access Simulator */}
        <div style={{ backgroundColor: "#fff", padding: "20px", borderRadius: "10px", boxShadow: "0 1px 3px rgba(0,0,0,0.1)" }}>
          <h2 style={{ marginTop: 0, fontSize: "17px", color: "#0b1d3a" }}>1. Clinical EHR Access Simulator (RBAC Test)</h2>
          <form onSubmit={handleSimulateAccess} style={{ display: "grid", gap: "12px" }}>
            <div>
              <label style={{ fontSize: "13px", fontWeight: "600" }}>Hospital Staff (User & Role):</label>
              <select value={selectedUser} onChange={(e) => setSelectedUser(e.target.value)} style={{ width: "100%", padding: "8px", marginTop: "4px" }}>
                {users.map(u => (
                  <option key={u.user_id} value={u.user_id}>{u.name} — {u.role} ({u.department})</option>
                ))}
              </select>
            </div>

            <div>
              <label style={{ fontSize: "13px", fontWeight: "600" }}>Target Patient Record:</label>
              <select value={selectedPatient} onChange={(e) => setSelectedPatient(e.target.value)} style={{ width: "100%", padding: "8px", marginTop: "4px" }}>
                {patients.map(p => (
                  <option key={p.patient_id} value={p.patient_id}>{p.patient_id} ({p.department}) {p.is_restricted ? "[RESTRICTED]" : ""}</option>
                ))}
              </select>
            </div>

            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: "10px" }}>
              <div>
                <label style={{ fontSize: "12px", fontWeight: "600" }}>Action:</label>
                <select value={action} onChange={(e) => setAction(e.target.value)} style={{ width: "100%", padding: "7px", marginTop: "4px" }}>
                  <option value="VIEW_EHR">VIEW_EHR</option>
                  <option value="VIEW_DEMOGRAPHICS">VIEW_DEMOGRAPHICS</option>
                  <option value="UPDATE_PRESCRIPTION">UPDATE_PRESCRIPTION</option>
                </select>
              </div>
              <div>
                <label style={{ fontSize: "12px", fontWeight: "600" }}>Hour (0–23):</label>
                <input type="number" min="0" max="23" value={simHour} onChange={(e) => setSimHour(e.target.value)} style={{ width: "100%", padding: "7px", marginTop: "4px" }} />
              </div>
              <div>
                <label style={{ fontSize: "12px", fontWeight: "600" }}>Records / 1hr:</label>
                <input type="number" min="1" max="100" value={simVolume} onChange={(e) => setSimVolume(e.target.value)} style={{ width: "100%", padding: "7px", marginTop: "4px" }} />
              </div>
            </div>

            <button type="submit" style={{ backgroundColor: "#0b1d3a", color: "#fff", padding: "10px", border: "none", borderRadius: "6px", fontWeight: "bold", cursor: "pointer" }}>
              Request Patient Record
            </button>
          </form>

          {accessResponse && (
            <div style={{ marginTop: "14px", padding: "12px", borderRadius: "6px", backgroundColor: accessResponse.status === "GRANTED" ? "#f0fdf4" : "#fef2f2", border: "1px solid #cbd5e1", fontSize: "13px" }}>
              <strong>Status: {accessResponse.status}</strong>
              {accessResponse.message && <p style={{ margin: "4px 0" }}>{accessResponse.message}</p>}
              {accessResponse.ehr_data && (
                <p style={{ margin: "4px 0" }}>
                  Record: <b>{accessResponse.ehr_data.name}</b> | Dept: {accessResponse.ehr_data.department}
                  {accessResponse.ehr_data.diagnosis && ` | Diagnosis: ${accessResponse.ehr_data.diagnosis}`}
                </p>
              )}
              <p style={{ margin: "4px 0 0", color: "#1e293b" }}>
                <b>Risk Score:</b> {(accessResponse.security_analysis || accessResponse.security_alert)?.privacy_risk_score}/100 —{" "}
                <i>{(accessResponse.security_analysis || accessResponse.security_alert)?.xai_explanation}</i>
              </p>
            </div>
          )}
        </div>

        {/* Right: Risk Distribution Chart & ML Benchmarks */}
        <div style={{ backgroundColor: "#fff", padding: "20px", borderRadius: "10px", boxShadow: "0 1px 3px rgba(0,0,0,0.1)" }}>
          <h2 style={{ marginTop: 0, fontSize: "17px", color: "#0b1d3a" }}>2. Privacy Risk Distribution & Model Benchmarks</h2>
          <div style={{ width: "100%", height: 170 }}>
            <ResponsiveContainer>
              <BarChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="name" />
                <YAxis />
                <Tooltip />
                <Bar dataKey="count" radius={[6, 6, 0, 0]}>
                  {chartData.map((entry, idx) => <Cell key={idx} fill={entry.color} />)}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>

          <h3 style={{ fontSize: "14px", margin: "12px 0 6px", color: "#0b1d3a" }}>Unsupervised ML Model Evaluation (Synthetic Benchmark)</h3>
          <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "12px" }}>
            <thead>
              <tr style={{ backgroundColor: "#0b1d3a", color: "#facc15" }}>
                <th style={{ padding: "6px", textAlign: "left" }}>Model</th>
                <th style={{ padding: "6px" }}>Precision</th>
                <th style={{ padding: "6px" }}>Recall</th>
                <th style={{ padding: "6px" }}>F1</th>
                <th style={{ padding: "6px" }}>ROC-AUC</th>
              </tr>
            </thead>
            <tbody>
              {benchmarks.map((b, i) => (
                <tr key={i} style={{ borderBottom: "1px solid #e2e8f0", textAlign: "center" }}>
                  <td style={{ padding: "6px", textAlign: "left", fontWeight: "600" }}>{b.Model}</td>
                  <td>{b.Precision}</td>
                  <td>{b.Recall}</td>
                  <td>{b["F1-Score"]}</td>
                  <td>{b["ROC-AUC"]}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Bottom: Explainable Security Alert Log Table */}
      <div style={{ backgroundColor: "#fff", padding: "20px", borderRadius: "10px", boxShadow: "0 1px 3px rgba(0,0,0,0.1)" }}>
        <h2 style={{ marginTop: 0, fontSize: "17px", color: "#0b1d3a" }}>3. Real-Time Access Audit Logs & XAI Anomaly Explanations</h2>
        <div style={{ overflowX: "auto" }}>
          <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "13px" }}>
            <thead>
              <tr style={{ backgroundColor: "#0b1d3a", color: "#fff", textAlign: "left" }}>
                <th style={{ padding: "8px" }}>Log ID</th>
                <th style={{ padding: "8px" }}>User (Dept)</th>
                <th style={{ padding: "8px" }}>Patient (Dept)</th>
                <th style={{ padding: "8px" }}>Action</th>
                <th style={{ padding: "8px" }}>Risk Score</th>
                <th style={{ padding: "8px" }}>Severity</th>
                <th style={{ padding: "8px" }}>Explainable AI (XAI) Reason</th>
              </tr>
            </thead>
            <tbody>
              {securityData.logs.slice(0, 12).map((log, idx) => (
                <tr key={idx} style={{ borderBottom: "1px solid #e2e8f0" }}>
                  <td style={{ padding: "8px", fontWeight: "600" }}>{log.log_id}</td>
                  <td style={{ padding: "8px" }}>{log.user_id} ({log.user_department})</td>
                  <td style={{ padding: "8px" }}>{log.patient_id} ({log.patient_department})</td>
                  <td style={{ padding: "8px" }}>{log.action}</td>
                  <td style={{ padding: "8px", fontWeight: "bold" }}>{log.privacy_risk_score} / 100</td>
                  <td style={{ padding: "8px" }}><span style={badgeStyle(log.risk_severity)}>{log.risk_severity}</span></td>
                  <td style={{ padding: "8px", color: "#334155" }}>{log.xai_explanation}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}