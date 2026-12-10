"""Figures for the manuscript, sized for a two-column page. Run after compare_models.py and tables.py.

Writes PNGs and the few extra numbers they need (input importance, confusion
matrices) to paper/figures/. Every value comes from the fitted study.
"""
import json

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle
from sklearn.metrics import roc_auc_score

from common import OUT, POPULATIONS, ROOT, followable, load, parts
from compare_models import test_arrays
from corrected import fit_model
from path_project.study_training import wave_clock
from path_project.survival import observed_risk_range

HORIZON = 36
COLUMN, FULL = 3.35, 6.9                      # inches: one column, both columns
BLUE, ORANGE, AQUA, VIOLET = '#2a78d6', '#eb6834', '#1baf7a', '#4a3aa7'
INK, MUTED, GRID = '#1a1a1a', '#6b6b6b', '#e4e4e4'
NAVY = '#1f4068'
TITLES = {'former': 'Former smokers: relapse', 'current': 'Current smokers: cessation',
          'never': 'Never-established: initiation'}
POP_COLOR = {'former': BLUE, 'current': ORANGE, 'never': AQUA}
POP_MARK = {'former': 'o', 'current': 's', 'never': '^'}
FIGURES = ROOT/'paper/figures'

plt.rcParams.update({
    'font.family': 'serif', 'font.serif': ['Times New Roman', 'DejaVu Serif'], 'mathtext.fontset': 'stix',
    'font.size': 8, 'axes.titlesize': 8.5, 'axes.titleweight': 'bold', 'axes.labelsize': 8,
    'xtick.labelsize': 7.5, 'ytick.labelsize': 7.5, 'legend.fontsize': 7.2, 'legend.frameon': False,
    'axes.spines.top': False, 'axes.spines.right': False, 'axes.edgecolor': '#808080', 'axes.linewidth': .7,
    'axes.grid': True, 'grid.color': GRID, 'grid.linewidth': .5, 'axes.axisbelow': True})


def finish(fig, name):
    FIGURES.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIGURES/name, dpi=300, facecolor='white', bbox_inches='tight', pad_inches=.02)
    plt.close(fig)
    print('wrote', name, flush=True)


def canvas(width, height):
    fig = plt.figure(figsize=(width, height))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, width)
    ax.set_ylim(0, height)
    ax.axis('off')
    return fig, ax


def rounded(ax, x, y, w, h, fill, edge, lw=1.):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0,rounding_size=0.07', fc=fill, ec=edge, lw=lw))


def arrow(ax, start, end, color=MUTED, bend=0., lw=1.1):
    ax.add_patch(FancyArrowPatch(start, end, arrowstyle='-|>', mutation_scale=9, color=color, lw=lw,
                                 connectionstyle=f'arc3,rad={bend}', shrinkA=1, shrinkB=1))


def states(summary):
    """The three transitions the paper predicts, with the share of people who made each."""
    fig, ax = canvas(COLUMN, 2.45)
    share = {p: 100*summary[p]['events']/summary[p]['people'] for p in POPULATIONS}

    def node(cx, cy, title, detail, color, fill):
        rounded(ax, cx-.72, cy-.28, 1.44, .56, fill, color, 1.3)
        ax.text(cx, cy+.09, title, ha='center', va='center', fontsize=8.3, weight='bold', color=INK)
        ax.text(cx, cy-.12, detail, ha='center', va='center', fontsize=6.8, color=MUTED)

    node(.75, 1.98, 'Never-established', 'fewer than 100 cigarettes', AQUA, '#eefaf5')
    node(2.60, 1.25, 'Current smoker', 'every day or some days', ORANGE, '#fdf2ed')
    node(.75, .45, 'Former smoker', 'has quit', BLUE, '#eef5fd')
    arrow(ax, (1.49, 1.98), (2.55, 1.56), AQUA, -.28, 1.6)
    arrow(ax, (2.45, .95), (1.49, .56), ORANGE, -.2, 1.6)
    arrow(ax, (1.05, .75), (1.86, 1.17), BLUE, -.2, 1.6)
    ax.text(2.45, 2.07, f'Initiation\n{share["never"]:.1f}% of people', ha='center', va='center', fontsize=7.6, color=INK)
    ax.text(2.55, .47, f'Cessation\n{share["current"]:.1f}% of people', ha='center', va='center', fontsize=7.6, color=INK)
    ax.text(.80, 1.20, f'Relapse\n{share["former"]:.1f}% of people', ha='center', va='center', fontsize=7.6, color=INK)
    finish(fig, 'states.png')


