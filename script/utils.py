"""Fungsi bersama: model, SMOTE-ENN, seleksi SHAP, metrik, dan pencatatan lingkungan."""
import json
import platform
import sys
import time
from importlib import metadata

import numpy as np
import pandas as pd
import shap
from imblearn.combine import SMOTEENN
from imblearn.over_sampling import SMOTE
from imblearn.under_sampling import EditedNearestNeighbours
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.metrics import (accuracy_score, average_precision_score, balanced_accuracy_score,
                             confusion_matrix, f1_score, matthews_corrcoef, precision_score,
                             recall_score, roc_auc_score)
from xgboost import XGBClassifier

from config import N_JOBS, OUT, ROOT, SEED, SHAP_CUM, SHAP_PER_CLASS, THRESHOLD, split_path

PINNED = ["pandas", "numpy", "pyarrow", "scikit-learn", "imbalanced-learn", "xgboost", "shap", "scipy", "matplotlib"]


def make_model(name):
    """Hyperparameter ditulis eksplisit (sama dengan default library); tidak ada tuning."""
    if name == "RF":
        return RandomForestClassifier(n_estimators=100, max_features="sqrt", random_state=SEED, n_jobs=N_JOBS)
    return XGBClassifier(n_estimators=100, max_depth=6, learning_rate=0.3, tree_method="hist",
                         random_state=SEED, n_jobs=N_JOBS)


def make_resampler():
    """SMOTE menambah sampel sintetis kelas minoritas, lalu ENN membuang sampel yang tetangganya beda kelas."""
    return SMOTEENN(smote=SMOTE(k_neighbors=5, random_state=SEED),
                    enn=EditedNearestNeighbours(sampling_strategy="all", n_neighbors=3, n_jobs=N_JOBS),
                    random_state=SEED)


def fit_config(model_name, X, y, feats, smoteenn):
    """Latih satu konfigurasi HANYA dari data latih yang diberikan. Imputer dan SMOTE-ENN di-fit di sini."""
    t0 = time.perf_counter()
    imp = SimpleImputer(strategy="median", keep_empty_features=True).fit(X[feats])
    Xt, yt = imp.transform(X[feats]), y.to_numpy()
    info = {"n_train": len(yt), "benign_train": int((yt == 0).sum()), "mirai_train": int((yt == 1).sum())}
    if smoteenn:
        Xt, yt = make_resampler().fit_resample(Xt, yt)
        info.update(n_after_resample=len(yt), benign_after=int((yt == 0).sum()), mirai_after=int((yt == 1).sum()))
    model = make_model(model_name).fit(Xt, yt)
    info["fit_time_s"] = round(time.perf_counter() - t0, 1)
    return imp, model, info


def predict_proba(imp, model, X, feats):
    """RF diprediksi dengan n_jobs=1: dengan banyak thread, urutan penjumlahan probabilitas pohon tidak tetap
    sehingga probabilitas bisa berbeda sangat sedikit antar run."""
    if isinstance(model, RandomForestClassifier):
        model.set_params(n_jobs=1)
    return model.predict_proba(imp.transform(X[feats]))[:, 1]


def shap_select(model, imp, X, y, feats):
    """Ranking fitur dengan mean |SHAP| pada sampel acak data latih asli, lalu ambil fitur teratas
    sampai kumulatifnya >= SHAP_CUM. Model yang dipakai adalah model full_none dari data latih yang sama."""
    rng = np.random.RandomState(SEED)
    yv = y.to_numpy()
    idx = np.concatenate([rng.choice(np.flatnonzero(yv == c), min(SHAP_PER_CLASS, int((yv == c).sum())), replace=False)
                          for c in (0, 1)])
    sv = shap.TreeExplainer(model).shap_values(imp.transform(X.iloc[idx][feats]), check_additivity=False)
    if isinstance(sv, list):          # format lama: [kelas0, kelas1]
        sv = sv[1]
    sv = np.asarray(sv)
    if sv.ndim == 3:                  # RF: (baris, fitur, kelas) -> ambil kelas Mirai
        sv = sv[:, :, 1]
    ranking = pd.Series(np.abs(sv).mean(axis=0), index=feats).sort_values(ascending=False)
    share = ranking.cumsum() / ranking.sum()
    k = int((share < SHAP_CUM).sum()) + 1
    return list(ranking.index[:k]), ranking


def metrics(y_true, proba, thr=THRESHOLD):
    """Kelas positif = Mirai (1). FN = Mirai yang lolos, kesalahan paling berbahaya."""
    y_true = np.asarray(y_true)
    y_pred = (np.asarray(proba) >= thr).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    two = len(np.unique(y_true)) == 2
    return {"accuracy": accuracy_score(y_true, y_pred),
            "precision": precision_score(y_true, y_pred, zero_division=0),
            "recall": recall_score(y_true, y_pred, zero_division=0),
            "f1": f1_score(y_true, y_pred, zero_division=0),
            "f1_macro": f1_score(y_true, y_pred, average="macro", zero_division=0),
            "balanced_acc": balanced_accuracy_score(y_true, y_pred),
            "mcc": matthews_corrcoef(y_true, y_pred),
            "roc_auc": roc_auc_score(y_true, proba) if two else np.nan,
            "pr_auc": average_precision_score(y_true, proba) if two else np.nan,
            "tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp), "total_error": int(fp + fn)}


def hash_metrics(pred):
    """Metrik per sampel malware: satu hash = rata-rata probabilitas semua flow-nya."""
    h = pred.groupby("hash").agg(y_true=("y_true", "first"), proba=("proba", "mean"))
    return metrics(h.y_true, h.proba)


def load_features(arch):
    return json.loads(split_path(arch).read_text())["features"]


def check_env():
    """Hentikan program kalau versi library tidak sama dengan requirements.txt (split bisa berbeda antar versi)."""
    pins = dict(line.strip().split("==") for line in (ROOT / "requirements.txt").read_text().splitlines()
                if "==" in line)
    found = {p: metadata.version(p) for p in PINNED}
    wrong = {p: (found[p], pins[p]) for p in PINNED if found[p] != pins.get(p)}
    if wrong:
        sys.exit(f"Versi library tidak sesuai requirements.txt (terpasang, seharusnya): {wrong}\n"
                 f"Jalankan dengan interpreter yang benar, lihat docs/04_cara_menjalankan.md")
    path = OUT / "reproducibility" / "env.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    json.dump({"python": sys.version, "platform": platform.platform(), "seed": SEED, "libraries": found},
              open(path, "w"), indent=1)
