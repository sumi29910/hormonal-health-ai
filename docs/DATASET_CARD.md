# Dataset Card — Hormonal Health Longitudinal Benchmark

## Summary

A per-subject, per-day multimodal table combining cycle/hormone data, wearable signals,
and self-reported symptoms — the "standardized multimodal dataset" called for in challenge
layer 01. Shipped as **synthetic data** for out-of-the-box reproducibility; the schema
below is the contract the rest of the pipeline (`src/`) depends on, so real data can be
substituted directly.

## Provenance

| Source | Status | Notes |
|---|---|---|
| `data/generate_synthetic_data.py` | **Default, active** | Procedurally generated from simplified physiological heuristics (cycle-phase hormone curves, age-conditioned menopause staging, noise-perturbed wearable/symptom signals). Not real patient data. |
| [mcPHASES (PhysioNet)](https://physionet.org/content/mcphases) | Recommended real-data target | Fitbit, continuous glucose, hormone measurements, menstrual-cycle data, sleep, symptoms. Requires PhysioNet credentialing/DUA for restricted components. |
| [NHANES (CDC)](https://wwwn.cdc.gov/nchs/nhanes) | Recommended real-data target | Public-use reproductive health, thyroid hormone labs, nutrition, demographics. No credentialing required for public-use files. |

To use real data: produce a CSV with the columns in the schema below (one row per
subject-day) and point `src/data_pipeline.load_dataset()` at it instead of
`data/processed/hormonal_health_dataset.csv`.

## Schema (one row = one subject-day)

| Column | Type | Description |
|---|---|---|
| `subject_id` | string | Pseudonymous subject identifier |
| `day` | int | Day index within the subject's recorded history (0-indexed) |
| `age` | float | Age in years |
| `bmi` | float | Body mass index |
| `menopause_stage` | categorical | `pre` / `peri` / `post` (prediction target, Task 1) |
| `cycle_day` | int | Day within current menstrual cycle |
| `cycle_length` | int | Subject's typical cycle length in days |
| `estradiol_pg_ml` | float | Estradiol (pg/mL) (prediction target, Task 2) |
| `progesterone_ng_ml` | float | Progesterone (ng/mL) |
| `fsh_miu_ml` | float | Follicle-stimulating hormone (mIU/mL) |
| `lh_miu_ml` | float | Luteinizing hormone (mIU/mL) |
| `tsh_miu_l` | float | Thyroid-stimulating hormone (mIU/L) |
| `resting_hr_bpm` | float | Resting heart rate (wearable) |
| `sleep_hours` | float | Sleep duration (wearable) |
| `steps` | int | Daily step count (wearable) |
| `hrv_ms` | float | Heart-rate variability, ms (wearable) |
| `hot_flash_severity` | float | Self-reported/derived hot-flash load, 0-10ish scale |
| `symptom_fatigue` | float | Self-reported fatigue severity, 0-10 |
| `symptom_migraine` | float | Self-reported migraine/headache severity, 0-10 |
| `symptom_brain_fog` | float | Self-reported brain fog severity, 0-10 |
| `symptom_mood` | float | Self-reported mood score, 0-10 (higher = better) |

## Benchmark split

See [`BENCHMARK_METHODOLOGY.md`](BENCHMARK_METHODOLOGY.md) — split is **subject-level**
(70/15/15) to prevent leakage between correlated days from the same person.

## Known limitations

- Synthetic generator uses simplified sinusoidal/gaussian hormone curves; it captures
  broad phase relationships (e.g., ovulatory estradiol peak, luteal progesterone rise,
  perimenopausal irregularity) but not individual clinical variation, comorbidities, or
  medication effects (e.g., hormonal contraception, HRT).
- No missingness/measurement-noise model beyond simple Gaussian perturbation — real
  wearable and lab data will have substantially more missingness and device-specific bias.
- Not stratified by race, ethnicity, socioeconomic status, or geography — real-data
  integration should audit for representativeness given known disparities in women's
  health research.

## License

Suggested: **CC-BY-4.0** for the dataset/benchmark artifacts, **MIT** for code — see
`README.md`. Confirm licensing terms of any real dataset you substitute in (NHANES is
public domain; PhysioNet-hosted sets carry their own data use agreements).
