import { API } from "./api";

const INFO = [
  ["API address", API],
  ["Model", "Random Forest (300 trees, class_weight = balanced)"],
  ["Dataset", "AI4I 2020 Predictive Maintenance (UCI)"],
  ["Explainability", "SHAP TreeExplainer"],
  ["Alert levels", "High ≥ 50 % · Medium 30–50 % · Low < 30 %"],
  ["Refresh", "Every 5 seconds"],
  ["Simulated fleet", "24 machines (14 L, 7 M, 3 H), one reading every 5 s"],
];

export default function Settings() {
  return (
    <div className="panel">
      <h3>System information</h3>
      <table>
        <tbody>{INFO.map(([key, value]) => <tr key={key}><th>{key}</th><td>{value}</td></tr>)}</tbody>
      </table>
    </div>
  );
}
