"""Repeatable training flow, callable locally or by a scheduled process worker."""

import subprocess
import sys

from prefect import flow, task

from smartmaintain.data import fetch
from smartmaintain.monitor import monitor
from smartmaintain.training import register


@task(retries=2, retry_delay_seconds=5)
def ingest():
    fetch()


@task(retries=1, retry_delay_seconds=5)
def reproduce():
    subprocess.run([sys.executable, "-m", "dvc", "repro"], check=True)


@task(retries=1)
def registry():
    return register()


@task(retries=1)
def observe(scenario):
    return monitor(scenario)


@flow(name="smartmaintain-training", log_prints=True)
def training_flow(scenario: str = "temperature"):
    ingest()
    reproduce()
    registry()
    return observe(scenario)


if __name__ == "__main__":
    training_flow()