def workflow(summary):
    fig, ax = canvas(FULL, 3.15)
    w, h = 1.50, 1.22
    xs = [.04, 1.81, 3.58, 5.35]

    def stage(x, y, number, title, lines, color):
        rounded(ax, x, y, w, h, '#ffffff', color, 1.1)
        ax.add_patch(Rectangle((x+.015, y+h-.31), w-.03, .25, fc=color, ec='none'))
        ax.text(x+w/2, y+h-.185, f'{number}. {title}', ha='center', va='center', fontsize=8, weight='bold', color='white')
        ax.text(x+w/2, y+(h-.31)/2, lines, ha='center', va='center', fontsize=7.3, color=INK, linespacing=1.35)

    top, bottom = 1.82, .10
    people = {p: f'{summary[p]["people"]:,}' for p in POPULATIONS}
    stage(xs[0], top, 1, 'Data', 'PATH Study adult\npublic-use files\nWaves 1–8\n(2013–2024)', NAVY)
    stage(xs[1], top, 2, 'Preprocessing', 'Harmonise answers\nacross waves\nInvalid codes → missing\nOne row per state entry', NAVY)
    stage(xs[2], top, 3, 'Three cohorts', f'Former: {people["former"]}\nCurrent: {people["current"]}\nNever: {people["never"]}\n(participants)', NAVY)
    stage(xs[3], top, 4, 'Data split', 'By participant\n60% training\n15% selection\n10% calibration · 15% test', NAVY)
    stage(xs[3], bottom, 5, 'Feature selection', 'Greedy forward search\non input groups\nPenalty tuning on the\nselection split', BLUE)
    stage(xs[2], bottom, 6, 'Modelling', 'Interval-censored\nsurvival model\nvs. LR, NB, tree, RF,\nXGBoost, soft voting', BLUE)
    stage(xs[1], bottom, 7, 'Evaluation', 'ROC-AUC · Brier score\nCalibration · subgroups\nTemporal validation\nAttrition analysis', BLUE)
    stage(xs[0], bottom, 8, 'Application', 'Web app: risk by month\n95% uncertainty range\nShapley explanation\nof each answer', BLUE)
    for i in range(3):
        arrow(ax, (xs[i]+w+.02, top+h/2), (xs[i+1]-.02, top+h/2))
        arrow(ax, (xs[i+1]-.02, bottom+h/2), (xs[i]+w+.02, bottom+h/2))
    arrow(ax, (xs[3]+w/2, top-.02), (xs[3]+w/2, bottom+h+.02))
    finish(fig, 'workflow.png')


