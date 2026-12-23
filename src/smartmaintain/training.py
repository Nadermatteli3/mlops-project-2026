"""Train both baselines, select by training CV, log evidence and register the winner."""

import json
import os
from pathlib import Path

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import mlflow
import mlflow.sklearn
import pandas as pd
from mlflow import MlflowClient
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    ConfusionMatrixDisplay,
    PrecisionRecallDisplay,
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from .data import DIGEST, FEATURES, NUM, OUT, SEED, TARGET

NAME = "SmartMaintain"


def candidates():
    for name, model, scaling in [
        (
            "logistic_regression",
            LogisticRegression(class_weight="balanced", max_iter=1000, random_state=SEED),
            StandardScaler(),
        ),
        (
            "random_forest",
            RandomForestClassifier(
                n_estimators=200, class_weight="balanced", random_state=SEED, n_jobs=2
            ),
            "passthrough",
        ),
    ]:
        prep = ColumnTransformer(
            [("type", OneHotEncoder(handle_unknown="ignore"), ["Type"]), ("num", scaling, NUM)]
        )
        yield name, Pipeline([("prep", prep), ("model", model)])


def fit() -> None:
    train, test = [pd.read_csv(OUT / f"{part}.csv") for part in ("train", "test")]
    cv = StratifiedKFold(5, shuffle=True, random_state=SEED)
    rows = []
    fig, ax = plt.subplots()
    for name, model in candidates():
        x, y = train[FEATURES], train[TARGET]
        cv_score = cross_val_score(model, x, y, cv=cv, scoring="f1").mean()
        model.fit(x, y)
        actual = test[TARGET]
        labels = model.predict(test[FEATURES])
        scores = model.predict_proba(test[FEATURES])[:, 1]
        tn, fp, fn, tp = confusion_matrix(actual, labels, labels=[0, 1]).ravel()
        rows.append(
            {
                "model": name,
                "cv_f1": float(cv_score),
                "f1": f1_score(actual, labels),
                "precision": precision_score(actual, labels),
                "recall": recall_score(actual, labels),
                "average_precision": average_precision_score(actual, scores),
                "fpr": fp / (fp + tn),
                "tp": int(tp),
                "fp": int(fp),
                "fn": int(fn),
                "tn": int(tn),
            }
        )
        joblib.dump(model, OUT / f"{name}.joblib", compress=3)
        PrecisionRecallDisplay.from_predictions(actual, scores, name=name, ax=ax)
        cm = ConfusionMatrixDisplay.from_predictions(actual, labels)
        cm.figure_.savefig(OUT / f"{name}-cm.png")
        plt.close(cm.figure_)
    fig.savefig(OUT / "precision-recall.png", bbox_inches="tight")
    plt.close(fig)
    (OUT / "metrics.json").write_text(json.dumps(rows, indent=2))


def register() -> str:
    mlflow.set_tracking_uri(os.getenv("MLFLOW_TRACKING_URI", "sqlite:///mlflow.db"))
    mlflow.set_experiment("SmartMaintain-final")
    client = MlflowClient()
    rows = json.loads((OUT / "metrics.json").read_text())
    winner = max(rows, key=lambda row: row["cv_f1"])["model"]
    for row in rows:
        name = row["model"]
        model = joblib.load(OUT / f"{name}.joblib")
        with mlflow.start_run(run_name=name) as run:
            mlflow.log_params(model["model"].get_params())
            mlflow.log_params({"data_md5": DIGEST, "folds": 5, "test_fraction": 0.2})
            mlflow.log_metrics({k: v for k, v in row.items() if k != "model"})
            mlflow.log_artifact(str(OUT / f"{name}-cm.png"))
            mlflow.log_artifact(str(OUT / "precision-recall.png"))
            sample = pd.read_csv(OUT / "train.csv", nrows=3)[FEATURES]
            mlflow.sklearn.log_model(
                model,
                "model",
                input_example=sample,
                pip_requirements=["scikit-learn==1.6.1", "pandas==2.2.3"],
            )
            if name == winner:
                version = mlflow.register_model(f"runs:/{run.info.run_id}/model", NAME)
                client.set_registered_model_alias(NAME, "champion", version.version)
                # The offline serving bundle contains exactly the registered estimator.
                bundle = {
                    "model": model,
                    "version": str(version.version),
                    "run_id": run.info.run_id,
                }
                tmp = OUT / f"bundle-{run.info.run_id}.tmp"
                joblib.dump(bundle, tmp, compress=3)
                tmp.replace(OUT / "champion.joblib")
                Path(OUT / "champion.json").write_text(
                    json.dumps({k: v for k, v in bundle.items() if k != "model"})
                )
    return winner
