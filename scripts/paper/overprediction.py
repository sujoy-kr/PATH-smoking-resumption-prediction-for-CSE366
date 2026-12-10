"""Why were former/current-smoker estimates above the observed-risk range?

Two causes (see corrected.py): rows were weighted equally in fitting although people
are weighted equally in evaluation, and survey waves with no long follow-up kept
placeholder hazards that get averaged into predictions for new users. Each fix is
measured on validation (fit on train only) and on test (fit on all non-test people).
"""
import numpy as np

from common import NAMES, POPULATIONS, followable, load, parts, save, score
from corrected import fit_model

HORIZONS = [12, 18, 24, 36, 48, 60]
VARIANTS = {'uncorrected': (False, False), 'person_weighted': (True, False),
            'borrowed_hazards': (False, True), 'both': (True, True)}


def main():
    config, bundle, frame, mapping = load()
    report = {}
    for pop in POPULATIONS:
        p = parts(frame, pop)
        item = bundle['populations'][pop]
        features, best = item['model'].features, item['results']['selected_candidate']
        development = p['development']
        events = development.groupby('PERSONID')['event'].agg(['size', 'mean'])
        entry = {'rows_per_person': len(development)/len(events),
                 'event_rate_one_row_people': float(events.loc[events['size'].eq(1), 'mean'].mean()),
                 'event_rate_repeat_people': float(events.loc[events['size'].gt(1), 'mean'].mean()),
                 'event_rate_row_weighted': float(development['event'].mean()),
                 'event_rate_person_weighted': float(np.average(development['event'], weights=development['row_weight']))}
        for stage, fit_data, evaluate in [('validation', p['train'], p['validation']), ('test', development, p['test'])]:
            entry[stage] = {}
            for name, (person_weighted, borrow) in VARIANTS.items():
                model = fit_model(fit_data, features, mapping, config, best['penalty'], best['tvc_penalty'], person_weighted, borrow)
                if stage == 'test' and name == 'uncorrected':
                    uncorrected = model
                own_wave = {str(h): score(evaluate, model.risk(evaluate, [h])[:, 0], h, fit_data) for h in HORIZONS}
                # A new user has no survey wave, so the app averages over waves.
                new_user = {str(h): score(evaluate, model.risk(evaluate[features], [h])[:, 0], h, fit_data) for h in HORIZONS}
                entry[stage][name] = {'own_wave': own_wave, 'as_new_user': new_user}
        entry['test_uncorrected_all_waves'] = {str(h): score(p['test'], uncorrected.risk(p['test'], [h])[:, 0], h, development, restrict=False)
                                                for h in HORIZONS}
        report[pop] = entry
        for stage in ['validation', 'test']:
            for mode in ['own_wave', 'as_new_user']:
                base = entry[stage]['uncorrected'][mode]['36']
                line = ' | '.join(f"{n} {v[mode]['36']['mean_predicted_risk']:.1%} (Brier {v[mode]['36']['ipcw_brier']:.4f})" for n, v in entry[stage].items())
                print(f"{pop:7s} {stage:10s} {mode:11s} obs {base['observed_risk_lower']:.1%}-{base['observed_risk_upper']:.1%} | {line}", flush=True)
    save('overprediction', report)


if __name__ == '__main__':
    main()