def timeline(config):
    """Interview windows, and why an event time is only known to an interval."""
    import matplotlib.dates as mdates
    import pandas as pd
    fig, (ax, ex) = plt.subplots(2, 1, figsize=(COLUMN, 2.75), height_ratios=[2.2, 1], sharex=True)
    clock = wave_clock(config)
    for wave, (start, end) in config['wave_windows'].items():
        a, b = mdates.date2num(pd.Timestamp(start)), mdates.date2num(pd.Timestamp(end))
        y = int(wave)
        ax.barh(y, b-a, left=a, height=.62, color=BLUE)
        ax.plot(mdates.date2num(clock[y]), y, 'o', ms=2.8, color='white')
        ax.text(b+45, y, f'W{wave}', va='center', fontsize=7, color=INK)
    ax.set_ylim(8.7, .3)
    ax.set_yticks([])
    ax.spines['left'].set_visible(False)
    ax.grid(axis='y', visible=False)
    ax.set_title('Data-collection window of each wave', fontsize=7.8, loc='left')
    t = {w: mdates.date2num(clock[w]) for w in clock}
    ex.add_patch(Rectangle((t[3], -.35), t[4]-t[3], .7, fc='#fdf0ea', ec=ORANGE, lw=.8, hatch='////'))
    ex.plot([t[1], t[3]], [0, 0], color=INK, lw=1.2)
    for wave, label in [(1, 'quit'), (2, 'quit'), (3, 'quit'), (4, 'smoking')]:
        ex.plot(t[wave], 0, 'o', ms=5.5, mfc=ORANGE if label == 'smoking' else 'white', mec=INK, mew=.9)
        ex.text(t[wave], .55, label, ha='center', fontsize=6.8, color=INK)
    ex.text((t[3]+t[4])/2, -.78, 'relapse is somewhere in here', ha='center', fontsize=6.8, color=ORANGE)
    ex.set_ylim(-1.1, 1.3)
    ex.set_yticks([])
    ex.spines['left'].set_visible(False)
    ex.grid(visible=False)
    ex.set_title('Example participant: interval-censored event', fontsize=7.8, loc='left')
    ex.xaxis.set_major_locator(mdates.YearLocator(2))
    ex.xaxis.set_major_formatter(mdates.DateFormatter('%Y'))
    ex.set_xlim(mdates.date2num(pd.Timestamp('2013-05-01')), mdates.date2num(pd.Timestamp('2026-01-01')))
    fig.tight_layout(h_pad=.8)
    finish(fig, 'timeline.png')


def roc():
    curves = json.loads((OUT/'roc_curves.json').read_text(encoding='utf-8'))
    table = json.loads((OUT/'model_comparison.json').read_text(encoding='utf-8'))
    shown = [('Survival model', 'Survival model', BLUE, '-'), ('Logistic regression', 'Logistic reg.', ORANGE, '--'),
             ('Random forest', 'Random forest', AQUA, '-.'), ('XGBoost', 'XGBoost', VIOLET, ':')]
    fig, axes = plt.subplots(1, 3, figsize=(FULL, 2.45), sharey=True)
    for letter, ax, pop in zip('abc', axes, POPULATIONS):
        for name, short, color, style in shown:
            c = curves[pop][name]
            auc = table[pop]['models'][name]['roc_auc']
            ax.plot(c['fpr'], c['tpr'], color=color, ls=style, lw=1.4, label=f'{short} ({auc:.3f})')
        ax.plot([0, 1], [0, 1], color='#a0a0a0', lw=.7)
        ax.set_title(f'({letter}) {TITLES[pop]}')
        ax.set_xlabel('False positive rate')
        ax.legend(loc='lower right', handlelength=2.2, borderaxespad=.2)
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1.01)
    axes[0].set_ylabel('True positive rate')
    fig.tight_layout(w_pad=.8)
    finish(fig, 'roc.png')


def forest():
    table = json.loads((OUT/'model_comparison.json').read_text(encoding='utf-8'))
    models = ['Logistic regression', 'Naive Bayes', 'Decision tree', 'Random forest', 'XGBoost', 'Soft voting (LR + RF + XGBoost)']
    labels = ['Logistic regression', 'Naive Bayes', 'Decision tree', 'Random forest', 'XGBoost', 'Soft voting']
    fig, ax = plt.subplots(figsize=(COLUMN, 2.65))
    short = {'former': 'Relapse', 'current': 'Cessation', 'never': 'Initiation'}
    for offset, pop in zip([-.23, 0, .23], POPULATIONS):
        d = [table[pop]['auc_minus_survival_model'][m] for m in models]
        x = np.array([v['mean'] for v in d])
        low = np.array([v['interval_95'][0] for v in d])
        high = np.array([v['interval_95'][1] for v in d])
        ax.errorbar(x, np.arange(len(models))+offset, xerr=[x-low, high-x], fmt=POP_MARK[pop], ms=3.8,
                    color=POP_COLOR[pop], lw=1.1, capsize=1.6, label=short[pop])
    ax.axvline(0, color=INK, lw=.9)
    ax.set_yticks(range(len(models)), labels)
    ax.invert_yaxis()
    ax.grid(axis='y', visible=False)
    ax.set_xlabel('ROC-AUC minus survival model (95% CI)')
    ax.legend(loc='upper center', bbox_to_anchor=(.36, 1.14), ncol=3, handletextpad=.3, columnspacing=1.)
    fig.tight_layout()
    finish(fig, 'forest.png')


