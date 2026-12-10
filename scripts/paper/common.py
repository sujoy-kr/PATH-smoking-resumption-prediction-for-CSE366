"""Shared loading and scoring for the paper experiments.

Everything here reads the shipped study (same cohort, same participant split, same
metric code) and writes only aggregate results under reports/paper/.
"""
from pathlib import Path
import json
import sys

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'src'))

from path_project.cohort import json_write                       # noqa: E402
from path_project.study import load_study, read_config           # noqa: E402
from path_project.study_training import followable as study_followable  # noqa: E402
from path_project.survival import censor_curves, horizon_metrics  # noqa: E402

OUT = ROOT/'reports/paper'
POPULATIONS = ['former', 'current', 'never']
NAMES = {'former': 'Former smokers (return)', 'current': 'Current smokers (stop)',
         'never': 'Never-established (start)'}
DEVELOPMENT = ['train', 'validation', 'calibration']


def load():
    config = read_config(ROOT)
    bundle = load_study(ROOT)
    frame = pd.read_parquet(ROOT/config['data_dir']/'participants.parquet')
    mapping = json.loads((ROOT/'configs/feature_mapping.json').read_text(encoding='utf-8'))
    return config, bundle, frame, mapping


def parts(frame, population):
    rows = frame.loc[frame['population'].eq(population)]
    result = {name: rows.loc[rows['split'].eq(name)].reset_index(drop=True)
              for name in ['train', 'validation', 'calibration', 'test']}
    result['development'] = rows.loc[rows['split'].isin(DEVELOPMENT)].reset_index(drop=True)
    return result


def followable(frame, horizon):
    """Rows whose baseline wave is early enough to be observed for ``horizon`` months."""
    return study_followable(frame, horizon, read_config(ROOT))


def score(test, probabilities, horizon, reference, restrict=True):
    """The study's metrics, with censoring curves from ``reference``.

    ``restrict=False`` also scores waves that cannot be followed that long (for comparison only).
    """
    if restrict:
        keep = followable(test, horizon)
        test, probabilities = test.loc[keep].reset_index(drop=True), np.asarray(probabilities)[keep]
        reference = reference.loc[followable(reference, horizon)].reset_index(drop=True)
    return horizon_metrics(test, probabilities, horizon, censor_curves(reference, horizon),
                           curves_upper=censor_curves(reference, horizon, straddle_lost=False))


def save(name, value):
    OUT.mkdir(parents=True, exist_ok=True)
    json_write(OUT/f'{name}.json', _plain(value))


def _plain(value):
    if isinstance(value, dict):
        return {str(k): _plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_plain(v) for v in value]
    if isinstance(value, np.generic):
        value = value.item()
    if isinstance(value, float) and not np.isfinite(value):
        return None
    return value
