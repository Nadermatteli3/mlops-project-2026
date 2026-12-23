"""Verified ingestion of the UCI release and stratified holdout."""

import hashlib
from io import BytesIO
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile

import pandas as pd
from sklearn.model_selection import train_test_split

RAW = Path("data/ai4i2020.csv")
URL = "https://archive.ics.uci.edu/static/public/601/ai4i+2020+predictive+maintenance+dataset.zip"
DIGEST = "f0adaa9c5e25366c6df1cc2684479871"
NUM = [
    "Air temperature [K]",
    "Process temperature [K]",
    "Rotational speed [rpm]",
    "Torque [Nm]",
    "Tool wear [min]",
]
FEATURES = ["Type", *NUM]
TARGET = "Machine failure"
SEED = 42
OUT = Path("build")


def fetch() -> None:
    if RAW.exists():
        data = RAW.read_bytes()
    else:
        with urlopen(URL, timeout=60) as response, ZipFile(BytesIO(response.read())) as archive:
            data = archive.read(RAW.name)
    if hashlib.md5(data, usedforsecurity=False).hexdigest() != DIGEST:
        raise ValueError("CSV différent de la version DVC attendue.")
    RAW.parent.mkdir(exist_ok=True)
    if not RAW.exists():
        RAW.write_bytes(data)


def prepare() -> None:
    frame = pd.read_csv(RAW)[[*FEATURES, TARGET]]
    if (
        frame.isna().any().any()
        or set(frame[TARGET]) != {0, 1}
        or not frame.Type.isin(["L", "M", "H"]).all()
    ):
        raise ValueError("Schéma AI4I invalide")
    train, test = train_test_split(frame, stratify=frame[TARGET], test_size=0.2, random_state=SEED)
    OUT.mkdir(exist_ok=True)
    train.to_csv(OUT / "train.csv", index=False)
    test.to_csv(OUT / "test.csv", index=False)
