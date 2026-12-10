"""Temporal validation: build the model from the past, test it on later entrants.

Training uses baselines from waves 1-3 with follow-up cut off at wave 4, so nothing
after wave 4 reaches the model. Inputs and penalties are selected again inside
that training data. Testing uses people who entered at waves 4-5 and never
appeared in training.
"""
import numpy as np
import pandas as pd

from common import NAMES, POPULATIONS, load, save, score
from corrected import fit_model
from path_project.study_training import (make_model, months_between,
    select_groups, split_participants, wave_clock)

CUTOFF = 4
TEST_WAVES = [4, 5]
HORIZONS = [12, 24, 36]


def censor_at(frame, cutoff, clock):
    """Forget everything observed after the cutoff wave."""
    result = frame.copy()
    late = result['end_wave'] > cutoff
    result.loc[late, 'event'] = 0
    result.loc[late, 'left_months'] = 0.
    result.loc[late, 'end_wave'] = cutoff
    result.loc[late, 'right_months'] = [months_between(clock[w], clock[cutoff]) for w in result.loc[late, 'starting_wave']]
    return result


def main():
    config, bundle, frame, mapping = load()
    clock = wave_clock(config)
    report = {}
    for pop in POPULATIONS:
        rows = frame.loc[frame['population'].eq(pop)].drop(columns='split')
        past = censor_at(rows.loc[rows['starting_wave'] < CUTOFF], CUTOFF, clock).reset_index(drop=True)
        later = rows.loc[rows['starting_wave'].isin(TEST_WAVES) & ~rows['PERSONID'].isin(past['PERSONID'])].reset_index(drop=True)
        # Each person once in total, counting only the rows that are in this test set.
        later['row_weight'] = 1/later.groupby('PERSONID')['PERSONID'].transform('size')
        past['row_weight'] = 1/past.groupby('PERSONID')['PERSONID'].transform('size')

        split = split_participants(past, config['seed'])
        fit_part = split.loc[split['split'].isin(['train', 'calibration'])].reset_index(drop=True)
        choose_part = split.loc[split['split'].isin(['validation', 'test'])].reset_index(drop=True)
        spec = config['populations'][pop]
        print(f'--- {NAMES[pop]}: selecting inputs on waves 1-3', flush=True)
        groups, _, _ = select_groups(spec, fit_part, choose_part, mapping, config)
        features = list(dict.fromkeys(f for g in groups for f in spec['groups'][g]['features']))
        trials = [(make_model(features, mapping, config, p, t).fit(fit_part).mean_log_likelihood(choose_part), p, t)
                  for p in config['regularization'] for t in config['tvc_penalties']]
        _, penalty, tvc = max(trials, key=lambda x: x[0])

        entry = {'train_people': int(past['PERSONID'].nunique()), 'train_events': int(past['event'].sum()),
                 'test_people': int(later['PERSONID'].nunique()), 'test_events': int(later['event'].sum()),
                 'selected_groups': groups, 'penalty': penalty, 'tvc_penalty': tvc, 'models': {}}
        for name, corrected, inputs in [('uncorrected', False, features), ('corrected', True, features),
                                        ('no_input_corrected', True, [])]:
            pen, tv = (penalty, tvc) if inputs else (1., None)
            model = fit_model(past, inputs, mapping, config, pen, tv, corrected, corrected)
            entry['models'][name] = {str(h): score(later, model.risk(later, [h])[:, 0], h, later) for h in HORIZONS}
        report[pop] = entry
        print(f"    train {entry['train_people']} people, test {entry['test_people']} people")
        for h in HORIZONS:
            for name, result in entry['models'].items():
                m = result[str(h)]
                if m['supported']:
                    print(f"    {h:2d}m {name:18s} AUC {m['ipcw_roc_auc']:.3f} Brier {m['ipcw_brier']:.4f} "
                          f"predicted {m['mean_predicted_risk']:.1%} observed {m['observed_risk_lower']:.1%}-{m['observed_risk_upper']:.1%}", flush=True)
    save('temporal_validation', report)


if __name__ == '__main__':
    main()
