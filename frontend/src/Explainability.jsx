import { useEffect, useState } from "react";
import { API } from "./api";

const SLIDERS = [   // [key, label, min, max, step]
  ["air_temp", "Air temperature [K]", 295, 305, 0.1],
  ["process_temp", "Process temperature [K]", 305, 314, 0.1],
  ["rpm", "Rotational speed [rpm]", 1150, 2900, 10],
  ["torque", "Torque [Nm]", 3, 77, 0.5],
  ["tool_wear", "Tool wear [min]", 0, 255, 1],
];

export default function Explainability() {
  const [input, setInput] = useState({ product_type: "L", air_temp: 300, process_temp: 310, rpm: 1500, torque: 40, tool_wear: 100 });
  const [result, setResult] = useState(null);

  useEffect(() => {                        // ask the API again each time a value changes
    fetch(`${API}/predict`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(input) })
      .then((r) => r.json()).then(setResult).catch(() => {});
  }, [input]);

  return (
    <div className="row two">
      <div className="panel">
        <h3>Machine parameters</h3>
        <label>Product type
          <select value={input.product_type} onChange={(e) => setInput({ ...input, product_type: e.target.value })}>
            <option>L</option><option>M</option><option>H</option>
          </select>
        </label>
        {SLIDERS.map(([key, label, min, max, step]) => (
          <label key={key}>{label}: <b>{input[key]}</b>
            <input type="range" min={min} max={max} step={step} value={input[key]}
              onChange={(e) => setInput({ ...input, [key]: Number(e.target.value) })} />
          </label>
        ))}
      </div>
      <div className="panel">
        <h3>Prediction and explanation</h3>
        {result && <Risk risk={result.risk} />}
        {result && <Reasons shap={result.shap} />}
      </div>
    </div>
  );
}

export function Risk({ risk }) {           // big % + status label
  const [label, cls] = risk >= 0.5 ? ["Maintenance needed", "bad"] : risk >= 0.3 ? ["Watch this machine", "mid"] : ["Normal", "good"];
  return <p className="risk"><b>{(100 * risk).toFixed(0)}%</b><span className={`tag ${cls}`}>{label}</span></p>;
}

export function Reasons({ shap }) {        // SHAP bars: red = towards failure, blue = towards normal
  const items = Object.entries(shap).sort((a, b) => Math.abs(b[1]) - Math.abs(a[1])).slice(0, 6);
  const max = Math.max(...items.map(([, v]) => Math.abs(v)), 0.0001);
  return (
    <>
      {items.map(([feature, v]) => (
        <div className="shap-row" key={feature}>
          <span>{feature}</span>
          <div className="bar"><div className={v > 0 ? "up" : "down"} style={{ width: `${(100 * Math.abs(v)) / max}%` }} /></div>
          <b>{v > 0 ? "+" : ""}{v.toFixed(3)}</b>
        </div>
      ))}
      <small>Red pushes towards failure, blue pushes towards normal.</small>
    </>
  );
}
