from datetime import datetime

from sqlalchemy import JSON, DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column

from database import Base


class Machine(Base):                     # table "machines": one row per machine
    __tablename__ = "machines"
    id: Mapped[str] = mapped_column(String(10), primary_key=True)   # "M-01"
    product_type: Mapped[str] = mapped_column(String(1))             # L, M or H


class Reading(Base):                     # table "readings": one row per measurement
    __tablename__ = "readings"
    id: Mapped[int] = mapped_column(primary_key=True)                # 1, 2, 3... automatic
    machine_id: Mapped[str] = mapped_column(ForeignKey("machines.id"), index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True)   # date filled by PostgreSQL

    # Sensor values
    air_temp: Mapped[float]
    process_temp: Mapped[float]
    rpm: Mapped[float]
    torque: Mapped[float]
    tool_wear: Mapped[float]

    # Model result
    risk: Mapped[float]                  # risk score between 0 and 1
    prediction: Mapped[int]              # 1 = failure, 0 = normal
    shap: Mapped[dict] = mapped_column(JSON)   # SHAP contributions {feature: value}