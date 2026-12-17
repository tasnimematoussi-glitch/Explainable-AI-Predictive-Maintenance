import { useEffect, useState } from "react";
import { Activity, AlertTriangle, Bell, Cpu } from "lucide-react";
import { Area, AreaChart, Cell, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { API } from "./Api";

const level = (risk) => (risk >= 0.5 ? ["High", "bad"] : risk >= 0.3 ? ["Medium", "mid"] : ["Low", "good"]);

export default function Dashboard() {
  const [data, setData] = useState(null);

  useEffect(() => {                         // load the 4 API routes now, then every 5 s
    const load = () =>
      Promise.all(["stats", "trend", "shap/global", "readings/recent?limit=6"]
        .map((route) => fetch(`${API}/${route}`).then((r) => r.json())))
        .then(([stats, trend, shap, recent]) => setData({ stats, trend, shap, recent }))
        .catch(() => {});
    load();
    const timer = setInterval(load, 5000);
    return () => clearInterval(timer);
  }, []);

  if (!data) return <p>Loading...</p>;
  const { stats, trend, shap, recent } = data;
  const maxShap = Math.max(...Object.values(shap), 0.0001);
  const donut = [{ name: "Failure", value: stats.failure_rate }, { name: "No Failure", value: 100 - stats.failure_rate }];

  return (
    <>
      <div className="cards">
        <Card icon={Activity} title="Machine Health" value={`${stats.health}%`} />
        <Card icon={AlertTriangle} title="Failure Risk" value={`${stats.avg_risk}%`} />
        <Card icon={Cpu} title="Machines Monitored" value={stats.machines} />
        <Card icon={Bell} title="Alerts" value={stats.alerts} />
      </div>

      <div className="row">
        <div className="panel">
          <h3>Machine Health Trend</h3>
          <ResponsiveContainer width="100%" height={230}>
            <AreaChart data={trend.map((t) => ({ ...t, time: t.time.slice(11, 16) }))}>
              <XAxis dataKey="time" />
              <YAxis domain={[0, 100]} />
              <Tooltip />
              <Area dataKey="health" stroke="#4f7a1f" fill="#c8e05a" strokeWidth={2} />
            </AreaChart>
          </ResponsiveContainer>
        </div>

        <div className="panel">
          <h3>Failure Risk Distribution</h3>
          <div className="donut">
            <ResponsiveContainer width="100%" height={200}>
              <PieChart>
                <Pie data={donut} dataKey="value" innerRadius={60} outerRadius={85}>
                  <Cell fill="#34431f" />
                  <Cell fill="#c8e05a" />
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
            <p className="donut-label"><span><b>{stats.failure_rate}%</b>Failure Rate</span></p>
          </div>
          <p className="legend"><i className="dark" /> Failure <i className="lime" /> No Failure</p>
        </div>

        <div className="panel">
          <h3>Explainability (SHAP)</h3>
          <small>Average impact of each feature on the risk</small>
          {Object.entries(shap).slice(0, 6).map(([feature, value]) => (
            <div className="shap-row" key={feature}>
              <span>{feature}</span>
              <div className="bar"><div style={{ width: `${(100 * value) / maxShap}%` }} /></div>
              <b>{value.toFixed(3)}</b>
            </div>
          ))}
        </div>
      </div>

      <div className="panel">
        <h3>Recent Predictions</h3>
        <table>
          <thead>
            <tr><th>Date & Time</th><th>Machine ID</th><th>Prediction</th><th>Probability</th><th>Risk Level</th></tr>
          </thead>
          <tbody>
            {recent.map((r) => (
              <tr key={r.id}>
                <td>{new Date(r.created_at).toLocaleString()}</td>
                <td>{r.machine_id}</td>
                <td><span className={`tag ${r.prediction ? "bad" : "good"}`}>{r.prediction ? "Failure" : "No Failure"}</span></td>
                <td>{(100 * r.risk).toFixed(1)}%</td>
                <td><span className={`tag ${level(r.risk)[1]}`}>{level(r.risk)[0]}</span></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}

function Card({ icon: Icon, title, value }) {   // one of the 4 cards at the top
  return (
    <div className="card">
      <span className="icon"><Icon size={28} /></span>
      <div><p>{title}</p><b>{value}</b></div>
    </div>
  );
}