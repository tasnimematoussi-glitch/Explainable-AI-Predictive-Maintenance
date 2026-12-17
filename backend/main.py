import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Literal

import joblib
import pandas as pd
import shap
from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from database import SessionLocal
from models import Machine, Reading

# Reuse the ML code from src/
ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src"))
from preprocessing import FEATURES, TYPE_MAP, add_features  # noqa: E402

THRESHOLD = 0.5                                           # risk >= 50 % -> failure alert
model = joblib.load(ROOT / "models" / "best_model.joblib")
model.n_jobs = 1                                          # faster for 1 machine at a time
explainer = shap.TreeExplainer(model)                     # created once, reused

app = FastAPI(title="SmartMaintain API")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173"],
                   allow_methods=["*"], allow_headers=["*"])   # allow React to call the API


# ---------- Data formats (checked automatically by FastAPI) ----------
class Sensors(BaseModel):
    air_temp: float
    process_temp: float
    rpm: float
    torque: float
    tool_wear: float


class ReadingIn(Sensors):
    machine_id: str


class PredictIn(Sensors):
    product_type: Literal["L", "M", "H"]


# ---------- Helpers ----------
def get_db():                     # one database session per request, closed after
    with SessionLocal() as db:
        yield db


def analyze(product_type, sensors):
    """Sensors -> risk score + SHAP contribution of each feature."""
    X = add_features(pd.DataFrame([{"type": TYPE_MAP[product_type], **sensors}]))[FEATURES]
    risk = float(model.predict_proba(X)[0, 1])
    sv = explainer(X)
    values = sv.values[0, :, 1] if len(sv.shape) == 3 else sv.values[0]
    return risk, dict(zip(FEATURES, values.round(4).tolist()))


def to_dict(r):                   # database row -> JSON
    return None if r is None else {c.name: getattr(r, c.name) for c in Reading.__table__.columns}


def latest_readings(db):          # last reading of each machine (PostgreSQL DISTINCT ON)
    q = select(Reading).distinct(Reading.machine_id).order_by(Reading.machine_id, Reading.id.desc())
    return db.scalars(q).all()


# ---------- Endpoints ----------
@app.post("/readings")            # the simulator sends a measurement -> predict + save
def add_reading(r: ReadingIn, db: Session = Depends(get_db)):
    machine = db.get(Machine, r.machine_id)
    if machine is None:
        raise HTTPException(404, "Unknown machine")
    sensors = r.model_dump(exclude={"machine_id"})
    risk, contrib = analyze(machine.product_type, sensors)
    reading = Reading(machine_id=r.machine_id, **sensors, risk=risk,
                      prediction=int(risk >= THRESHOLD), shap=contrib)
    db.add(reading)
    db.commit()
    return to_dict(reading)


@app.post("/predict")             # "what if" test from the Explainability page (not saved)
def predict(p: PredictIn):
    sensors = p.model_dump(exclude={"product_type"})
    risk, contrib = analyze(p.product_type, sensors)
    return {"risk": risk, "prediction": int(risk >= THRESHOLD), "shap": contrib}


@app.get("/machines")             # the 24 machines + their last reading
def machines(db: Session = Depends(get_db)):
    latest = {r.machine_id: r for r in latest_readings(db)}
    return [{"id": m.id, "product_type": m.product_type, "last": to_dict(latest.get(m.id))}
            for m in db.scalars(select(Machine).order_by(Machine.id))]


@app.get("/machines/{machine_id}/history")   # last readings of one machine
def history(machine_id: str, limit: int = 50, db: Session = Depends(get_db)):
    q = select(Reading).where(Reading.machine_id == machine_id).order_by(Reading.id.desc()).limit(limit)
    return [to_dict(r) for r in db.scalars(q)]


@app.get("/stats")                # the 4 cards + donut of the Dashboard
def stats(db: Session = Depends(get_db)):
    risks = [r.risk for r in latest_readings(db)]
    avg = sum(risks) / len(risks) if risks else 0
    total = db.scalar(select(func.count(Reading.id)))
    failures = db.scalar(select(func.count(Reading.id)).where(Reading.prediction == 1))
    return {"machines": db.scalar(select(func.count(Machine.id))),
            "health": round(100 * (1 - avg), 1),
            "avg_risk": round(100 * avg, 1),
            "alerts": sum(r >= THRESHOLD for r in risks),
            "readings": total,
            "failure_rate": round(100 * failures / total, 1) if total else 0}


@app.get("/readings/recent")      # "Recent Predictions" table
def recent(limit: int = 10, db: Session = Depends(get_db)):
    return [to_dict(r) for r in db.scalars(select(Reading).order_by(Reading.id.desc()).limit(limit))]


@app.get("/trend")                # "Machine Health Trend": average health per minute
def trend(minutes: int = 60, db: Session = Depends(get_db)):
    t = func.date_trunc("minute", Reading.created_at).label("t")
    since = datetime.now(timezone.utc) - timedelta(minutes=minutes)
    q = select(t, func.avg(Reading.risk)).where(Reading.created_at >= since).group_by(t).order_by(t)
    return [{"time": time, "health": round(100 * (1 - avg), 1)} for time, avg in db.execute(q)]


@app.get("/shap/global")          # "Explainability (SHAP)" panel: mean |SHAP| of recent readings
def shap_global(limit: int = 500, db: Session = Depends(get_db)):
    rows = db.scalars(select(Reading.shap).order_by(Reading.id.desc()).limit(limit)).all()
    if not rows:
        return {}
    return pd.DataFrame(rows).abs().mean().sort_values(ascending=False).round(4).to_dict()