def calibration(config, bundle, frame, mapping):
    fig, axes = plt.subplots(1, 3, figsize=(FULL, 2.45))
    points = {}
    for letter, ax, pop in zip('abc', axes, POPULATIONS):
        p = parts(frame, pop)
        item = bundle['populations'][pop]
        best = item['results']['selected_candidate']
        before = fit_model(p['development'], item['model'].features, mapping, config, best['penalty'], best['tvc_penalty'], False, False)
        test = p['test'].loc[followable(p['test'], HORIZON)].reset_index(drop=True)
        weight = test['row_weight'].to_numpy(float)
        top, points[pop] = 0, {}
        for label, model, color, marker, style in [('Equal row weights', before, ORANGE, 's', '--'),
                                                   ('Final model', item['model'], BLUE, 'o', '-')]:
            q = model.risk(test, [HORIZON])[:, 0]
            bins = []
            for ix in np.array_split(np.argsort(q), 5):
                result = observed_risk_range(test.iloc[ix].reset_index(drop=True), q[ix], HORIZON, weight[ix], minimum_at_risk=10)
                if result:
                    low, high, predicted = result
                    bins.append((predicted, min(low, high), max(low, high)))
            x, low, high = (100*np.array(v) for v in zip(*bins))
            mid = (low+high)/2
            ax.errorbar(x, mid, yerr=[mid-low, high-mid], color=color, marker=marker, ms=3.8, lw=1.3, ls=style, capsize=1.8, label=label)
            top = max(top, x.max(), high.max())
            points[pop][label] = [{'predicted': float(a), 'observed_lower': float(b), 'observed_upper': float(c)} for a, b, c in bins]
        top *= 1.08
        ax.plot([0, top], [0, top], color='#808080', lw=.8, ls=':', label='Perfect calibration')
        ax.set_xlim(0, top)
        ax.set_ylim(0, top)
        ax.set_title(f'({letter}) {TITLES[pop]}')
        ax.set_xlabel('Predicted 36-month risk (%)')
    axes[0].set_ylabel('Observed risk (%)')
    axes[0].legend(loc='upper left')
    fig.tight_layout(w_pad=.8)
    finish(fig, 'calibration.png')
    return points


def horizons(bundle):
    fig, axes = plt.subplots(1, 3, figsize=(FULL, 2.15))
    for letter, ax, pop in zip('abc', axes, POPULATIONS):
        result = bundle['populations'][pop]['results']
        h = result['supported_horizons_months']
        m = [result['metrics'][str(x)]['model'] for x in h]
        low = [100*v['observed_risk_lower'] for v in m]
        high = [100*v['observed_risk_upper'] for v in m]
        ax.fill_between(h, low, high, color=ORANGE, alpha=.28, lw=0, label='Observed range')
        ax.plot(h, low, color=ORANGE, lw=.8)
        ax.plot(h, high, color=ORANGE, lw=.8)
        ax.plot(h, [100*v['mean_predicted_risk'] for v in m], color=BLUE, marker='o', ms=3.8, lw=1.5, label='Mean prediction')
        ax.set_xticks(h)
        ax.set_ylim(0)
        ax.set_title(f'({letter}) {TITLES[pop]}')
        ax.set_xlabel('Months after interview')
    axes[0].set_ylabel('Cumulative risk (%)')
    axes[0].legend(loc='lower right')
    fig.tight_layout(w_pad=.8)
    finish(fig, 'horizons.png')


