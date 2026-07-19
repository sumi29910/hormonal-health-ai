"""
Training entrypoint: `python -m src.model`

Trains two focused, reproducible models (per challenge layer 02 - AI Model Infrastructure):
  1. Menopause-stage classifier (pre / peri / post) — RandomForestClassifier
  2. Estradiol-level regressor (pg/mL)              — GradientBoostingRegressor

Both are intentionally simple, interpretable model classes rather than large opaque
architectures, in line with the brief's emphasis on reproducibility and explainability.
"""

from __future__ import annotations

from pathlib import Path

import joblib
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor, RandomForestClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline

from src.data_pipeline import load_splits
from src.features import build_feature_matrix, feature_columns

PROCESSED_DIR = Path(__file__).resolve().parent.parent / "data" / "processed"
MODELS_DIR = Path(__file__).resolve().parent.parent / "models"
MODELS_DIR.mkdir(exist_ok=True)

CLASSIFIER_PATH = MODELS_DIR / "menopause_stage_classifier.joblib"
REGRESSOR_PATH = MODELS_DIR / "estradiol_regressor.joblib"


def build_classifier() -> Pipeline:
    return Pipeline(
        steps=[
            ("scaler", StandardScaler()),
            (
                "clf",
                RandomForestClassifier(
                    n_estimators=300,
                    max_depth=8,
                    min_samples_leaf=5,
                    random_state=13,
                    class_weight="balanced",
                ),
            ),
        ]
    )


def build_regressor() -> Pipeline:
    return Pipeline(
        steps=[
            ("scaler", StandardScaler()),
            (
                "reg",
                GradientBoostingRegressor(
                    n_estimators=250,
                    max_depth=3,
                    learning_rate=0.05,
                    random_state=13,
                ),
            ),
        ]
    )


def train():
    train_df, val_df, _ = load_splits(PROCESSED_DIR)

    X_train, feat_train = build_feature_matrix(train_df)
    X_val, feat_val = build_feature_matrix(val_df)

    # --- Task 1: menopause-stage classification ---
    y_train_stage = feat_train["menopause_stage"]
    y_val_stage = feat_val["menopause_stage"]

    clf = build_classifier()
    clf.fit(X_train, y_train_stage)
    val_acc = clf.score(X_val, y_val_stage)
    print(f"[classifier] validation accuracy: {val_acc:.3f}")
    joblib.dump({"pipeline": clf, "feature_columns": feature_columns()}, CLASSIFIER_PATH)
    print(f"[classifier] saved -> {CLASSIFIER_PATH}")

    # --- Task 2: estradiol-level regression ---
    y_train_e2 = feat_train["estradiol_pg_ml"]
    y_val_e2 = feat_val["estradiol_pg_ml"]

    reg = build_regressor()
    reg.fit(X_train, y_train_e2)
    val_r2 = reg.score(X_val, y_val_e2)
    print(f"[regressor] validation R^2: {val_r2:.3f}")
    joblib.dump({"pipeline": reg, "feature_columns": feature_columns()}, REGRESSOR_PATH)
    print(f"[regressor] saved -> {REGRESSOR_PATH}")

    # --- Explainability report (permutation importance on validation set) ---
    from src.explain import save_feature_importance

    save_feature_importance(clf, X_val, y_val_stage, task_name="menopause_stage_classifier")
    save_feature_importance(reg, X_val, y_val_e2, task_name="estradiol_regressor")


if __name__ == "__main__":
    train()
