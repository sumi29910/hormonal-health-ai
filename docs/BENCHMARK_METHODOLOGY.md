# Benchmark Methodology

## Tasks

1. **Menopause-stage classification** — predict `menopause_stage` ∈ {pre, peri, post} from
   same-day wearable/symptom/demographic features (hormone lab values excluded from
   inputs, since the point is to estimate stage *without* requiring a blood draw).
2. **Estradiol-level regression** — predict `estradiol_pg_ml` from the same feature set,
   as a stand-in for "can we infer a hormone level from continuous, low-cost signals
   instead of an occasional lab test" (directly addressing the "dynamic biology, static
   care" gap named in the challenge brief).

Both tasks deliberately exclude the *other* hormone lab columns (`progesterone_ng_ml`,
`fsh_miu_ml`, `lh_miu_ml`) from the input features to avoid leaking near-duplicate
information about the target; only wearable signals, symptoms, demographics, and cycle
timing are used as predictors. See `src/features.py::feature_columns()` for the exact list.

## Split methodology

- **Unit of split: subject**, not row. All ~90 daily rows for a given `subject_id` are
  assigned to exactly one of train/val/test. Row-level random splitting would leak
  information (yesterday's and today's rows for the same person are highly correlated),
  inflating apparent performance.
- **Ratios:** 70% train / 15% validation / 15% test.
- **Stratification:** subjects are grouped by their `menopause_stage` label before
  splitting, so each split has a comparable stage distribution.
- **Seed:** fixed (`SPLIT_SEED = 7` in `src/data_pipeline.py`) for reproducibility.
- Regenerate the split at any time with `python data/generate_synthetic_data.py`, which
  calls `src.data_pipeline.make_benchmark_split` after generating the raw dataset.

## Metrics

| Task | Metrics | Rationale |
|---|---|---|
| Menopause-stage classification | Accuracy, macro-F1 | Macro-F1 matters because the `post` class is naturally imbalanced relative to `pre`/`peri`; accuracy alone would reward majority-class prediction. |
| Estradiol regression | MAE, RMSE, R² | MAE for an interpretable "average pg/mL off by" number; RMSE to penalize larger misses (clinically more meaningful); R² for overall variance explained. |

## Reproducing results

```bash
python data/generate_synthetic_data.py   # (re)build dataset + splits
python -m src.model                      # train both models, save to models/
python -m src.benchmark                  # evaluate on test split, write reports/benchmark_report.md
```

## Extending the benchmark

Future tasks that plug into the same split (documented as an intentional extension point):
- Ovulation-day prediction (regression/classification on `cycle_day` proximity to LH peak)
- Disease-risk prediction (e.g., PCOS/endometriosis flags) once real, appropriately
  consented clinical labels are integrated
- Multi-day-ahead forecasting instead of same-day inference, to test true predictive
  (not just descriptive) value
