"""
Synthetic multimodal longitudinal dataset generator for women's hormonal health.

This mimics the SCHEMA and rough statistical shape of the datasets recommended in the
challenge brief:
  - mcPHASES (PhysioNet): wearables (Fitbit), continuous glucose, hormone measurements,
    menstrual-cycle data, sleep, symptoms.
  - NHANES (CDC): reproductive health, thyroid hormones, labs, nutrition, demographics.

It exists so the rest of the pipeline (features, model, benchmark, app) is runnable
end-to-end without network access. Swap this file's output for real data by producing a
CSV with the same columns -- see docs/DATASET_CARD.md for the full column contract.

IMPORTANT: This data is synthetic. It is generated from simplified physiological
heuristics for demonstration purposes only and must never be used for real health
decisions.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

# Ensure repo root is importable when this script is run directly (e.g. `python
# data/generate_synthetic_data.py`) rather than as a module.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

RNG_SEED = 42
N_SUBJECTS = 300
DAYS_PER_SUBJECT = 90  # ~3 menstrual cycles / a rolling window for peri/post subjects

OUT_DIR = Path(__file__).resolve().parent / "processed"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def _menopause_stage_for_age(age: float, rng: np.random.Generator) -> str:
    """Rough age-conditioned stage assignment with realistic overlap/noise."""
    if age < 40:
        probs = [0.94, 0.05, 0.01]
    elif age < 45:
        probs = [0.75, 0.20, 0.05]
    elif age < 50:
        probs = [0.40, 0.45, 0.15]
    elif age < 55:
        probs = [0.10, 0.40, 0.50]
    else:
        probs = [0.02, 0.13, 0.85]
    return rng.choice(["pre", "peri", "post"], p=probs)


def _cycle_hormone_curve(cycle_day: int, cycle_length: int, stage: str, rng: np.random.Generator):
    """Simplified estradiol/progesterone/FSH/LH curves across a cycle, stage-dependent."""
    phase_frac = (cycle_day % cycle_length) / cycle_length

    if stage == "post":
        # Flat, low estradiol/progesterone; elevated FSH/LH; no real "cycle"
        estradiol = rng.normal(15, 4)
        progesterone = rng.normal(0.3, 0.1)
        fsh = rng.normal(65, 12)
        lh = rng.normal(40, 10)
    else:
        # Follicular rise -> ovulatory peak -> luteal plateau -> decline
        estradiol = 40 + 180 * np.exp(-((phase_frac - 0.47) ** 2) / (2 * 0.05 ** 2))
        progesterone = 15 * np.exp(-((phase_frac - 0.75) ** 2) / (2 * 0.12 ** 2))
        fsh = 6 + 4 * np.exp(-((phase_frac - 0.02) ** 2) / (2 * 0.03 ** 2))
        lh = 5 + 25 * np.exp(-((phase_frac - 0.48) ** 2) / (2 * 0.02 ** 2))

        if stage == "peri":
            # Add irregularity / hormonal noise typical of perimenopause
            estradiol *= rng.uniform(0.5, 1.6)
            progesterone *= rng.uniform(0.3, 1.3)
            fsh += rng.normal(15, 6)
            lh += rng.normal(4, 3)

        estradiol += rng.normal(0, 8)
        progesterone += rng.normal(0, 0.8)
        fsh += rng.normal(0, 1.5)
        lh += rng.normal(0, 2)

    return (
        max(estradiol, 1.0),
        max(progesterone, 0.05),
        max(fsh, 1.0),
        max(lh, 0.5),
    )


def generate() -> pd.DataFrame:
    rng = np.random.default_rng(RNG_SEED)
    rows = []

    for subj_idx in range(N_SUBJECTS):
        subject_id = f"S{subj_idx:04d}"
        age = float(np.clip(rng.normal(43, 7), 25, 62))
        bmi = float(np.clip(rng.normal(26, 4.5), 17, 45))
        stage = _menopause_stage_for_age(age, rng)
        cycle_length = int(np.clip(rng.normal(28, 4), 21, 40))
        baseline_hr = rng.normal(65, 6)
        baseline_sleep = rng.normal(7.0, 0.8)
        thyroid_tsh = float(np.clip(rng.normal(2.0, 1.1), 0.3, 8.0))

        for day in range(DAYS_PER_SUBJECT):
            cycle_day = day % cycle_length
            estradiol, progesterone, fsh, lh = _cycle_hormone_curve(cycle_day, cycle_length, stage, rng)

            # Wearable signals, mildly correlated with hormone phase + stage
            hot_flash_load = 0.0
            if stage in ("peri", "post"):
                hot_flash_load = max(0.0, rng.normal(2.0 if stage == "peri" else 1.2, 1.5))

            sleep_hours = max(3.0, baseline_sleep - 0.4 * hot_flash_load + rng.normal(0, 0.6))
            resting_hr = max(45.0, baseline_hr + 0.8 * hot_flash_load + rng.normal(0, 3))
            steps = max(500, rng.normal(7000 - 150 * hot_flash_load, 1800))
            hrv = max(10.0, rng.normal(55 - 2 * hot_flash_load, 9))

            # Symptom self-report (0-10 severity scale), influenced by hormone swings + stage
            fatigue = np.clip(rng.normal(3 + 0.6 * hot_flash_load + (progesterone < 1) * 1.0, 1.5), 0, 10)
            migraine = np.clip(rng.normal(1.5 + (abs(estradiol - 60) / 40 if stage != "post" else 0.5), 1.3), 0, 10)
            brain_fog = np.clip(rng.normal(2.5 + 0.5 * hot_flash_load, 1.6), 0, 10)
            mood_score = np.clip(rng.normal(6 - 0.4 * hot_flash_load - 0.3 * fatigue / 3, 1.4), 0, 10)

            rows.append(
                {
                    "subject_id": subject_id,
                    "day": day,
                    "age": round(age, 1),
                    "bmi": round(bmi, 1),
                    "menopause_stage": stage,
                    "cycle_day": cycle_day,
                    "cycle_length": cycle_length,
                    "estradiol_pg_ml": round(estradiol, 2),
                    "progesterone_ng_ml": round(progesterone, 2),
                    "fsh_miu_ml": round(fsh, 2),
                    "lh_miu_ml": round(lh, 2),
                    "tsh_miu_l": round(thyroid_tsh + rng.normal(0, 0.1), 2),
                    "resting_hr_bpm": round(resting_hr, 1),
                    "sleep_hours": round(sleep_hours, 2),
                    "steps": int(steps),
                    "hrv_ms": round(hrv, 1),
                    "hot_flash_severity": round(hot_flash_load, 2),
                    "symptom_fatigue": round(fatigue, 1),
                    "symptom_migraine": round(migraine, 1),
                    "symptom_brain_fog": round(brain_fog, 1),
                    "symptom_mood": round(mood_score, 1),
                }
            )

    df = pd.DataFrame(rows)
    return df


def main():
    df = generate()
    out_path = OUT_DIR / "hormonal_health_dataset.csv"
    df.to_csv(out_path, index=False)
    print(f"Wrote {len(df):,} rows for {df['subject_id'].nunique()} subjects -> {out_path}")

    # Build the benchmark split right away (subject-level, documented in BENCHMARK_METHODOLOGY.md)
    from src.data_pipeline import make_benchmark_split  # local import to avoid circularity at module load

    make_benchmark_split(df, OUT_DIR)


if __name__ == "__main__":
    main()
