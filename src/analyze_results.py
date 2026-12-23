"""Generate all tables, figures, paired effects from measured run-level data."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
R = ROOT / 'results'
F = R / 'figures'
F.mkdir(exist_ok=True)
METRICS = ['accuracy', 'error', 'balanced_accuracy', 'f1', 'recall', 'precision',
           'roc_auc', 'average_precision', 'log_loss', 'train_seconds']
BASE = 'RealMLP-TD-S'
EXT = ['RealMLP-TD-S', 'RealMLP weighted', 'RealMLP balanced-selection', 'RealMLP weighted+balanced']
COLORS = ['#285A78', '#D89A36', '#5C8E6C', '#A45E70']
SHORT = {'RealMLP-TD-S':'TD-S', 'RealMLP weighted':'Weighted',
         'RealMLP balanced-selection':'BA selection', 'RealMLP weighted+balanced':'Combined',
         'RealMLP no-clip':'No clipping', 'RealMLP standard-scale':'Standard scaling',
         'Logistic regression':'Logistic', 'Random forest':'Random forest'}

def main():
    df = pd.read_csv(R / 'metrics.csv')
    summary = df.groupby(['dataset', 'method'])[METRICS].agg(['mean', 'std'])
    summary.columns = ['_'.join(c) for c in summary.columns]
    summary.reset_index().to_csv(R / 'summary.csv', index=False)
    paired = []
    for dataset, group in df.groupby('dataset'):
        reference = group[group.method == BASE].set_index('seed')
        for method, block in group.groupby('method'):
            block = block.set_index('seed').loc[reference.index]
            for metric in METRICS:
                delta = block[metric] - reference[metric]
                paired.append(dict(dataset=dataset, method=method, metric=metric,
                                   mean_delta=float(delta.mean()), std_delta=float(delta.std(ddof=1)),
                                   n=len(delta)))
    pd.DataFrame(paired).to_csv(R / 'paired_differences.csv', index=False)
    plt.rcParams.update({'font.family':'DejaVu Sans', 'font.size':10,
                         'axes.spines.top':False, 'axes.spines.right':False,
                         'figure.facecolor':'white', 'savefig.facecolor':'white'})
    datasets = ['spambase', 'credit-g']
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.7))
    for ax, dataset in zip(axes, datasets):
        methods = ['Logistic regression', 'Random forest', BASE]
        q = summary.loc[dataset].loc[methods]
        ax.bar(range(3), q['accuracy_mean']*100, yerr=q['accuracy_std']*100,
               color=[COLORS[2], COLORS[1], COLORS[0]], capsize=4, width=.65)
        ax.set_xticks(range(3), [SHORT[x] for x in methods])
        ax.set_title(dataset)
        ax.set_ylabel('Test accuracy (%)')
        ax.set_ylim(0, 105)
        for i, v in enumerate(q['accuracy_mean']*100):
            ax.text(i, v+float(q.iloc[i]['accuracy_std'])*100+2, f'{v:.1f}', ha='center', fontsize=10)
    fig.suptitle('Baseline comparison: mean and sample SD over 3 splits')
    fig.tight_layout()
    fig.savefig(F / 'baseline_accuracy.png', dpi=220)
    plt.close(fig)
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.7))
    methods = [BASE, 'RealMLP no-clip', 'RealMLP standard-scale']
    for ax, dataset in zip(axes, datasets):
        q = summary.loc[dataset].loc[methods]
        ax.bar(range(3), q['error_mean']*100, yerr=q['error_std']*100,
               color=COLORS[:3], capsize=4, width=.65)
        ax.set_xticks(range(3), [SHORT[x] for x in methods])
        ax.set_ylabel('Test error (%) — lower is better')
        ax.set_title(dataset)
        ax.set_ylim(0, max(q['error_mean']+q['error_std'])*100+5)
    fig.suptitle('Controlled preprocessing comparison (no learning-rate re-tuning)')
    fig.tight_layout()
    fig.savefig(F / 'preprocessing_ablation.png', dpi=220)
    plt.close(fig)
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    for ax, dataset in zip(axes, datasets):
        q = summary.loc[dataset].loc[EXT]
        positions = np.arange(4)
        ax.bar(positions-.18, q['balanced_accuracy_mean']*100, width=.36,
               yerr=q['balanced_accuracy_std']*100, capsize=3, color=COLORS[0], label='Balanced accuracy')
        ax.bar(positions+.18, q['recall_mean']*100, width=.36,
               yerr=q['recall_std']*100, capsize=3, color=COLORS[1], label='Positive recall')
        ax.set_xticks(positions, [SHORT[x] for x in EXT], rotation=18)
        ax.set_ylim(0, 105)
        ax.set_ylabel('Test metric (%)')
        ax.set_title(dataset)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, frameon=False, fontsize=9, loc='lower center', ncol=2,
               bbox_to_anchor=(.5, .005))
    fig.suptitle('Class-imbalance adaptation: 2 by 2 controlled experiment')
    fig.tight_layout(rect=(0, .07, 1, 1))
    fig.savefig(F / 'imbalance_extension.png', dpi=220)
    plt.close(fig)
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.5))
    for ax, dataset in zip(axes, datasets):
        for method, color in [(BASE, COLORS[0]), ('RealMLP weighted+balanced', COLORS[1])]:
            safe = method.replace(' ', '_').replace('+', '_and_')
            h = pd.read_csv(R / 'histories' / f'{dataset}_seed0_{safe}.csv')
            ax.plot(h.epoch, h.validation_cross_entropy, color=color, lw=1.1, alpha=.85, label=SHORT[method])
            chosen = int(df[(df.dataset==dataset)&(df.seed==0)&(df.method==method)].iloc[0].best_epoch)
            ax.axvline(chosen, color=color, alpha=.6, ls=':', lw=1)
        ax.set_title(dataset + ' — seed 0')
        ax.set_xlabel('Epoch')
        ax.set_ylabel('Validation cross-entropy')
    axes[0].legend(frameon=False)
    fig.tight_layout()
    fig.savefig(F / 'training_history.png', dpi=220)
    plt.close(fig)
    print(summary.round(4).to_string())

if __name__ == '__main__':
    main()
