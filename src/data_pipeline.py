"""
Data loading + benchmark split logic.

The split is done at the SUBJECT level (not row level) to prevent leakage: rows from the
same subject's longitudinal history must never appear in both train and test, since
consecutive days from one person are highly correlated. See docs/BENCHMARK_METHODOLOGY.md.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

TRAIN_FRAC = 0.70
VAL_FRAC = 0.15
TEST_FRAC = 0.15
SPLIT_SEED = 7

REQUIRED_COLUMNS = [
    "subject_id", "day", "age", "bmi", "menopause_stage",
    "cycle_day", "cycle_length",
    "estradiol_pg_ml", "progesterone_ng_ml", "fsh_miu_ml", "lh_miu_ml", "tsh_miu_l",
    "resting_hr_bpm", "sleep_hours", "steps", "hrv_ms",
    "hot_flash_severity",
    "symptom_fatigue", "symptom_migraine", "symptom_brain_fog", "symptom_mood",
]


def load_dataset(path: str | Path) -> pd.DataFrame:
    df = pd.read_csv(path)
    missing = set(REQUIRED_COLUMNS) - set(df.columns)
    if missing:
        raise ValueError(
            f"Dataset at {path} is missing required columns: {sorted(missing)}. "
            "See docs/DATASET_CARD.md for the expected schema."
        )
    return df


def make_benchmark_split(df: pd.DataFrame, out_dir: str | Path) -> dict[str, pd.DataFrame]:
    """Subject-level stratified-ish split (stratified by menopause_stage at the subject level)."""
    out_dir = Path(out_dir)
    rng = np.random.default_rng(SPLIT_SEED)

    subject_stage = df.groupby("subject_id")["menopause_stage"].first()
    splits = {"train": [], "val": [], "test": []}

    for stage, subjects in subject_stage.groupby(subject_stage):
        ids = subjects.index.to_numpy().copy()
        rng.shuffle(ids)
        n = len(ids)
        n_train = int(round(n * TRAIN_FRAC))
        n_val = int(round(n * VAL_FRAC))
        splits["train"].extend(ids[:n_train])
        splits["val"].extend(ids[n_train:n_train + n_val])
        splits["test"].extend(ids[n_train + n_val:])

    result = {}
    for name, subj_ids in splits.items():
        subset = df[df["subject_id"].isin(subj_ids)].reset_index(drop=True)
        out_path = out_dir / f"{name}.csv"
        subset.to_csv(out_path, index=False)
        result[name] = subset
        print(f"{name}: {len(subj_ids)} subjects, {len(subset):,} rows -> {out_path}")

    return result


def load_splits(processed_dir: str | Path) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    processed_dir = Path(processed_dir)
    train = load_dataset(processed_dir / "train.csv")
    val = load_dataset(processed_dir / "val.csv")
    test = load_dataset(processed_dir / "test.csv")
    return train, val, test
