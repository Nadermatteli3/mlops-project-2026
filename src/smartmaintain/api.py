"""Local inference service, including input validation and model provenance."""

import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated, Literal

import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException, Response
from prometheus_client import REGISTRY, Counter, Gauge
from prometheus_client.openmetrics.exposition import CONTENT_TYPE_LATEST, generate_latest
from pydantic import BaseModel, ConfigDict, Field

from .data import FEATURES


class Reading(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)
    type: Literal["L", "M", "H"]
    air_k: float = Field(gt=0)
    process_k: float = Field(gt=0)
    rpm: float = Field(gt=0)
    torque_nm: float = Field(ge=0)
    wear_min: float = Field(ge=0)


class Prediction(BaseModel):
    failure: int
    score: float
    model_version: str


DRIFT = Gauge("smartmaintain_drift_share", "Fraction des entrées en dérive", ["scenario"])
REQUESTS = Counter("smartmaintain_readings", "Nombre de relevés traités")


@asynccontextmanager
async def lifespan(app: FastAPI):
    path = Path(os.getenv("MODEL_PATH", "build/champion.joblib"))
    app.state.bundle = joblib.load(path) if path.is_file() else None
    yield


app = FastAPI(title="SmartMaintain", lifespan=lifespan)


def bundle():
    if app.state.bundle is None:
        raise HTTPException(503, "Modèle indisponible")
    return app.state.bundle


@app.get("/health")
def health():
    model = bundle()
    return {"status": "ready", "model_version": model["version"], "run_id": model["run_id"]}


def infer(readings: list[Reading]) -> list[Prediction]:
    loaded = bundle()
    frame = pd.DataFrame([list(r.model_dump().values()) for r in readings], columns=FEATURES)
    model = loaded["model"]
    scores = model.predict_proba(frame)[:, 1]
    labels = model.predict(frame)
    REQUESTS.inc(len(readings))
    return [
        Prediction(score=float(score), failure=int(label), model_version=loaded["version"])
        for score, label in zip(scores, labels, strict=True)
    ]


@app.post("/predict")
def predict(reading: Reading) -> Prediction:
    return infer([reading])[0]


@app.post("/predict/batch")
def batch(
    readings: Annotated[list[Reading], Field(min_length=1, max_length=256)],
) -> list[Prediction]:
    return infer(readings)


@app.get("/metrics")
def metrics():
    import json

    for scenario in ("normal", "temperature", "concept"):
        path = Path(os.getenv("MONITOR_DIR", "build")) / f"drift-{scenario}.json"
        if path.is_file():
            DRIFT.labels(scenario).set(json.loads(path.read_text())["drift_share"])
    return Response(generate_latest(REGISTRY), media_type=CONTENT_TYPE_LATEST)
