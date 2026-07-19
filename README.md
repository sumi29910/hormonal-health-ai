# Foundation AI Infrastructure for Women's Hormonal Health

**Hack-Nation Challenge 05** — Building the AI Infrastructure for the Next Generation of Women's Health

> This repository is a hackathon-scope prototype. It is a research/engineering scaffold, **not a
> medical device**, and makes **no diagnostic claims**. All predictions are for research and
> demonstration purposes only.

## What this project delivers

This repo intentionally touches all three layers described in the challenge brief, at a
reusable, documented, "future researchers can build on this" level of quality:

| Layer | What's here |
|---|---|
| **01 — Data & Benchmark Infrastructure** | A standardized, versioned, multimodal longitudinal schema (hormones + wearables + symptoms + cycle data) with a subject-level train/val/test benchmark split and documented methodology. Ships with a synthetic data generator so the pipeline runs out-of-the-box, and is designed to be a drop-in replacement target for real data (NHANES, mcPHASES/PhysioNet). |
| **02 — AI Model Infrastructure** | A reproducible training pipeline for two focused tasks: (a) menopause-stage classification and (b) estradiol-level regression, with explainability (permutation feature importance) and a saved, reloadable model artifact. |
| **03 — Application Infrastructure** | A Streamlit app with a custom "Cycle Wheel" visual identity (see `app/theme.py`): an Overview dashboard (streak, weekly stats, symptom-frequency chart), an expanded daily check-in (cycle, wearables, basal body temperature, cervical mucus, symptom tags, medications, exercise, notes), interactive trends (line chart + calendar heatmap + BBT chart), a cycle/ovulation forecast, an auto-generated plain-language pattern note, CSV export, and personalized, model-backed hormone-state insights (with visible confidence + disclaimers, not diagnosis). |

## Why synthetic data by default

This environment doesn't have live internet access, so the repo ships with a **synthetic data
generator** (`data/generate_synthetic_data.py`) that reproduces the *schema and statistical
shape* described in the brief's recommended sources:

- **mcPHASES (PhysioNet)** — Fitbit/wearables, continuous glucose, hormone measurements,
  menstrual-cycle data, sleep, symptoms.
- **NHANES (CDC)** — reproductive health, thyroid hormones, labs, nutrition, demographics.

Swapping in real data is a one-file change — see [`docs/DATASET_CARD.md`](docs/DATASET_CARD.md)
for the exact column contract the rest of the pipeline expects.

## Quickstart

```bash
# 1. Create environment
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# 2. Generate the synthetic benchmark dataset (swap for real data later, see docs/DATASET_CARD.md)
python data/generate_synthetic_data.py

# 3. Train the models (menopause-stage classifier + estradiol regressor)
python -m src.model

# 4. Run the benchmark / evaluation report
python -m src.benchmark

# 5. Launch the application (digital hormone journal + insights dashboard)
streamlit run app/streamlit_app.py
```

After step 2 you'll have:
- `data/processed/hormonal_health_dataset.csv` — full longitudinal dataset
- `data/processed/train.csv`, `val.csv`, `test.csv` — subject-level benchmark split

After step 3 you'll have:
- `models/menopause_stage_classifier.joblib`
- `models/estradiol_regressor.joblib`
- `reports/feature_importance.csv`

After step 4 you'll have:
- `reports/benchmark_report.md` — accuracy/F1/RMSE against the held-out test split

## Repository layout

```
hormonal-health-ai/
├── data/
│   ├── generate_synthetic_data.py   # synthetic multimodal longitudinal dataset generator
│   ├── raw/                          # drop real source files here (see DATASET_CARD.md)
│   └── processed/                    # generated dataset + benchmark splits
├── src/
│   ├── data_pipeline.py              # load/clean/merge/split logic (subject-level, no leakage)
│   ├── features.py                   # feature engineering (cycle phase, rolling signals, etc.)
│   ├── model.py                      # training entrypoint for both prediction tasks
│   ├── explain.py                    # permutation feature importance / explainability
│   ├── benchmark.py                  # evaluation harness -> reports/benchmark_report.md
│   └── predict.py                    # inference utility used by the app
├── app/
│   ├── streamlit_app.py               # digital hormone journal + insights dashboard
│   └── theme.py                       # visual identity: palette, CSS, cycle-wheel SVG
├── docs/
│   ├── DATASET_CARD.md               # schema, provenance, licensing, how to plug in real data
│   ├── BENCHMARK_METHODOLOGY.md      # split methodology, metrics, task definitions
│   └── MODEL_CARD.md                 # model details, intended use, limitations
├── tests/
│   └── test_pipeline.py              # sanity tests for the data + feature pipeline
├── models/                           # saved model artifacts (generated)
├── reports/                          # generated benchmark + explainability reports
└── requirements.txt
```

## Open Science

Everything here — dataset schema, benchmark split, model code, and app — is intended to be
published under an open license (MIT for code; suggest CC-BY for any derived dataset) so future
teams can reproduce, extend, or swap in real clinical data without re-deriving this
infrastructure from scratch.

## Responsible use notes

- No unsupported medical or diagnostic claims are made anywhere in the code, UI copy, or docs.
- The app clearly labels model outputs as *research estimates*, not diagnoses, and encourages
  users to discuss results with a clinician.
- Synthetic data is clearly labeled as synthetic everywhere it appears (filenames, dataset card,
  in-app banner).
