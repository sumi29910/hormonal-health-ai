"""
Feature engineering shared by training and inference.

Kept deliberately simple and explainable (per the challenge's emphasis on explainability
and reproducibility over raw model size): cycle phase encoding + short rolling windows of
wearable/symptom signals per subject.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

BASE_NUMERIC_FEATURES = [
    "age", "bmi", "cycle_day_frac",
    "resting_hr_bpm", "sleep_hours", "steps", "hrv_ms",
    "hot_flash_severity",
    "symptom_fatigue", "symptom_migraine", "symptom_brain_fog", "symptom_mood",
    "tsh_miu_l",
]

ROLLING_FEATURES = [
    "resting_hr_bpm", "sleep_hours", "hrv_ms", "hot_flash_severity",
    "symptom_fatigue", "symptom_brain_fog",
]

ROLLING_WINDOW = 7


def add_engineered_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["cycle_day_frac"] = df["cycle_day"] / df["cycle_length"].clip(lower=1)
    df["cycle_phase_sin"] = np.sin(2 * np.pi * df["cycle_day_frac"])
    df["cycle_phase_cos"] = np.cos(2 * np.pi * df["cycle_day_frac"])

    df = df.sort_values(["subject_id", "day"])
    for col in ROLLING_FEATURES:
        roll_col = f"{col}_roll7"
        df[roll_col] = (
            df.groupby("subject_id")[col]
            .transform(lambda s: s.rolling(ROLLING_WINDOW, min_periods=1).mean())
        )
    return df.reset_index(drop=True)


def feature_columns() -> list[str]:
    rolling_cols = [f"{c}_roll7" for c in ROLLING_FEATURES]
    return BASE_NUMERIC_FEATURES + ["cycle_phase_sin", "cycle_phase_cos"] + rolling_cols


def build_feature_matrix(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Returns (X, df_with_features) so callers can still access ids/labels/etc."""
    df_feat = add_engineered_features(df)
    cols = feature_columns()
    X = df_feat[cols].copy()
    return X, df_feat
