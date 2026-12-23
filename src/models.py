"""Instrumented RealMLP-TD-S and a controlled class-imbalance extension.

Adapted from the author implementation (exact snapshot kept under vendor/).
Baseline architecture, initialization, minibatches, optimizer and schedule match
the author code. Changes: configurable preprocessing/loss/checkpoint criterion;
store best epoch, weights and per-epoch validation history. No test labels used.
"""
from pathlib import Path
import sys
import copy
import random
import numpy as np
import torch
from torch import nn
from torch.utils.data import DataLoader, TensorDataset
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import balanced_accuracy_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'vendor' / 'realmlp_td_s'))
from mlp import ScalingLayer, NTPLinear, SimpleMLP
from preprocessing import CustomOneHotPipeline, RobustScaleSmoothClipTransform

def set_seed(seed):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)

class RobustOnly(RobustScaleSmoothClipTransform):
    def transform(self, X, y=None):
        return self._factors[None, :] * (X - self._median[None, :])

class CourseRealMLP:
    def __init__(self, preprocessing='original', weighted=False,
                 selection='accuracy', epochs=256):
        self.preprocessing = preprocessing
        self.weighted = weighted
        self.selection = selection
        self.epochs = epochs

    def fit(self, X, y, X_val, y_val):
        self.encoder_ = CustomOneHotPipeline().fit(X)
        x_encoded = np.asarray(self.encoder_.transform(X), dtype=np.float64)
        self.scaler_ = (RobustScaleSmoothClipTransform() if self.preprocessing == 'original'
                        else RobustOnly() if self.preprocessing == 'no_clip'
                        else StandardScaler()).fit(x_encoded)
        x = self.scaler_.transform(x_encoded).astype(np.float32)
        xv = self.scaler_.transform(np.asarray(self.encoder_.transform(X_val), dtype=np.float64)).astype(np.float32)
        n_features = x.shape[1]
        n_classes = int(np.max(y)) + 1
        self.model_ = nn.Sequential(
            ScalingLayer(n_features),
            NTPLinear(n_features, 256), nn.SELU(),
            NTPLinear(256, 256), nn.SELU(),
            NTPLinear(256, 256), nn.SELU(),
            NTPLinear(256, n_classes, zero_init=True),
        )
        params = list(self.model_.parameters())
        opt = torch.optim.Adam([dict(params=[params[0]]), dict(params=params[1::2]),
                                dict(params=params[2::2])], betas=(0.9, 0.95))
        y = np.asarray(y, dtype=np.int64)
        yt = torch.as_tensor(y)
        self.class_weights_ = len(y) / (n_classes * np.bincount(y, minlength=n_classes))
        weights = torch.tensor(self.class_weights_, dtype=torch.float32)
        criterion = nn.CrossEntropyLoss(label_smoothing=0.1)
        train_dl = DataLoader(TensorDataset(torch.from_numpy(x), yt), batch_size=min(256, len(y)),
                              shuffle=True, drop_last=True)
        valid_dl = DataLoader(TensorDataset(torch.from_numpy(xv), torch.as_tensor(y_val)),
                              batch_size=max(1, min(1024, len(y_val))), shuffle=False)
        best_metric = float('inf')
        best_state = None
        self.history_ = []
        for epoch in range(self.epochs):
            self.model_.train()
            for batch_idx, (xb, yb) in enumerate(train_dl):
                t = (epoch * len(train_dl) + batch_idx) / (self.epochs * len(train_dl))
                factor = 0.5 - 0.5 * np.cos(2 * np.pi * np.log2(1 + 15 * t))
                lr = 0.04 * factor
                for group, mult in zip(opt.param_groups, (6, 1, 0.1)):
                    group['lr'] = lr * mult
                logits = self.model_(xb)
                if self.weighted:
                    per_sample = torch.nn.functional.cross_entropy(logits, yb,
                                                                  label_smoothing=0.1, reduction='none')
                    loss = (per_sample * weights[yb]).mean()
                else:
                    loss = criterion(logits, yb)
                loss.backward()
                opt.step()
                opt.zero_grad()
            with torch.no_grad():
                logits_val = torch.cat([self.model_(xb) for xb, _ in valid_dl])
                pred_val = logits_val.argmax(dim=-1).numpy()
                if self.selection == 'accuracy':
                    metric = float(np.sum(pred_val != y_val))
                else:
                    metric = 1.0 - balanced_accuracy_score(y_val, pred_val)
                val_ce = torch.nn.functional.cross_entropy(logits_val, torch.as_tensor(y_val)).item()
            self.history_.append({'epoch': epoch + 1, 'selection_loss': metric,
                                  'validation_cross_entropy': val_ce})
            if metric <= best_metric:
                best_metric = metric
                self.best_epoch_ = epoch + 1
                best_state = copy.deepcopy(self.model_.state_dict())
        self.model_.load_state_dict(best_state)
        self.n_features_out_ = n_features
        self.n_parameters_ = sum(p.numel() for p in self.model_.parameters())
        return self

    def predict_proba(self, X):
        x = self.scaler_.transform(np.asarray(self.encoder_.transform(X), dtype=np.float64)).astype(np.float32)
        self.model_.eval()
        with torch.no_grad():
            return self.model_(torch.from_numpy(x)).softmax(dim=-1).numpy()
