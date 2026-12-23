"""Reproduce the paper's TD-S variant, preprocessing ablation, and extension.

Usage: python src/run_experiments.py --seeds 0 1 2
One fixed paired 60/20/20 stratified split per seed; training-only preprocessing.
All choices are pre-specified; test data is used exclusively for final scoring.
"""
from pathlib import Path
import argparse
import contextlib
import csv
import hashlib
import json
import os
import platform
import sys
import time
import warnings
import numpy as np
import pandas as pd
import sklearn
import torch
from sklearn.model_selection import train_test_split
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (accuracy_score, balanced_accuracy_score, f1_score,
                             recall_score, precision_score, roc_auc_score,
                             average_precision_score, log_loss, confusion_matrix)
from models import ROOT, CourseRealMLP, set_seed

METHODS = {
    'RealMLP-TD-S': {},
    'RealMLP no-clip': {'preprocessing': 'no_clip'},
    'RealMLP standard-scale': {'preprocessing': 'standard'},
    'RealMLP weighted': {'weighted': True},
    'RealMLP balanced-selection': {'selection': 'balanced'},
    'RealMLP weighted+balanced': {'weighted': True, 'selection': 'balanced'},
}

def load_data(name):
    if name == 'spambase':
        raw = pd.read_csv(ROOT / 'data' / 'spambase.data', header=None)
        X = raw.iloc[:, :-1].copy()
        X.columns = [f'x{i+1}' for i in range(X.shape[1])]
        y = raw.iloc[:, -1].to_numpy(dtype=np.int64)
    elif name == 'credit-g':
        raw = pd.read_csv(ROOT / 'data' / 'german.data', sep=r'\s+', header=None)
        X = raw.iloc[:, :-1].copy()
        X.columns = [f'x{i+1}' for i in range(X.shape[1])]
        y = (raw.iloc[:, -1].to_numpy() == 2).astype(np.int64)  # 1 = bad credit
    else:
        raise ValueError(name)
    assert X.notna().all().all()
    return X, y

def make_split(y, seed):
    trainval, test = train_test_split(np.arange(len(y)), test_size=0.2,
                                     stratify=y, random_state=seed)
    train, valid = train_test_split(trainval, test_size=0.25,
                                   stratify=y[trainval], random_state=seed)
    assert not (set(train) & set(test) or set(valid) & set(test) or set(train) & set(valid))
    return train, valid, test

def baseline(name, X, seed):
    cat = list(X.select_dtypes(include=['object', 'category', 'string']).columns)
    num = [c for c in X.columns if c not in cat]
    prep = ColumnTransformer([('num', StandardScaler(), num),
                              ('cat', OneHotEncoder(handle_unknown='ignore', sparse_output=False), cat)])
    if name == 'Logistic regression':
        model = LogisticRegression(max_iter=2000, random_state=seed)
    else:
        model = RandomForestClassifier(n_estimators=300, n_jobs=1, random_state=seed)
    return make_pipeline(prep, model)

