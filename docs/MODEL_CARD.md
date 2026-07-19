# Model Card

## Models

| Model | Type | Target | File |
|---|---|---|---|
| Menopause-stage classifier | `RandomForestClassifier` (scikit-learn), `StandardScaler` pipeline | `menopause_stage` (pre/peri/post) | `models/menopause_stage_classifier.joblib` |
| Estradiol regressor | `GradientBoostingRegressor` (scikit-learn), `StandardScaler` pipeline | `estradiol_pg_ml` | `models/estradiol_regressor.joblib` |

## Intended use

- **Research and prototyping** on wearable/symptom-driven hormonal-state estimation.
- Powering the demo journaling app's "Insights" tab as a non-diagnostic, illustrative
  estimate.
- A reproducible baseline that future teams can swap in stronger architectures against,
  using the same benchmark split and metrics.

## Out-of-scope / not intended for

- Clinical diagnosis, treatment decisions, or any individual medical use.
- Deployment on real user data without IRB/ethics review, informed consent, and
  appropriate clinical validation.
- Use as the sole basis for any health-related decision.

## Training data

Synthetic by default (see `docs/DATASET_CARD.md`). Model behavior, calibration, and
reported metrics reflect the synthetic generator's simplifying assumptions and will not
transfer directly to real physiology without retraining on real, consented data.

## Explainability

Permutation feature importance is computed on the validation split for both models
(`src/explain.py`) and saved to `reports/feature_importance_*.csv`. This was chosen over
model-specific methods (e.g., SHAP) to keep the dependency footprint small while staying
model-agnostic — swapping either model class doesn't break the explainability step.

## Evaluation

See `docs/BENCHMARK_METHODOLOGY.md` and the generated `reports/benchmark_report.md`
(created by running `python -m src.benchmark`).

## Limitations & fairness considerations

- No demographic fairness auditing has been performed; the synthetic generator does not
  model race, ethnicity, or socioeconomic status at all, so any disparity analysis would
  need to happen after integrating real, appropriately diverse data.
- Hormone lab values used as regression targets are themselves synthetic approximations,
  not clinically validated ground truth.
- Class imbalance (fewer `post`-stage subjects at younger synthetic ages) is only
  partially addressed via `class_weight="balanced"`; monitor macro-F1, not just accuracy.

## Responsible design

- The app and docs consistently label outputs as "estimates," not diagnoses.
- Confidence/probability breakdowns are always shown alongside point predictions in the
  app, rather than a single bare number.
