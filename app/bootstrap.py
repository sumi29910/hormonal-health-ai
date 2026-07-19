"""
First-run bootstrap for hosted deployments (e.g. Streamlit Community Cloud).

`.gitignore` deliberately excludes generated data and trained model files, since
committing large binaries is bad practice and they're fully reproducible from code.
That's fine for local development (`python data/generate_synthetic_data.py` +
`python -m src.model` before `streamlit run`), but a fresh cloud deployment only has
the repo's code — no generated dataset, no trained models yet.

This module checks for that on app startup and, if missing, runs the same pipeline the
README's Quickstart describes, once, automatically. After that it's a no-op — it just
checks that the files already exist.
"""

from __future__ import annotations

from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
PROCESSED_DIR = ROOT / "data" / "processed"
MODELS_DIR = ROOT / "models"

REQUIRED_SPLITS = ["train.csv", "val.csv", "test.csv"]
REQUIRED_MODELS = ["menopause_stage_classifier.joblib", "estradiol_regressor.joblib"]


def _splits_exist() -> bool:
    return all((PROCESSED_DIR / f).exists() for f in REQUIRED_SPLITS)


def _models_exist() -> bool:
    return all((MODELS_DIR / f).exists() for f in REQUIRED_MODELS)


def ensure_ready() -> None:
    """Generate the benchmark dataset and train the models if they aren't already
    present on disk. Safe to call on every app run — it's a cheap file-existence
    check once bootstrapped."""
    if _splits_exist() and _models_exist():
        return

    with st.spinner("Setting up the demo for the first time — generating data and training models (~30s)..."):
        if not _splits_exist():
            from data.generate_synthetic_data import generate
            from src.data_pipeline import make_benchmark_split

            df = generate()
            PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
            df.to_csv(PROCESSED_DIR / "hormonal_health_dataset.csv", index=False)
            make_benchmark_split(df, PROCESSED_DIR)

        if not _models_exist():
            from src.model import train

            train()