def balancing():
    table = json.loads((OUT/'model_comparison.json').read_text(encoding='utf-8'))
    models = [('Logistic regression', 'Logistic reg.'), ('Naive Bayes', 'Naive Bayes'), ('Decision tree', 'Decision tree'),
              ('Random forest', 'Random forest'), ('XGBoost', 'XGBoost'), ('Soft voting (LR + RF + XGBoost)', 'Soft voting')]
    fig, axes = plt.subplots(1, 3, figsize=(FULL, 2.05), sharey=True)
    for letter, ax, pop in zip('abc', axes, POPULATIONS):
        rows = table[pop]['models']
        first = rows['Logistic regression']
        ax.axvspan(100*first['observed_risk_lower'], 100*first['observed_risk_upper'], color=AQUA, alpha=.28, lw=0, label='Observed range')
        for i, (name, _) in enumerate(models):
            a = 100*rows[name]['mean_predicted_risk']
            b = 100*rows[name+' (balanced)']['mean_predicted_risk']
            ax.plot([a, b], [i, i], color='#b0b0b0', lw=1)
            ax.plot(a, i, 'o', ms=4.5, color=BLUE, label='No balancing' if i == 0 else None)
            ax.plot(b, i, 's', ms=4.5, color=ORANGE, label='Balanced training' if i == 0 else None)
        ax.set_title(f'({letter}) {TITLES[pop]}')
        ax.set_xlabel('Mean predicted risk (%)')
        ax.set_xlim(0, 52)
        ax.grid(axis='y', visible=False)
    axes[0].set_yticks(range(len(models)), [s for _, s in models])
    axes[0].invert_yaxis()
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc='upper center', ncol=3, bbox_to_anchor=(.55, 1.08))
    fig.tight_layout(w_pad=.8)
    finish(fig, 'balancing.png')


def importance(bundle, frame, repeats=30):
    """Drop in 36-month ROC-AUC when one input group is shuffled among test rows."""
    fig, axes = plt.subplots(1, 3, figsize=(FULL, 2.75))
    values = {}
    for letter, ax, pop in zip('abc', axes, POPULATIONS):
        p = parts(frame, pop)
        model = bundle['populations'][pop]['model']
        groups = bundle['populations'][pop]['results']['selected_groups']
        test = p['test']
        y, w, known = test_arrays(test, p['development'])
        auc = lambda q: roc_auc_score(y[known], q[known], sample_weight=w[known])
        base = auc(model.risk(test, [HORIZON])[:, 0])
        keep = followable(test, HORIZON)
        pool = np.flatnonzero(keep)
        rng = np.random.default_rng(366)
        drops = {}
        for key, group in groups.items():
            runs = []
            for _ in range(repeats):
                shuffled = test.copy()
                source = rng.permutation(pool)
                for feature in group['features']:
                    column = shuffled[feature].to_numpy(copy=True)
                    column[pool] = test[feature].to_numpy()[source]
                    shuffled[feature] = column
                runs.append(base-auc(model.risk(shuffled, [HORIZON])[:, 0]))
            drops[group['label']] = float(np.mean(runs))
        values[pop] = {'auc': float(base), 'drop': drops}
        top = sorted(drops.items(), key=lambda kv: -kv[1])[:7]
        names = [n.replace('Cigarettes per day / time to first cigarette', 'Cigarettes/day, first cig.')
                  .replace('Recent emotional difficulties', 'Emotional difficulties')
                  .replace('Household tobacco exposure', 'Household tobacco use') for n, _ in top]
        ax.barh(range(len(top)), [v for _, v in top], height=.66, color=POP_COLOR[pop])
        ax.set_yticks(range(len(top)), names, fontsize=6.8)
        ax.invert_yaxis()
        ax.grid(axis='y', visible=False)
        ax.set_title(f'({letter}) {TITLES[pop].split(":")[1].strip().capitalize()}')
        ax.set_xlabel('Drop in ROC-AUC')
        ax.xaxis.set_major_locator(matplotlib.ticker.MaxNLocator(4))
    fig.tight_layout(w_pad=.5)
    finish(fig, 'importance.png')
    return values


