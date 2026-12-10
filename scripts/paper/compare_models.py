"""Survival model versus standard classifiers on the same people, inputs and split.

Task: has the event happened within 36 months? Classifiers train on people whose
36-month outcome is known, weighted by inverse probability of censoring (and one
total weight per person). Only baseline waves that can be followed for 36 months are used to train the
classifiers and to score any model. Settings are chosen on validation Brier score, the
decision threshold on validation F1, then each model is refitted on all non-test
people and scored on test with the study's own metric code. A class-balanced
variant of each classifier shows what balancing does.
"""
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, roc_curve
from sklearn.naive_bayes import GaussianNB
from sklearn.tree import DecisionTreeClassifier
from xgboost import XGBClassifier

from common import NAMES, POPULATIONS, followable, load, parts, save, score
from corrected import fit_model
from path_project.survival import Preprocessor, censor_curves, ipcw_weights

HORIZON = 36
SEED = 366
BOOTSTRAPS = 500

GRIDS = {
    'Logistic regression': (LogisticRegression, [{'C': c, 'max_iter': 5000} for c in [.01, .1, 1.]]),
    'Naive Bayes': (GaussianNB, [{'var_smoothing': v} for v in [1e-9, 1e-2, 1e-1]]),
    'Decision tree': (DecisionTreeClassifier, [{'max_depth': d, 'min_samples_leaf': 50, 'random_state': SEED} for d in [3, 5, 7]]),
    'Random forest': (RandomForestClassifier, [{'n_estimators': 400, 'min_samples_leaf': leaf, 'max_features': 'sqrt',
                                                'random_state': SEED, 'n_jobs': -1} for leaf in [10, 25, 50]]),
    'XGBoost': (XGBClassifier, [{'n_estimators': n, 'max_depth': d, 'learning_rate': .03, 'subsample': .8,
                                 'colsample_bytree': .8, 'min_child_weight': 5, 'reg_lambda': 5.,
                                 'random_state': SEED, 'n_jobs': -1} for d in [2, 3, 4] for n in [200, 400]]),
}
ENSEMBLE = ['Logistic regression', 'Random forest', 'XGBoost']


class Design:
    """The survival model's input encoding plus the baseline survey wave."""

    def __init__(self, train, features, domains):
        self.features = features
        self.pre = Preprocessor(features, domains).fit(train[features])

    def __call__(self, frame):
        wave = (frame['starting_wave'].to_numpy()[:, None] == np.arange(1, 8)[None, :]).astype(float)
        return np.hstack([self.pre.transform(frame[self.features]), wave])


def training_data(frame, balanced):
    frame_ok = followable(frame, HORIZON)
    weights, positive, negative = ipcw_weights(frame, HORIZON, censor_curves(frame.loc[frame_ok], HORIZON))
    known = (positive | negative) & frame_ok
    w = (weights*frame['row_weight'].to_numpy(float))[known]
    y = positive[known].astype(int)
    if balanced:
        w = np.where(y == 1, w*w[y == 0].sum()/w[y == 1].sum(), w)
    return known, y, w/w.mean()


def train_classifier(kind, params, frame, features, domains, balanced):
    design = Design(frame, features, domains)
    known, y, w = training_data(frame, balanced)
    model = kind(**params).fit(design(frame)[known], y, sample_weight=w)
    return lambda data: model.predict_proba(design(data))[:, 1]


def test_arrays(frame, reference):
    curves = censor_curves(reference.loc[followable(reference, HORIZON)], HORIZON)
    weights, positive, negative = ipcw_weights(frame, HORIZON, curves)
    known = (positive | negative) & followable(frame, HORIZON)
    return positive.astype(int), weights*frame['row_weight'].to_numpy(float), known


def best_threshold(probabilities, frame, reference):
    y, w, known = test_arrays(frame, reference)
    y, w, p = y[known], w[known], probabilities[known]
    grid = np.unique(np.quantile(p, np.linspace(.01, .99, 197)))
    def f1(t):
        hit = p >= t
        tp, fp, fn = w[hit & (y == 1)].sum(), w[hit & (y == 0)].sum(), w[~hit & (y == 1)].sum()
        return 2*tp/(2*tp+fp+fn)
    return float(max(grid, key=f1))


def classification(probabilities, threshold, frame, reference):
    y, w, known = test_arrays(frame, reference)
    y, w, hit = y[known], w[known], probabilities[known] >= threshold
    tp, fp = w[hit & (y == 1)].sum(), w[hit & (y == 0)].sum()
    fn, tn = w[~hit & (y == 1)].sum(), w[~hit & (y == 0)].sum()
    precision, recall = tp/max(tp+fp, 1e-12), tp/max(tp+fn, 1e-12)
    return {'threshold': threshold, 'accuracy': (tp+tn)/w.sum(), 'precision': precision, 'recall': recall,
            'specificity': tn/max(tn+fp, 1e-12), 'f1': 2*precision*recall/max(precision+recall, 1e-12)}


