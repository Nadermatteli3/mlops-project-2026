"""Statistical drift tests and independently controlled simulation with delayed labels."""

import json

import joblib
import numpy as np
import pandas as pd
from scipy.stats import chi2_contingency, ks_2samp
from sklearn.metrics import recall_score

from .data import FEATURES, NUM, OUT, TARGET


def psi(reference, current) -> float:
    edges = np.unique(np.quantile(reference, np.linspace(0, 1, 11)))
    edges = np.r_[-np.inf, edges[1:-1], np.inf]

    def frequencies(values):
        counts = np.histogram(values, bins=edges)[0] + 0.5
        return counts / counts.sum()

    p, q = frequencies(reference), frequencies(current)
    return float(np.sum((q - p) * np.log(q / p)))


def wear_band(frame):
    return pd.cut(
        frame[NUM[-1]], [-np.inf, 100, 200, np.inf], labels=["faible", "moyenne", "forte"]
    ).astype(str)


def compare(reference, current) -> dict:
    rows = {}
    for col in NUM:
        p = float(ks_2samp(reference[col], current[col]).pvalue)
        index = psi(reference[col], current[col])
        rows[col] = {"ks_p": p, "psi": index, "drift": bool(p < 0.05 and index >= 0.20)}
    for col in ("Type", "wear_band"):
        a, b = (frame[col] if col == "Type" else wear_band(frame) for frame in (reference, current))
        counts = pd.concat([a.value_counts(), b.value_counts()], axis=1).fillna(0)
        p = float(chi2_contingency(counts.to_numpy().T).pvalue) if len(counts) > 1 else 1.0
        rows[col] = {"chi2_p": p, "drift": p < 0.05}
    share = sum(rows[col]["drift"] for col in FEATURES) / len(FEATURES)
    return {"features": rows, "drift_share": share, "critical": share >= 0.30}


def simulate(test, scenario):
    current = test.copy()
    if scenario == "temperature":
        current[NUM[0]] += 5
        current[NUM[1]] += 5
    elif scenario == "concept":
        # New simulated fault mechanism at the same X, for moderate wear.
        current.loc[current[NUM[-1]].between(90, 130), TARGET] = 1
    elif scenario != "normal":
        raise ValueError("Scénario inconnu")
    return current


def monitor(scenario: str = "temperature") -> dict:
    from evidently import DataDefinition, Dataset, Report
    from evidently.presets import DataDriftPreset

    ref = pd.read_csv(OUT / "train.csv")
    test = pd.read_csv(OUT / "test.csv")
    cur = simulate(test, scenario)
    result = compare(ref, cur)
    model = joblib.load(OUT / "champion.joblib")["model"]
    baseline = recall_score(test[TARGET], model.predict(test[FEATURES]))
    recall = recall_score(cur[TARGET], model.predict(cur[FEATURES]))
    result.update(
        scenario=scenario,
        reference_recall=float(baseline),
        current_recall=float(recall),
        performance_alert=bool(baseline - recall >= 0.10),
    )

    def dataset(frame):
        with_band = frame[FEATURES].assign(wear_band=wear_band(frame))
        return Dataset.from_pandas(
            with_band,
            data_definition=DataDefinition(
                numerical_columns=NUM, categorical_columns=["Type", "wear_band"]
            ),
        )

    report = Report([DataDriftPreset()]).run(current_data=dataset(cur), reference_data=dataset(ref))
    report.save_html(str(OUT / f"drift-{scenario}.html"))
    (OUT / f"drift-{scenario}.json").write_text(json.dumps(result, indent=2))
    print(json.dumps(result))
    return result