def score(y, proba):
    positive = proba[:, 1]
    pred = np.argmax(proba, axis=1)
    tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
    return dict(accuracy=accuracy_score(y, pred), error=1-accuracy_score(y, pred),
                balanced_accuracy=balanced_accuracy_score(y, pred),
                f1=f1_score(y, pred, zero_division=0),
                recall=recall_score(y, pred, zero_division=0),
                precision=precision_score(y, pred, zero_division=0),
                roc_auc=roc_auc_score(y, positive),
                average_precision=average_precision_score(y, positive),
                log_loss=log_loss(y, proba, labels=[0, 1]),
                tn=int(tn), fp=int(fp), fn=int(fn), tp=int(tp))

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--seeds', nargs='+', type=int, default=[0, 1, 2])
    parser.add_argument('--datasets', nargs='+', default=['spambase', 'credit-g'])
    parser.add_argument('--methods', nargs='+', default=list(METHODS) + ['Logistic regression', 'Random forest'])
    parser.add_argument('--pilot', action='store_true')
    args = parser.parse_args()
    torch.set_num_threads(2)
    torch.set_num_interop_threads(1)
    torch.use_deterministic_algorithms(True)
    result_dir = ROOT / ('pilot' if args.pilot else 'results')
    result_dir.mkdir(exist_ok=True)
    (result_dir / 'predictions').mkdir(exist_ok=True)
    (result_dir / 'histories').mkdir(exist_ok=True)
    (result_dir / 'checkpoints').mkdir(exist_ok=True)
    environment = dict(python=sys.version, numpy=np.__version__, pandas=pd.__version__,
                       sklearn=sklearn.__version__, torch=torch.__version__,
                       platform=platform.platform(), device='cpu', torch_threads=2,
                       logical_cpus=os.cpu_count(), config=vars(args))
    (result_dir / 'environment.json').write_text(json.dumps(environment, ensure_ascii=False, indent=2), encoding='utf-8')
    rows = []
    specs = []
    if (result_dir / 'metrics.csv').exists():
        rows = pd.read_csv(result_dir / 'metrics.csv').to_dict('records')
    for dataset in args.datasets:
        X, y = load_data(dataset)
        specs.append(dict(dataset=dataset, rows=len(y), numeric=X.select_dtypes(include='number').shape[1],
                          categorical=X.select_dtypes(exclude='number').shape[1],
                          positive_count=int(y.sum()), positive_rate=float(y.mean())))
        for seed in args.seeds:
            it, iv, ie = make_split(y, seed)
            np.savez(result_dir / f'split_{dataset}_{seed}.npz', train=it, validation=iv, test=ie)
            for method in args.methods:
                if any(r['dataset'] == dataset and r['seed'] == seed and r['method'] == method for r in rows):
                    print(f'SKIP completed {dataset} {seed} {method}', flush=True)
                    continue
                set_seed(seed)
                started = time.perf_counter()
                print(f'START {dataset} seed={seed} {method}', flush=True)
                if method in METHODS:
                    model = CourseRealMLP(**METHODS[method]).fit(X.iloc[it], y[it], X.iloc[iv], y[iv])
                else:
                    model = baseline(method, X, seed)
                    model.fit(X.iloc[it], y[it])
                train_seconds = time.perf_counter() - started
                started = time.perf_counter()
                proba = model.predict_proba(X.iloc[ie])
                inference_seconds = time.perf_counter() - started
                assert proba.shape == (len(ie), 2) and np.isfinite(proba).all()
                assert np.allclose(proba.sum(axis=1), 1.0, atol=1e-5)
                row = dict(dataset=dataset, seed=seed, method=method, n_train=len(it),
                           n_valid=len(iv), n_test=len(ie),
                           train_seconds=train_seconds, inference_seconds=inference_seconds,
                           best_epoch=getattr(model, 'best_epoch_', None),
                           n_parameters=getattr(model, 'n_parameters_', None), **score(y[ie], proba))
                safe = method.replace(' ', '_').replace('+', '_and_')
                stem = f'{dataset}_seed{seed}_{safe}'
                pd.DataFrame(dict(row_id=ie, y_true=y[ie], prob_positive=proba[:, 1])).to_csv(
                    result_dir / 'predictions' / f'{stem}.csv', index=False)
                if method in METHODS:
                    pd.DataFrame(model.history_).to_csv(result_dir / 'histories' / f'{stem}.csv', index=False)
                    # State tensors alone are safe and sufficient for inspecting training outcomes.
                    torch.save(model.model_.state_dict(), result_dir / 'checkpoints' / f'{stem}.pt')
                rows.append(row)
                pd.DataFrame(rows).to_csv(result_dir / 'metrics.csv', index=False)
                print('DONE ' + json.dumps(row, ensure_ascii=False), flush=True)
    pd.DataFrame(specs).to_csv(result_dir / 'datasets.csv', index=False)
    print('ALL FINISHED', flush=True)

if __name__ == '__main__':
    main()
