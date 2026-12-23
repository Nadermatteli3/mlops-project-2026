"""Exercise the real training, registry, and lineage in an isolated database."""

import json
from pathlib import Path

from mlflow import MlflowClient

from smartmaintain.data import prepare
from smartmaintain.training import fit, register


def test_training_and_registry(monkeypatch, tmp_path):
    import shutil

    (tmp_path / "data").mkdir()
    shutil.copy("data/ai4i2020.csv", tmp_path / "data")
    monkeypatch.chdir(tmp_path)
    uri = "sqlite:///" + str(tmp_path / "mlflow.db")
    monkeypatch.setenv("MLFLOW_TRACKING_URI", uri)
    prepare()
    fit()
    name = register()
    champion = max(json.loads(Path("build/metrics.json").read_text()), key=lambda row: row["cv_f1"])
    assert champion["model"] == name
    registered = MlflowClient(tracking_uri=uri).get_model_version_by_alias(
        "SmartMaintain", "champion"
    )
    assert registered.run_id == json.loads(Path("build/champion.json").read_text())["run_id"]
