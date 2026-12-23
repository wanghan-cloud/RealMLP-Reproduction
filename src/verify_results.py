"""Audit saved predictions, paired splits and 256-epoch checkpoint selection."""
import json
import hashlib
import zipfile
import numpy as np
import pandas as pd
import torch
from torch import nn
from sklearn.preprocessing import StandardScaler
from models import (CourseRealMLP, RobustOnly, CustomOneHotPipeline,
                    RobustScaleSmoothClipTransform, ScalingLayer, NTPLinear)
from run_experiments import ROOT, METHODS, load_data, score

if __name__ == '__main__':
    torch.set_num_threads(2)
    R = ROOT / 'results'
    df = pd.read_csv(R / 'metrics.csv')
    assert len(df) == 48 and not df.duplicated(['dataset','seed','method']).any()
    assert df.groupby(['dataset','method']).size().eq(3).all()
    max_gap = 0.0
    checkpoint_gap = 0.0
    checked_checkpoints = 0
    provenance = json.loads((ROOT/'sources/standalone_manifest.json').read_text())['files']
    provenance += json.loads((ROOT/'data/sources.json').read_text())
    for item in provenance:
        relative = item['file'].replace('\\', '/')
        assert hashlib.sha256((ROOT/relative).read_bytes()).hexdigest() == item['sha256']
    for raw in ['spambase.data','german.data']:
        with zipfile.ZipFile(ROOT/'data'/(raw+'.zip')) as z:
            member = next(x for x in z.namelist() if x.rsplit('/',1)[-1] == raw)
            assert z.read(member) == (ROOT/'data'/raw).read_bytes()
    for row in df.to_dict('records'):
        dataset, seed, method = row['dataset'], int(row['seed']), row['method']
        X, y = load_data(dataset)
        split = np.load(R / f'split_{dataset}_{seed}.npz')
        tr, va, te = [split[k] for k in ('train', 'validation', 'test')]
        assert len(set(tr) | set(va) | set(te)) == len(y)
        assert not (set(tr)&set(te) or set(tr)&set(va) or set(va)&set(te))
        safe = method.replace(' ', '_').replace('+', '_and_')
        stem = f'{dataset}_seed{seed}_{safe}'
        pred = pd.read_csv(R / 'predictions' / f'{stem}.csv')
        assert np.array_equal(pred.row_id.to_numpy(), te)
        assert np.array_equal(pred.y_true.to_numpy(), y[te])
        p = pred.prob_positive.to_numpy()
        recomputed = score(y[te], np.column_stack([1-p, p]))
        # Original two-column float32 softmax can sum to 1 +/- 1e-7.
        # Reconstructing column 0 from saved positive probabilities slightly
        # changes log-loss only; classification and ranking metrics must agree.
        for metric, value in recomputed.items():
            gap = abs(value - row[metric])
            assert gap < (1e-6 if metric == 'log_loss' else 1e-10), (stem, metric, gap)
            max_gap = max(max_gap, gap)
        if method in METHODS:
            h = pd.read_csv(R / 'histories' / f'{stem}.csv')
            assert len(h) == 256 and h.epoch.tolist() == list(range(1,257))
            chosen = int(h.loc[h.selection_loss == h.selection_loss.min(), 'epoch'].max())
            assert chosen == int(row['best_epoch'])
            # Refit preprocessing on the saved TRAIN split, restore saved tensors,
            # then independently match probabilities in the prediction artifact.
            model = CourseRealMLP(**METHODS[method])
            model.encoder_ = CustomOneHotPipeline().fit(X.iloc[tr])
            encoded = np.asarray(model.encoder_.transform(X.iloc[tr]), dtype=np.float64)
            model.scaler_ = (RobustScaleSmoothClipTransform() if model.preprocessing == 'original'
                             else RobustOnly() if model.preprocessing == 'no_clip'
                             else StandardScaler()).fit(encoded)
            nf = encoded.shape[1]
            model.model_ = nn.Sequential(
                ScalingLayer(nf), NTPLinear(nf,256), nn.SELU(),
                NTPLinear(256,256), nn.SELU(), NTPLinear(256,256), nn.SELU(),
                NTPLinear(256,2,zero_init=True))
            state = torch.load(R/'checkpoints'/f'{stem}.pt', map_location='cpu', weights_only=True)
            assert all(torch.isfinite(x).all() for x in state.values())
            model.model_.load_state_dict(state, strict=True)
            restored = model.predict_proba(X.iloc[te])[:,1]
            g = float(np.max(np.abs(restored-p)))
            assert g < 1e-7, (stem,'checkpoint probability mismatch',g)
            checkpoint_gap = max(checkpoint_gap,g)
            checked_checkpoints += 1
    author_check = json.loads((R / 'author_equivalence.json').read_text())
    assert author_check['passed']
    audit = dict(passed=True, experiment_runs=len(df), neural_network_runs=int(df.method.isin(METHODS).sum()),
                 datasets=2, split_seeds=[0,1,2], max_metric_recomputation_gap=max_gap,
                 author_equivalence=author_check, split_disjoint=True, checkpoints_valid=True,
                 checked_checkpoints=checked_checkpoints, checkpoint_prediction_gap=checkpoint_gap,
                 source_hashes_valid=True, raw_data_matches_source_zip=True)
    (R / 'verification.json').write_text(json.dumps(audit, indent=2), encoding='utf-8')
    print(json.dumps(audit, indent=2))