def evaluate(probabilities, threshold, test, development):
    m = score(test, probabilities, HORIZON, development)
    return {'roc_auc': m['ipcw_roc_auc'], 'pr_auc': m['ipcw_average_precision'], 'brier': m['ipcw_brier'],
            'mean_predicted_risk': m['mean_predicted_risk'], 'observed_risk_lower': m['observed_risk_lower'],
            'observed_risk_upper': m['observed_risk_upper'], **classification(probabilities, threshold, test, development)}


def auc_differences(predictions, reference_name, test, development):
    """Participant bootstrap of (other model AUC - reference model AUC)."""
    y, w, known = test_arrays(test, development)
    people = [np.asarray(ix) for ix in test.groupby('PERSONID', sort=False).indices.values()]
    rng = np.random.default_rng(SEED)
    runs = {name: [] for name in predictions if name != reference_name}
    for _ in range(BOOTSTRAPS):
        ix = np.concatenate([people[i] for i in rng.integers(0, len(people), len(people))])
        ix = ix[known[ix]]
        base = roc_auc_score(y[ix], predictions[reference_name][ix], sample_weight=w[ix])
        for name in runs:
            runs[name].append(roc_auc_score(y[ix], predictions[name][ix], sample_weight=w[ix])-base)
    return {name: {'mean': float(np.mean(v)), 'interval_95': np.quantile(v, [.025, .975]).tolist()} for name, v in runs.items()}


def main():
    config, bundle, frame, mapping = load()
    report, curves = {}, {}
    for pop in POPULATIONS:
        p = parts(frame, pop)
        train, validation, test, development = p['train'], p['validation'], p['test'], p['development']
        item = bundle['populations'][pop]
        features, best = item['model'].features, item['results']['selected_candidate']
        domains = item['model'].preprocessor.domains
        rows, predictions, validation_predictions, development_predictions = {}, {}, {}, {}

        for label, corrected in [('Survival model', True), ('Survival model (uncorrected)', False)]:
            on_train = fit_model(train, features, mapping, config, best['penalty'], best['tvc_penalty'], corrected, corrected)
            final = item['model'] if corrected else fit_model(development, features, mapping, config, best['penalty'], best['tvc_penalty'], False, False)
            predictions[label] = final.risk(test, [HORIZON])[:, 0]
            threshold = best_threshold(on_train.risk(validation, [HORIZON])[:, 0], validation, train)
            rows[label] = evaluate(predictions[label], threshold, test, development)

        for name, (kind, grid) in GRIDS.items():
            trials = []
            for params in grid:
                predict = train_classifier(kind, params, train, features, domains, False)
                q = predict(validation)
                trials.append((score(validation, q, HORIZON, train)['ipcw_brier'], params, q))
            _, params, q = min(trials, key=lambda t: t[0])
            for balanced in [False, True]:
                label = name+(' (balanced)' if balanced else '')
                if balanced:
                    q = train_classifier(kind, params, train, features, domains, True)(validation)
                final = train_classifier(kind, params, development, features, domains, balanced)
                predictions[label], validation_predictions[label] = final(test), q
                rows[label] = {**evaluate(predictions[label], best_threshold(q, validation, train), test, development),
                               'settings': {k: v for k, v in params.items() if k not in ('random_state', 'n_jobs')}}

        for suffix in ['', ' (balanced)']:
            label = 'Soft voting (LR + RF + XGBoost)'+suffix
            predictions[label] = np.mean([predictions[n+suffix] for n in ENSEMBLE], axis=0)
            q = np.mean([validation_predictions[n+suffix] for n in ENSEMBLE], axis=0)
            rows[label] = evaluate(predictions[label], best_threshold(q, validation, train), test, development)

        main_models = {n: v for n, v in predictions.items() if '(balanced)' not in n}
        report[pop] = {'horizon_months': HORIZON,
                       'test_people': int(test.loc[followable(test, HORIZON), 'PERSONID'].nunique()),
                       'features': features, 'models': rows,
                       'auc_minus_survival_model': auc_differences(main_models, 'Survival model', test, development)}
        y, w, known = test_arrays(test, development)
        curves[pop] = {}
        for name, q in main_models.items():
            fpr, tpr, _ = roc_curve(y[known], q[known], sample_weight=w[known])
            grid = np.linspace(0, 1, 201)
            curves[pop][name] = {'fpr': grid.tolist(), 'tpr': np.interp(grid, fpr, tpr).tolist()}

        print(f'\n== {NAMES[pop]} (test, {HORIZON} months)')
        table = pd.DataFrame(rows).T[['roc_auc', 'pr_auc', 'brier', 'accuracy', 'precision', 'recall', 'f1', 'mean_predicted_risk']]
        print(table.astype(float).round(3).to_string(), flush=True)
        for name, d in report[pop]['auc_minus_survival_model'].items():
            print(f"  AUC {name} minus survival model: {d['mean']:+.4f} [{d['interval_95'][0]:+.4f}, {d['interval_95'][1]:+.4f}]")
    save('model_comparison', report)
    save('roc_curves', curves)


if __name__ == '__main__':
    main()
