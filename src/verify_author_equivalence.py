"""Meaningful check: baseline adaptation vs untouched author implementation."""
import json
import time
import numpy as np
import torch
from models import ROOT, CourseRealMLP, set_seed
from run_experiments import load_data, make_split
from mlp import Standalone_RealMLP_TD_S_Classifier

if __name__ == '__main__':
    (ROOT / 'results').mkdir(exist_ok=True)
    torch.set_num_threads(2)
    torch.set_num_interop_threads(1)
    torch.use_deterministic_algorithms(True)
    X, y = load_data('credit-g')
    it, iv, ie = make_split(y, 0)
    start = time.perf_counter()
    set_seed(0)
    author = Standalone_RealMLP_TD_S_Classifier()
    author.fit(X.iloc[it], y[it], X.iloc[iv], y[iv])
    expected = author.predict_proba(X.iloc[ie])
    set_seed(0)
    ours = CourseRealMLP().fit(X.iloc[it], y[it], X.iloc[iv], y[iv])
    actual = ours.predict_proba(X.iloc[ie])
    gap = float(np.max(np.abs(expected - actual)))
    passed = bool(np.allclose(expected, actual, atol=1e-7, rtol=1e-6))
    result = dict(check='baseline vs pinned author implementation', dataset='credit-g', seed=0,
                  epochs=256, max_absolute_probability_difference=gap, passed=passed,
                  elapsed_seconds=time.perf_counter() - start)
    (ROOT / 'results' / 'author_equivalence.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps(result), flush=True)
    assert passed, result
