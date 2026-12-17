import { useEffect, useState } from "react";
import { Bell, Cog, History as HistoryIcon, LayoutDashboard, Lightbulb, MonitorCog, Search, Settings as SettingsIcon } from "lucide-react";
import { API } from "./api";
import Dashboard from "./Dashboard";
import Explainability from "./Explainability";
import History from "./History";
import Monitoring from "./Monitoring";
import Settings from "./Settings";

const PAGES = [
  { name: "Dashboard", icon: LayoutDashboard },
  { name: "Machine Monitoring", icon: MonitorCog },
  { name: "Explainability", icon: Lightbulb },
  { name: "History", icon: HistoryIcon },
  { name: "Settings", icon: SettingsIcon },
];

export default function App() {
  const [page, setPage] = useState("Dashboard");   // page shown on screen
  const [online, setOnline] = useState(false);     // is the API answering?

  useEffect(() => {                                // runs once, when the app opens
    const check = () => fetch(`${API}/stats`).then(() => setOnline(true)).catch(() => setOnline(false));
    check();
    const timer = setInterval(check, 5000);        // check again every 5 s
    return () => clearInterval(timer);
  }, []);

  return (
    <div className="layout">
      <aside className="sidebar">
        <div className="logo">
          <Cog size={42} />
          <div><b>Smart<span>Maintain</span></b><small>Explainable AI for Industrial Predictive Maintenance</small></div>
        </div>
        {PAGES.map(({ name, icon: Icon }) => (
          <button key={name} className={page === name ? "active" : ""} onClick={() => setPage(name)}>
            <Icon size={22} /> {name}
          </button>
        ))}
      </aside>

      <main>
        <header>
          <div className="search"><Search size={18} /><input placeholder="Search for machines..." /></div>
          <span className="status"><i className={online ? "dot on" : "dot off"} /> {online ? "System Online" : "API Offline"}</span>
          <Bell size={22} />
          <span className="avatar">T</span> Tasnim
        </header>
        <section className="content">
          <h1>{page === "Dashboard" ? "Welcome back, Tasnim!" : page}</h1>
          <p className="subtitle">Monitor. Predict. Understand.</p>
          {page === "Dashboard" && <Dashboard />}
          {page === "Machine Monitoring" && <Monitoring />}
          {page === "Explainability" && <Explainability />}
          {page === "History" && <History />}
          {page === "Settings" && <Settings />}
        </section>
      </main>
    </div>
  );
}