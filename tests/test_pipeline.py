"""
Basic sanity tests for the data + feature pipeline.

Run with: pytest
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from data.generate_synthetic_data import generate  # noqa: E402
from src.data_pipeline import REQUIRED_COLUMNS, make_benchmark_split  # noqa: E402
from src.features import build_feature_matrix, feature_columns  # noqa: E402


@pytest.fixture(scope="module")
def synthetic_df():
    return generate()


def test_generate_has_required_columns(synthetic_df):
    missing = set(REQUIRED_COLUMNS) - set(synthetic_df.columns)
    assert not missing, f"Missing columns: {missing}"


def test_generate_no_nulls_in_key_columns(synthetic_df):
    key_cols = ["subject_id", "menopause_stage", "estradiol_pg_ml"]
    assert synthetic_df[key_cols].isnull().sum().sum() == 0


def test_menopause_stage_values(synthetic_df):
    assert set(synthetic_df["menopause_stage"].unique()) <= {"pre", "peri", "post"}


def test_benchmark_split_no_subject_overlap(tmp_path, synthetic_df):
    splits = make_benchmark_split(synthetic_df, tmp_path)
    train_ids = set(splits["train"]["subject_id"])
    val_ids = set(splits["val"]["subject_id"])
    test_ids = set(splits["test"]["subject_id"])

    assert not (train_ids & val_ids)
    assert not (train_ids & test_ids)
    assert not (val_ids & test_ids)


def test_benchmark_split_covers_all_subjects(tmp_path, synthetic_df):
    splits = make_benchmark_split(synthetic_df, tmp_path)
    all_ids = set(synthetic_df["subject_id"])
    covered = (
        set(splits["train"]["subject_id"])
        | set(splits["val"]["subject_id"])
        | set(splits["test"]["subject_id"])
    )
    assert all_ids == covered


def test_feature_matrix_shape(synthetic_df):
    X, feat_df = build_feature_matrix(synthetic_df.head(200))
    assert list(X.columns) == feature_columns()
    assert len(X) == 200
    assert X.isnull().sum().sum() == 0
