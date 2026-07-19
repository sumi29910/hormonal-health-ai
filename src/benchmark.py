"""
Benchmark evaluation harness: `python -m src.benchmark`

Loads the saved models, scores them against the held-out TEST split (never touched during
training or model selection), and writes a transparent methodology + results report to
reports/benchmark_report.md. See docs/BENCHMARK_METHODOLOGY.md for the full write-up.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    mean_absolute_error,
    mean_squared_error,
    r2_score,
)

from src.data_pipeline import load_splits
from src.features import build_feature_matrix

PROCESSED_DIR = Path(__file__).resolve().parent.parent / "data" / "processed"
MODELS_DIR = Path(__file__).resolve().parent.parent / "models"
REPORTS_DIR = Path(__file__).resolve().parent.parent / "reports"
REPORTS_DIR.mkdir(exist_ok=True)


def evaluate():
    _, _, test_df = load_splits(PROCESSED_DIR)
    X_test, feat_test = build_feature_matrix(test_df)

    clf_bundle = joblib.load(MODELS_DIR / "menopause_stage_classifier.joblib")
    reg_bundle = joblib.load(MODELS_DIR / "estradiol_regressor.joblib")

    clf = clf_bundle["pipeline"]
    reg = reg_bundle["pipeline"]

    y_true_stage = feat_test["menopause_stage"]
    y_pred_stage = clf.predict(X_test)
    acc = accuracy_score(y_true_stage, y_pred_stage)
    f1_macro = f1_score(y_true_stage, y_pred_stage, average="macro")

    y_true_e2 = feat_test["estradiol_pg_ml"]
    y_pred_e2 = reg.predict(X_test)
    mae = mean_absolute_error(y_true_e2, y_pred_e2)
    rmse = float(np.sqrt(mean_squared_error(y_true_e2, y_pred_e2)))
    r2 = r2_score(y_true_e2, y_pred_e2)

    n_subjects = test_df["subject_id"].nunique()
    n_rows = len(test_df)

    report = f"""# Benchmark Report

Generated: {datetime.now(timezone.utc).isoformat()}Z

Held-out **test split**: {n_subjects} subjects, {n_rows:,} rows (never used in training or
model selection — see `docs/BENCHMARK_METHODOLOGY.md`).

## Task 1 — Menopause-stage classification (pre / peri / post)

| Metric | Value |
|---|---|
| Accuracy | {acc:.3f} |
| Macro F1 | {f1_macro:.3f} |

## Task 2 — Estradiol-level regression (pg/mL)

| Metric | Value |
|---|---|
| MAE | {mae:.2f} |
| RMSE | {rmse:.2f} |
| R^2 | {r2:.3f} |

## Notes

- Trained on synthetic data by default (see `docs/DATASET_CARD.md`) — treat absolute
  numbers as illustrative of the pipeline, not of real-world model performance.
- Re-run this report any time with `python -m src.benchmark` after retraining.
- Feature importance reports: `reports/feature_importance_menopause_stage_classifier.csv`,
  `reports/feature_importance_estradiol_regressor.csv`.
"""

    out_path = REPORTS_DIR / "benchmark_report.md"
    out_path.write_text(report)
    print(report)
    print(f"[benchmark] report written -> {out_path}")


if __name__ == "__main__":
    evaluate()