def confusion(bundle, frame):
    """IPCW-weighted confusion matrices at the validation-chosen F1 threshold."""
    table = json.loads((OUT/'model_comparison.json').read_text(encoding='utf-8'))
    fig, axes = plt.subplots(1, 3, figsize=(FULL, 1.95))
    values = {}
    for letter, ax, pop in zip('abc', axes, POPULATIONS):
        p = parts(frame, pop)
        row = table[pop]['models']['Survival model']
        q = bundle['populations'][pop]['model'].risk(p['test'], [HORIZON])[:, 0]
        y, w, known = test_arrays(p['test'], p['development'])
        y, w, hit = y[known], w[known], q[known] >= row['threshold']
        matrix = np.array([[w[(y == a) & (hit == bool(b))].sum() for b in (0, 1)] for a in (0, 1)])
        accuracy = (matrix[0, 0]+matrix[1, 1])/matrix.sum()
        if abs(accuracy-row['accuracy']) > 1e-6:
            raise SystemExit(f'{pop}: confusion matrix does not reproduce the reported accuracy.')
        share = matrix/matrix.sum(axis=1, keepdims=True)
        values[pop] = {'row_share': share.tolist(), 'threshold': row['threshold']}
        ax.imshow(share, cmap='Blues', vmin=0, vmax=1)
        for a in (0, 1):
            for b in (0, 1):
                ax.text(b, a, f'{100*share[a, b]:.1f}%', ha='center', va='center', fontsize=9,
                        color='white' if share[a, b] > .55 else INK)
        ax.set_xticks([0, 1], ['No event', 'Event'])
        ax.set_yticks([0, 1], ['No event', 'Event'])
        ax.set_xlabel('Predicted')
        ax.set_title(f'({letter}) {TITLES[pop].split(":")[1].strip().capitalize()}, cut-off {100*row["threshold"]:.1f}%')
        ax.grid(visible=False)
    axes[0].set_ylabel('Observed')
    fig.tight_layout(w_pad=1.)
    finish(fig, 'confusion.png')
    return values


def subgroups():
    data = json.loads((OUT/'model_intervals.json').read_text(encoding='utf-8'))
    wanted = [('sex_recorded: Male', 'Male'), ('sex_recorded: Female', 'Female'),
              ('age_band: 18–24', 'Age 18–24'), ('age_band: 25–34', 'Age 25–34'), ('age_band: 35–44', 'Age 35–44'),
              ('age_band: 45–54', 'Age 45–54'), ('age_band: 55–64', 'Age 55–64'), ('age_band: 65+', 'Age 65+'),
              ('education_level: Less than high school', 'Less than high school'), ('education_level: GED', 'GED'),
              ('education_level: High school graduate', 'High school'),
              ('education_level: Some college or associate degree', 'Some college'),
              ('education_level: Bachelor or advanced degree', 'Bachelor or higher')]
    fig, axes = plt.subplots(1, 3, figsize=(FULL, 2.9), sharey=True, sharex=True)
    for letter, ax, pop in zip('abc', axes, POPULATIONS):
        overall = data[pop]['overall']['ipcw_roc_auc']
        ax.axvline(overall, color=INK, lw=.8, ls='--')
        for i, (key, _) in enumerate(wanted):
            s = data[pop]['subgroups'].get(key)
            if not s or 'ipcw_roc_auc_95' not in s:
                continue
            x, (low, high) = s['ipcw_roc_auc'], s['ipcw_roc_auc_95']
            ax.errorbar(x, i, xerr=[[x-low], [high-x]], fmt=POP_MARK[pop], color=POP_COLOR[pop], ms=3.8, lw=1.1, capsize=1.6)
        ax.set_title(f'({letter}) {TITLES[pop].split(":")[1].strip().capitalize()}')
        ax.set_xlabel('ROC-AUC (95% CI)')
        ax.set_xlim(.5, 1.0)
        ax.grid(axis='y', visible=False)
    axes[0].set_yticks(range(len(wanted)), [n for _, n in wanted])
    axes[0].invert_yaxis()
    fig.tight_layout(w_pad=.6)
    finish(fig, 'subgroups.png')


def main():
    config, bundle, frame, mapping = load()
    summary = json.loads((ROOT/'reports/v1/summary.json').read_text(encoding='utf-8'))['populations']
    states(summary)
    workflow(summary)
    timeline(config)
    roc()
    forest()
    points = calibration(config, bundle, frame, mapping)
    horizons(bundle)
    balancing()
    values = importance(bundle, frame)
    matrices = confusion(bundle, frame)
    subgroups()
    (FIGURES/'data.json').write_text(json.dumps({'importance': values, 'confusion': matrices, 'calibration': points}, indent=2), encoding='utf-8')


if __name__ == '__main__':
    main()
