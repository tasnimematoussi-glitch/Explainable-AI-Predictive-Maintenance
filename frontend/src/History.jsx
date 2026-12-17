import { useEffect, useState } from "react";
import { API } from "./api";

const MACHINES = Array.from({ length: 24 }, (_, i) => `M-${String(i + 1).padStart(2, "0")}`);   // M-01 ... M-24

const mainReason = (shap) => {           // feature with the biggest SHAP impact (+ = towards failure)
  const [feature, v] = Object.entries(shap).sort((a, b) => Math.abs(b[1]) - Math.abs(a[1]))[0];
  return `${feature} (${v > 0 ? "+" : ""}${v.toFixed(2)})`;
};

export default function History() {
  const [machine, setMachine] = useState("All");
  const [alertsOnly, setAlertsOnly] = useState(false);
  const [rows, setRows] = useState([]);

  useEffect(() => {                      // reload when another machine is chosen
    const route = machine === "All" ? "readings/recent?limit=500" : `machines/${machine}/history?limit=500`;
    fetch(`${API}/${route}`).then((r) => r.json()).then(setRows).catch(() => {});
  }, [machine]);

  const shown = rows.filter((r) => !alertsOnly || r.prediction === 1).slice(0, 100);

  return (
    <div className="panel">
      <div className="filters">
        <label>Machine
          <select value={machine} onChange={(e) => setMachine(e.target.value)}>
            <option>All</option>
            {MACHINES.map((m) => <option key={m}>{m}</option>)}
          </select>
        </label>
        <label><input type="checkbox" checked={alertsOnly} onChange={(e) => setAlertsOnly(e.target.checked)} /> Alerts only</label>
        <span>{shown.length} readings shown</span>
      </div>
      <table>
        <thead>
          <tr><th>Date & Time</th><th>Machine</th><th>Air [K]</th><th>Process [K]</th><th>rpm</th>
            <th>Torque [Nm]</th><th>Tool wear [min]</th><th>Risk</th><th>Main reason (SHAP)</th></tr>
        </thead>
        <tbody>
          {shown.map((r) => (
            <tr key={r.id}>
              <td>{new Date(r.created_at).toLocaleString()}</td>
              <td>{r.machine_id}</td>
              <td>{r.air_temp}</td><td>{r.process_temp}</td><td>{r.rpm}</td><td>{r.torque}</td><td>{r.tool_wear}</td>
              <td><span className={`tag ${r.prediction ? "bad" : "good"}`}>{(100 * r.risk).toFixed(0)}%</span></td>
              <td>{mainReason(r.shap)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
