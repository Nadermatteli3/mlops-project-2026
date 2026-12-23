"""Publishable PR report with an inline precision-recall curve as a Mermaid chart."""

import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import precision_recall_curve

from smartmaintain.data import FEATURES, OUT, TARGET


def main():
    test = pd.read_csv(OUT / "test.csv")
    rows = json.loads((OUT / "metrics.json").read_text())
    lines = [
        "## SmartMaintain",
        "",
        "| Modèle | F1 | Rappel | Faux positifs |",
        "|---|---:|---:|---:|",
    ]
    for row in rows:
        lines.append(f"| {row['model']} | {row['f1']:.3f} | {row['recall']:.3f} | {row['fp']} |")
    for row in rows:
        name = row["model"]
        scores = joblib.load(OUT / f"{name}.joblib").predict_proba(test[FEATURES])[:, 1]
        precision, recall, _ = precision_recall_curve(test[TARGET], scores)
        grid = np.linspace(0, 1, 11)
        points = [max(precision[recall >= r]) for r in grid]
        lines += [
            "",
            f"**{name}** — courbe précision-rappel interpolée.",
            "",
            "```mermaid",
            "xychart-beta",
            '    x-axis "Rappel (%)" [0,10,20,30,40,50,60,70,80,90,100]',
            '    y-axis "Précision (%)" 0 --> 100',
            "    line [" + ",".join(str(round(p * 100)) for p in points) + "]",
            "```",
        ]
    Path("build/cml.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()
