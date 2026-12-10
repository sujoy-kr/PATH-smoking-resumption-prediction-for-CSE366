# Experiments for the paper

These need the processed cohort (`data/processed/v1`); `attrition.py` also needs the
raw PATH files. They only write reports; the app's model is built by `scripts/refit.py`.

```bash
pip install -r requirements-paper.txt
python scripts/paper/overprediction.py        # why predictions run high, and the fix
python scripts/paper/compare_models.py        # survival model vs six classifiers
python scripts/paper/temporal_validation.py   # train on early waves, test on later
python scripts/paper/attrition.py             # who drops out
python scripts/paper/figures.py               # pipeline, calibration, ROC
python scripts/paper/tables.py                # run last: writes docs/paper_results.md
```

`common.py` holds loading and scoring; `corrected.py` fits the model with each correction on or off.
