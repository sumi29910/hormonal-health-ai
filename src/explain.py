"""
Explainability utilities.

Uses permutation importance (model-agnostic, works for both the classifier and the
regressor pipelines) so results are easy to reproduce without extra dependencies like
SHAP. Writes a CSV report per model to reports/.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
from sklearn.inspection import permutation_importance

REPORTS_DIR = Path(__file__).resolve().parent.parent / "reports"
REPORTS_DIR.mkdir(exist_ok=True)


def save_feature_importance(pipeline, X_val: pd.DataFrame, y_val, task_name: str, n_repeats: int = 10):
    result = permutation_importance(
        pipeline, X_val, y_val, n_repeats=n_repeats, random_state=13, n_jobs=-1
    )
    importance_df = (
        pd.DataFrame(
            {
                "feature": X_val.columns,
                "importance_mean": result.importances_mean,
                "importance_std": result.importances_std,
            }
        )
        .sort_values("importance_mean", ascending=False)
        .reset_index(drop=True)
    )
    out_path = REPORTS_DIR / f"feature_importance_{task_name}.csv"
    importance_df.to_csv(out_path, index=False)
    print(f"[explain] {task_name} feature importance -> {out_path}")
    return importance_df
