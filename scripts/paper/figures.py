"""Paper figures: study pipeline, calibration, ROC curves. Run after compare_models.py."""
import json

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyBboxPatch

from common import NAMES, OUT, POPULATIONS, followable, load, parts
from corrected import fit_model
from path_project.survival import observed_risk_range

HORIZON = 36
BLUE, ORANGE, AQUA, VIOLET = '#2a78d6', '#eb6834', '#1baf7a', '#4a3aa7'
FIGURES = OUT/'figures'
plt.rcParams.update({'font.size': 9, 'axes.spines.top': False, 'axes.spines.right': False,
                     'axes.grid': True, 'grid.color': '#e6e6e6', 'grid.linewidth': .6,
                     'axes.edgecolor': '#888888', 'legend.frameon': False})


def finish(fig, name):
    FIGURES.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIGURES/name, dpi=300, bbox_inches='tight', facecolor='white')
    plt.close(fig)
    print('wrote', name)


def pipeline(config, bundle, frame):
    fig, ax = plt.subplots(figsize=(7.2, 8.4))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 12.4)
    ax.axis('off')

    def box(x, y, w, h, text, fill='#f2f6fc'):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.02,rounding_size=0.12', fc=fill, ec=BLUE, lw=1))
        ax.text(x+w/2, y+h/2, text, ha='center', va='center', fontsize=8.5, color='#1a1a1a')

    def arrow(x1, y1, x2, y2):
        ax.annotate('', (x2, y2), (x1, y1), arrowprops={'arrowstyle': '->', 'color': '#555555', 'lw': 1})

    box(.4, 11.2, 9.2, .9, 'PATH Study adult public-use files, waves 1–8 (2013–2024)')
    arrow(5, 11.2, 5, 10.7)
    box(.4, 9.6, 9.2, 1.1, 'Preprocessing\nharmonize 29 candidate inputs across waves; invalid codes → missing;\none row per entry into a smoking state')
    for i, pop in enumerate(POPULATIONS):
        rows = frame.loc[frame['population'].eq(pop)]
        people = rows.groupby('PERSONID')['event'].max()
        x = .1+i*3.35
        arrow(5, 9.6, x+1.55, 8.95)
        box(x, 7.7, 3.1, 1.25, f'{NAMES[pop].replace(" (", chr(10)+"(")}\n{len(people):,} people\n{int(people.sum()):,} events', '#ffffff')
        arrow(x+1.55, 7.7, 5, 7.15)
    box(.4, 6.15, 9.2, 1.0, 'Split by participant\n60% train · 15% selection · 10% calibration · 15% test')
    arrow(5, 6.15, 5, 5.65)
    box(.4, 4.4, 9.2, 1.25, 'Interval-censored survival model (one per group)\nforward feature selection and penalty tuning on the selection split;\ncalibration from out-of-fold predictions; 100 bootstrap refits')
    arrow(5, 4.4, 5, 3.9)
    box(.4, 2.4, 9.2, 1.5, 'Evaluation\nIPCW ROC-AUC, Brier score, calibration\ncomparison with logistic regression, naive Bayes, tree, random forest,\nXGBoost, soft voting · temporal validation · attrition analysis')
    arrow(5, 2.4, 5, 1.9)
    box(.4, .9, 9.2, 1.0, 'Streamlit application\nprobability by horizon, uncertainty range, Shapley contributions')
    finish(fig, 'fig1_pipeline.png')


def calibration(config, bundle, frame, mapping):
    fig, axes = plt.subplots(1, 3, figsize=(10.5, 3.7))
    points = {}
    for ax, pop in zip(axes, POPULATIONS):
        p = parts(frame, pop)
        item = bundle['populations'][pop]
        best = item['results']['selected_candidate']
        before = fit_model(p['development'], item['model'].features, mapping, config, best['penalty'], best['tvc_penalty'], False, False)
        test = p['test'].loc[followable(p['test'], HORIZON)].reset_index(drop=True)
        weight = test['row_weight'].to_numpy(float)
        top, points[pop] = 0, {}
        for label, model, color, marker in [('Before correction', before, ORANGE, 's'), ('Final model', item['model'], BLUE, 'o')]:
            q = model.risk(test, [HORIZON])[:, 0]
            order = np.argsort(q)
            bins = []
            for ix in np.array_split(order, 5):
                result = observed_risk_range(test.iloc[ix].reset_index(drop=True), q[ix], HORIZON, weight[ix], minimum_at_risk=10)
                if result:
                    low, high, predicted = result
                    bins.append((predicted, min(low, high), max(low, high)))
            x, low, high = (100*np.array(v) for v in zip(*bins))
            mid = (low+high)/2
            ax.errorbar(x, mid, yerr=[mid-low, high-mid], color=color, marker=marker, ms=5, lw=1.6, capsize=2, label=label)
            top = max(top, x.max(), high.max())
            points[pop][label] = [{'predicted': a, 'observed_lower': b, 'observed_upper': c} for a, b, c in bins]
        top *= 1.08
        ax.plot([0, top], [0, top], color='#777777', lw=1, ls='--', label='Perfect calibration')
        ax.set_xlim(0, top)
        ax.set_ylim(0, top)
        ax.set_title(NAMES[pop], fontsize=9)
        ax.set_xlabel('Predicted risk at 36 months (%)')
    axes[0].set_ylabel('Observed risk (%), range')
    axes[0].legend(loc='upper left')
    fig.tight_layout()
    finish(fig, 'fig2_calibration.png')


def roc():
    curves = json.loads((OUT/'roc_curves.json').read_text(encoding='utf-8'))
    table = json.loads((OUT/'model_comparison.json').read_text(encoding='utf-8'))
    shown = [('Survival model', BLUE, '-'), ('Logistic regression', ORANGE, '--'),
             ('Random forest', AQUA, '-.'), ('XGBoost', VIOLET, ':')]
    fig, axes = plt.subplots(1, 3, figsize=(10.5, 3.7), sharey=True)
    for ax, pop in zip(axes, POPULATIONS):
        for name, color, style in shown:
            c = curves[pop][name]
            auc = table[pop]['models'][name]['roc_auc']
            ax.plot(c['fpr'], c['tpr'], color=color, ls=style, lw=1.7, label=f'{name}  {auc:.3f}')
        ax.plot([0, 1], [0, 1], color='#999999', lw=.8)
        ax.set_title(NAMES[pop], fontsize=9)
        ax.set_xlabel('False positive rate')
        ax.legend(loc='lower right', fontsize=7.5, title='AUC', title_fontsize=7.5)
        ax.set_aspect('equal')
    axes[0].set_ylabel('True positive rate')
    fig.tight_layout()
    finish(fig, 'fig3_roc.png')


def main():
    config, bundle, frame, mapping = load()
    pipeline(config, bundle, frame)
    calibration(config, bundle, frame, mapping)
    roc()


if __name__ == '__main__':
    main()
