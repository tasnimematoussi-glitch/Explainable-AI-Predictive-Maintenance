import { useEffect, useState } from "react";
import { Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { API } from "./api";
import { Reasons, Risk } from "./Explainability";

const level = (risk) => (risk >= 0.5 ? ["High", "bad"] : risk >= 0.3 ? ["Medium", "mid"] : ["Low", "good"]);

export default function Monitoring() {
  const [machines, setMachines] = useState([]);
  const [selected, setSelected] = useState(null);   // id of the clicked machine
  const [history, setHistory] = useState([]);

  useEffect(() => {                                 // reload every 5 s (and when another machine is clicked)
    const load = () => {
      fetch(`${API}/machines`).then((r) => r.json()).then(setMachines).catch(() => {});
      if (selected) fetch(`${API}/machines/${selected}/history?limit=30`).then((r) => r.json()).then(setHistory).catch(() => {});
    };
    load();
    const timer = setInterval(load, 5000);
    return () => clearInterval(timer);
  }, [selected]);

  const last = history[0];                          // most recent reading of the selected machine
  return (
    <>
      <div className="machines">
        {machines.map((m) => (
          <button key={m.id} onClick={() => setSelected(m.id)}
            className={`machine ${m.last ? level(m.last.risk)[1] : ""} ${selected === m.id ? "selected" : ""}`}>
            <b>{m.id}</b><small>Type {m.product_type}</small>
            <span>{m.last ? `${(100 * m.last.risk).toFixed(0)}%` : "–"}</span>
            <small>{m.last ? level(m.last.risk)[0] : "No data"}</small>
          </button>
        ))}
      </div>

      {last && (
        <div className="row two">
          <div className="panel">
            <h3>{selected}: risk over the last readings</h3>
            <ResponsiveContainer width="100%" height={230}>
              <LineChart data={[...history].reverse().map((r) => ({ time: r.created_at.slice(11, 19), risk: Math.round(100 * r.risk) }))}>
                <XAxis dataKey="time" />
                <YAxis domain={[0, 100]} unit="%" />
                <Tooltip />
                <Line dataKey="risk" stroke="#4f7a1f" strokeWidth={2} dot={false} />
              </LineChart>
            </ResponsiveContainer>
            <p>Last reading: rpm {last.rpm} · torque {last.torque} Nm · tool wear {last.tool_wear} min ·
              air {last.air_temp} K · process {last.process_temp} K</p>
          </div>
          <div className="panel">
            <h3>Why? (last reading)</h3>
            <Risk risk={last.risk} />
            <Reasons shap={last.shap} />
          </div>
        </div>
      )}
    </>
  );
}
