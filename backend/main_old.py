import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Annotated, Literal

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

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src"))
from preprocessing import FEATURES, TYPE_MAP, add_features  # noqa: E402

THRESHOLD = 0.5
model = joblib.load(ROOT / "models" / "best_model.joblib")   # loaded once
model.n_jobs = 1
explainer = shap.TreeExplainer(model)

app = FastAPI(title="SmartMaintain API")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173"],
                   allow_methods=["*"], allow_headers=["*"])   # let React call the API


class Sensors(BaseModel):                # format of the data received (checked automatically)
    air_temp: float
    process_temp: float
    rpm: float
    torque: float
    tool_wear: float


def get_db():                            # one database session per request
    with SessionLocal() as db:
        yield db


DB = Annotated[Session, Depends(get_db)]


def analyze(product_type, sensors):      # sensors -> risk + prediction + SHAP
    X = add_features(pd.DataFrame([{"type": TYPE_MAP[product_type], **sensors}]))[FEATURES]
    risk = float(model.predict_proba(X)[0, 1])
    sv = explainer(X)
    values = sv.values[0, :, 1] if len(sv.shape) == 3 else sv.values[0]
    return {"risk": risk, "prediction": int(risk >= THRESHOLD),
            "shap": dict(zip(FEATURES, values.round(4).tolist()))}


def to_dict(r):                          # database row -> JSON
    return None if r is None else {c.name: getattr(r, c.name) for c in Reading.__table__.columns}


def latest(db):                          # last reading of each machine
    q = select(Reading).distinct(Reading.machine_id).order_by(Reading.machine_id, Reading.id.desc())
    return {r.machine_id: r for r in db.scalars(q)}


@app.post("/readings/{machine_id}")      # simulator: new measurement -> predict + save
def add_reading(machine_id: str, s: Sensors, db: DB):
    machine = db.get(Machine, machine_id)
    if machine is None:
        raise HTTPException(404, "Unknown machine")
    reading = Reading(machine_id=machine_id, **s.model_dump(),
                      **analyze(machine.product_type, s.model_dump()))
    db.add(reading)
    db.commit()
    return to_dict(reading)


@app.post("/readings")            # the simulator sends a measurement -> predict + save                    # "what if" test, not saved
def predict(s: Sensors, product_type: Literal["L", "M", "H"] = "L"):
    return analyze(product_type, s.model_dump())


@app.get("/readings")                    # recent readings (all, or one machine = history)
def readings(db: DB, machine_id: str | None = None, limit: int = 10):
    q = select(Reading).order_by(Reading.id.desc()).limit(limit)
    if machine_id:
        q = q.where(Reading.machine_id == machine_id)
    return [to_dict(r) for r in db.scalars(q)]


@app.get("/machines")                    # the 24 machines + their last reading
def machines(db: DB):
    last = latest(db)
    return [{"id": m.id, "product_type": m.product_type, "last": to_dict(last.get(m.id))}
            for m in db.scalars(select(Machine).order_by(Machine.id))]


@app.get("/dashboard")                   # everything the Dashboard page needs
def dashboard(db: DB):
    risks = [r.risk for r in latest(db).values()]
    avg = sum(risks) / len(risks) if risks else 0
    total = db.scalar(select(func.count(Reading.id)))
    failures = db.scalar(select(func.count(Reading.id)).where(Reading.prediction == 1))
    t = func.date_trunc("minute", Reading.created_at).label("t")
    since = datetime.now(timezone.utc) - timedelta(hours=1)
    trend = db.execute(select(t, func.avg(Reading.risk)).where(Reading.created_at >= since)
                       .group_by(t).order_by(t))
    shaps = db.scalars(select(Reading.shap).order_by(Reading.id.desc()).limit(500)).all()
    return {
        "machines": db.scalar(select(func.count(Machine.id))),
        "health": round(100 * (1 - avg), 1),
        "avg_risk": round(100 * avg, 1),
        "alerts": sum(r >= THRESHOLD for r in risks),
        "failure_rate": round(100 * failures / total, 1) if total else 0,
        "trend": [{"time": time, "health": round(100 * (1 - a), 1)} for time, a in trend],
        "shap": pd.DataFrame(shaps).abs().mean().sort_values(ascending=False).round(4).to_dict()
                if shaps else {},
    }