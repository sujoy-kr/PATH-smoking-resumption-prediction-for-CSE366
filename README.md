# An Explainable Interval-Censored Survival Model for Predicting Smoking Relapse, Cessation and Initiation in U.S. Adults

Department of Computer Science and Engineering, East West University, Dhaka, Bangladesh  
CSE366 (Artificial Intelligence) project

This repository holds the code, the fitted model and the aggregate results of the
paper, with **Reclaim**, a Python/Streamlit research application that estimates, for **any adult**, the
chance of the next smoking transition, using the Population Assessment of Tobacco and
Health (PATH) Study adult files, waves 1–8:

| Your situation                                          | Chance estimated          |
| ------------------------------------------------------- | ------------------------- |
| Quit smoking (100+ lifetime cigarettes, now not at all) | returning to smoking      |
| Smoke every day or some days                            | stopping smoking          |
| Fewer than 100 lifetime cigarettes                      | becoming a regular smoker |

Each situation has its **own model** (interval-censored survival model with 100 bootstrap refits, plain JSON in
`artifacts/v1/model.json`, no pickle). Protocol and held-out results:
[docs/study_protocol.md](docs/study_protocol.md); limits:
[docs/known_limitations.md](docs/known_limitations.md). Model comparison, temporal
validation, attrition, figures: [docs/paper_results.md](docs/paper_results.md).

## Run the app

Python 3.13 (tested 3.13.5):

```bash
python3.13 -m venv .venv
.venv/bin/python -m pip install -r requirements-app.txt
.venv/bin/python run_app.py            # Windows: .venv\Scripts\python.exe run_app.py
```

Open http://127.0.0.1:8501. The launcher first checks the model hashes, numpy/pandas
versions and ten fictional regression profiles. No raw data, GPU, API key or
scikit-learn is needed to run the app. Tests/training: `pip install -r requirements-test.txt`,
then `python -m pytest -q -p no:cacheprovider`.

## What the app shows

- Four profile questions route you to the right model; the question list adapts
  (for example, last-cigarette time only for former smokers; cigarettes per day and
  time to first cigarette only for current smokers).
- Cumulative probability at every horizon that beat a no-input baseline on validation
  (12, 18, 24, 36, 48 and 60 months), each with a **95% uncertainty range** from 100
  bootstrap refits of the model (shaded band on the chart).
- A relative level, exact Shapley contributing factors (by input group) and a held-out
  evidence panel with ROC-AUC, Brier score and the observed-risk range.
- No result only when: under 18 (adult data only), a profile that can't be routed,
  contradictory answers, or too few answers. Nothing is forced through the wrong model.

## Headline results (held-out, 36 months)

| Model                              | ROC-AUC | Mean estimate | Observed-risk range |
| ---------------------------------- | ------- | ------------- | ------------------- |
| Former → return                    | 0.840   | 23.8%         | 19.4–23.3%          |
| Current → stopping                 | 0.760   | 27.8%         | 19.0–26.2%          |
| Never-established → regular smoker | 0.797   | 7.1%          | 6.3–7.6%            |

For former and current smokers the mean estimate at the longer horizons is still
slightly above the observed-risk range (rankings are more reliable than exact
percentages). Personal confidence, exact timing and clinical use are **not**
validated. Months are approximate (wave midpoints).

## Data

The study uses the adult files of Waves 1–8 of the
[PATH Study Public-Use Files (ICPSR 36498)](https://doi.org/10.3886/ICPSR36498).
They are not included here: download them from ICPSR under its terms of use, in
tab-delimited format, and place them as follows.

```text
PATH/DS1001/36498-1001-Data.tsv     # Wave 1
PATH/DS2001/36498-2001-Data.tsv     # Wave 2
...
PATH/DS8001/36498-8001-Data.tsv     # Wave 8
```

## Reproduce the study (needs the data above)

```bash
.venv/bin/python -m pip install -r requirements-test.txt
.venv/bin/python scripts/train.py           # writes data/, artifacts/, reports/
.venv/bin/python scripts/verify_study.py --rebuild-cohort
.venv/bin/python scripts/refit.py           # refit with the recorded inputs (overwrites v1)
```

The script refuses to overwrite existing outputs: move `data/processed/v1`,
`artifacts/v1` and `reports/v1` aside first.

The paper's model comparison, temporal validation, attrition analysis and figures
are produced by the scripts in [scripts/paper/](scripts/paper/README.md).

## Repository map

| Path                                                             | Purpose                                                        | In Git |
| ---------------------------------------------------------------- | -------------------------------------------------------------- | ------ |
| `app/`, `run_app.py`                                             | Streamlit UI and checked launcher                              | Yes    |
| `src/path_project/survival.py`, `study.py`                       | Survival model, metrics, runtime loader, explanations          | Yes    |
| `src/path_project/study_training.py`, `cohort.py`, `features.py` | Reading PATH files, cohorts, split, fitting, evaluation        | Yes    |
| `src/path_project/assessment.py`, `inputs.py`                    | App answer encoding and suppression rules                      | Yes    |
| `configs/`                                                       | Study settings, input wording, PATH variable mapping           | Yes    |
| `artifacts/v1/model.json`                                        | Fitted model (JSON, no participant rows)                       | Yes    |
| `reports/v1/`                                                    | Aggregate results, manifest, verification                      | Yes    |
| `docs/`                                                          | Protocol, limitations, result tables                           | Yes    |
| `scripts/paper/`, `reports/paper/`                               | Experiments for the paper and their results                    | Yes    |
| `tests/`                                                         | Model, app and handoff tests                                   | Yes    |
| `PATH/`, `data/`, `.venv/`, `releases/`                          | Raw survey data, processed cohort, environment, local archives | **No** |

`.gitignore` excludes tabular data and every binary model format;
the only model included is the JSON file above. Answers stay in session memory;
there is no external prediction API.
