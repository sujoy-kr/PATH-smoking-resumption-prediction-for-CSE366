"""Who drops out, and how do they differ? Needs the raw PATH files.

A. Excluded at entry: eligible baseline interviews with no usable next-wave
   interview, compared with those that were included.
B. Lost later: included rows (baselines that could have been followed 36 months)
   whose follow-up ended early without the event, compared with the rest.

Differences are standardized mean differences (|SMD| >= 0.1 is the usual flag).
"""
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold, cross_val_predict

from common import NAMES, POPULATIONS, ROOT, followable, load, save
from path_project.cohort import field_index
from path_project.study_training import eligible, read_features, read_statuses
from path_project.survival import Preprocessor

HORIZON = 36


def entries(records, waves, rule):
    """State-entry baselines, whether or not a follow-up interview exists."""
    indexed = {r['wave']: r for r in records}
    for wave in sorted(indexed):
        if wave in waves and eligible(indexed[wave], rule) and not (wave-1 in indexed and eligible(indexed[wave-1], rule)):
            yield wave, indexed.get(wave+1, {}).get('current') in (1, 2)


def differences(table, dropped, features, mapping, config):
    labels = field_index(mapping)
    domains = config['extra_feature_domains']
    rows = []
    for name in features:
        field = labels.get(name, {})
        categorical = domains.get(name) if name in domains else field.get('output_labels')
        values = table[name]
        if categorical:
            codes = categorical if isinstance(categorical, list) else list(categorical)
            for code in codes:
                hit = values.eq(float(code))
                a, b = hit[dropped].mean(), hit[~dropped].mean()
                spread = np.sqrt((a*(1-a)+b*(1-b))/2)
                label = field.get('output_labels', {}).get(str(code), str(code)) if field.get('output_labels') else str(code)
                rows.append({'variable': name, 'level': label, 'dropped': a, 'retained': b, 'smd': (a-b)/spread if spread else 0.})
        else:
            a, b = values[dropped].dropna(), values[~dropped].dropna()
            spread = np.sqrt((a.var()+b.var())/2)
            rows.append({'variable': name, 'level': 'median', 'dropped': a.median(), 'retained': b.median(),
                         'smd': (a.mean()-b.mean())/spread if spread else 0.})
    return sorted(rows, key=lambda r: -abs(r['smd']))


def predictability(table, dropped, features, domains):
    """Cross-validated AUC for predicting dropout from baseline answers (0.5 = looks random)."""
    x = Preprocessor(features, domains).fit(table[features]).transform(table[features])
    wave = (table['starting_wave'].to_numpy()[:, None] == np.arange(1, 8)[None, :]).astype(float)
    x = np.hstack([x, wave])
    p = cross_val_predict(LogisticRegression(C=.1, max_iter=5000), x, dropped, groups=table['PERSONID'],
                          cv=GroupKFold(5), method='predict_proba')[:, 1]
    return float(roc_auc_score(dropped, p))


def main():
    config, bundle, frame, mapping = load()
    people, _ = read_statuses(ROOT, config)
    found = {pop: {} for pop in POPULATIONS}
    for pop in POPULATIONS:
        rule = config['populations'][pop]['baseline']
        for person, records in people.items():
            rows = [{'starting_wave': w, 'followed': f} for w, f in entries(records, set(config['baseline_waves']), rule)]
            if rows:
                found[pop][person] = rows
    features_by_key = read_features(ROOT, config, found)

    report = {}
    for pop in POPULATIONS:
        model = bundle['populations'][pop]['model']
        features, domains = model.features, model.preprocessor.domains
        table = pd.DataFrame([{'PERSONID': person, **row, **{f: features_by_key[(person, row['starting_wave'])][f] for f in features}}
                              for person, rows in found[pop].items() for row in rows])
        dropped = ~table['followed'].to_numpy(bool)
        included = frame.loc[frame['population'].eq(pop)].reset_index(drop=True)
        if int((~dropped).sum()) != len(included):
            raise SystemExit(f'{pop}: rebuilt entries do not match the study cohort.')
        at_entry = {'eligible_baselines': len(table), 'excluded_no_followup': int(dropped.sum()),
                    'excluded_fraction': float(dropped.mean()),
                    'excluded_fraction_by_wave': {int(w): float(v) for w, v in pd.Series(dropped).groupby(table['starting_wave']).mean().items()},
                    'dropout_auc': predictability(table, dropped, features, domains),
                    'differences': differences(table, dropped, features, mapping, config)}

        part = included.loc[followable(included, HORIZON)].reset_index(drop=True)
        lost = (part['event'].eq(0) & part['right_months'].lt(HORIZON)).to_numpy()
        later = {'rows': len(part), 'lost_before_horizon': int(lost.sum()), 'lost_fraction': float(lost.mean()),
                 'dropout_auc': predictability(part, lost, features, domains),
                 'differences': differences(part, lost, features, mapping, config)}
        report[pop] = {'at_entry': at_entry, 'before_36_months': later}
        for title, block, fraction in [('no follow-up at all', at_entry, 'excluded_fraction'), ('lost before 36 months', later, 'lost_fraction')]:
            print(f"{NAMES[pop]:28s} {title:22s} {block[fraction]:.1%}  dropout AUC {block['dropout_auc']:.3f}  largest differences:", flush=True)
            for r in block['differences'][:4]:
                print(f"      {r['variable']} = {r['level']}: dropped {r['dropped']:.3g} vs retained {r['retained']:.3g} (SMD {r['smd']:+.2f})")
    save('attrition', report)


if __name__ == '__main__':
    main()
