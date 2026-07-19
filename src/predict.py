"""
Inference utility used by the Streamlit app.

Loads the two saved model bundles and exposes a single `predict_from_entry` function that
takes one journal entry (dict) + short recent history (DataFrame) and returns model
outputs plus plain-language, non-diagnostic context.
"""

from __future__ import annotations

from pathlib import Path

import joblib
import pandas as pd

from src.features import build_feature_matrix

MODELS_DIR = Path(__file__).resolve().parent.parent / "models"


class HormoneInsightModel:
    def __init__(self):
        clf_path = MODELS_DIR / "menopause_stage_classifier.joblib"
        reg_path = MODELS_DIR / "estradiol_regressor.joblib"
        if not clf_path.exists() or not reg_path.exists():
            raise FileNotFoundError(
                "Model artifacts not found. Run `python -m src.model` first to train and "
                "save the models."
            )
        clf_bundle = joblib.load(clf_path)
        reg_bundle = joblib.load(reg_path)
        self.clf = clf_bundle["pipeline"]
        self.reg = reg_bundle["pipeline"]

    def predict(self, history_df: pd.DataFrame) -> dict:
        """history_df: recent rows (>=1) for a single subject, matching the dataset schema,
        sorted by day ascending. Uses the most recent row's engineered features (which
        include rolling windows computed across the provided history)."""
        X, feat_df = build_feature_matrix(history_df)
        latest_X = X.iloc[[-1]]

        stage_pred = self.clf.predict(latest_X)[0]
        stage_proba = dict(zip(self.clf.classes_, self.clf.predict_proba(latest_X)[0]))
        estradiol_pred = float(self.reg.predict(latest_X)[0])

        return {
            "menopause_stage_estimate": stage_pred,
            "menopause_stage_confidence": {k: round(float(v), 3) for k, v in stage_proba.items()},
            "estradiol_estimate_pg_ml": round(estradiol_pred, 1),
        }
