import json
from pathlib import Path

import joblib
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from smartmaintain.api import app
from smartmaintain.data import FEATURES, NUM, OUT, TARGET, fetch
from smartmaintain.monitor import compare, monitor, psi, simulate

PAYLOAD = {
    "type": "M",
    "air_k": 298.1,
    "process_k": 308.6,
    "rpm": 1551,
    "torque_nm": 42.8,
    "wear_min": 0,
}


def test_data_contract():
    fetch()
    a, b = [pd.read_csv(OUT / f"{split}.csv") for split in ("train", "test")]
    assert list(a) == FEATURES + [TARGET]
    assert (len(a), len(b), int(b[TARGET].sum())) == (8000, 2000, 68)
    assert set(a.Type) == {"L", "M", "H"}


def test_evidence():
    rows = json.loads((OUT / "metrics.json").read_text())
    assert len(rows) == 2
    for r in rows:
        assert r["tp"] + r["fn"] == 68
        assert r["tn"] + r["fp"] == 1932
    assert (OUT / "precision-recall.png").stat().st_size > 1000


def test_live_model():
    with TestClient(app) as client:
        model = joblib.load(OUT / "champion.joblib")
        expected = model["model"].predict_proba(
            pd.DataFrame([list(PAYLOAD.values())], columns=FEATURES)
        )[0, 1]
        assert client.get("/health").json()["run_id"] == model["run_id"]
        result = client.post("/predict", json=PAYLOAD).json()
        assert result["score"] == pytest.approx(expected)
        assert client.post("/predict/batch", json=[PAYLOAD, PAYLOAD]).json() == [result, result]
        assert "smartmaintain_readings_total" in client.get("/metrics").text


@pytest.mark.parametrize("bad", [{"type": "Z"}, {"rpm": -1}, {"torque_nm": "12"}, {"extra": 3}])
def test_invalid(bad):
    with TestClient(app) as c:
        assert c.post("/predict", json=PAYLOAD | bad).status_code == 422
        assert c.post("/predict/batch", json=[]).status_code == 422


def test_missing_model(monkeypatch, tmp_path):
    monkeypatch.setenv("MODEL_PATH", str(tmp_path / "absent"))
    with TestClient(app) as c:
        assert c.get("/health").status_code == 503
        assert c.post("/predict", json=PAYLOAD).status_code == 503


def test_drift():
    data = pd.read_csv(OUT / "test.csv")
    assert psi(data[NUM[0]], data[NUM[0]]) == 0
    assert not compare(data, data)["critical"]
    assert compare(data, simulate(data, "temperature"))["critical"]
    concept = simulate(data, "concept")
    assert concept[FEATURES].equals(data[FEATURES])
    assert concept[TARGET].sum() > data[TARGET].sum()
    with pytest.raises(ValueError):
        simulate(data, "unknown")


def test_concept_report():
    result = monitor("concept")
    assert result["performance_alert"] and not result["critical"]
    assert Path("build/drift-concept.html").stat().st_size > 1000
