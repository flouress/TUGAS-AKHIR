"""Tahap 03: validasi silang 3 fold di data latih, 8 konfigurasi per arsitektur.

Konfigurasi = model (RF, XGB) x fitur (full, shap) x resampling (none, smoteenn).
Pencegahan kebocoran di setiap fold:
- imputer median, seleksi SHAP, dan SMOTE-ENN di-fit ulang pada bagian latih fold itu saja;
- fold validasi tidak pernah di-resample dan tidak dipakai untuk memilih fitur;
- file test terkunci tidak dibaca sama sekali.
Hasil per fold disimpan begitu selesai, jadi script bisa dihentikan dan dilanjutkan.

Pemakaian: python script/03_cv.py --arch ARM   (atau --arch all)
"""
import argparse
import json

import pandas as pd

from config import ARCHS, HASH_COL, MODELS, N_FOLDS, OUT, SETTINGS, THRESHOLD, train_path
from utils import check_env, fit_config, load_features, metrics, predict_proba, shap_select


def run_fold(arch, k, data, feats):
    parts = OUT / arch / "cv" / "parts"
    parts.mkdir(parents=True, exist_ok=True)
    done = parts / f"fold{k}_pred.parquet"            # ditulis paling akhir = penanda fold selesai
    if done.exists():
        print(f"[{arch}] fold {k} sudah ada, dilewati")
        return
    tr, va = data[data.fold != k], data[data.fold == k]
    assert not set(tr.group) & set(va.group), "grup bocor antara latih dan validasi"
    print(f"[{arch}] fold {k}: latih {len(tr):,} baris, validasi {len(va):,} baris")

    met, pred, selected = [], [], {}
    for m in MODELS:
        shap_feats = None
        for fs, rs in SETTINGS:
            use = feats if fs == "full" else shap_feats
            imp, model, info = fit_config(m, tr, tr.label, use, rs == "smoteenn")
            p = predict_proba(imp, model, va, use)
            if (fs, rs) == ("full", "none"):
                shap_feats, ranking = shap_select(model, imp, tr, tr.label, feats)
                selected[m] = {"features": shap_feats, "mean_abs_shap": ranking.round(6).to_dict()}
            cfg = f"{fs}_{rs}_{m}"
            met.append({"arch": arch, "fold": k, "config": cfg, "model": m, "features": fs, "resampling": rs,
                        "n_features": len(use), **info, **metrics(va.label, p)})
            pred.append(pd.DataFrame({"arch": arch, "fold": k, "config": cfg, "hash": va[HASH_COL].values,
                                      "group": va.group.values, "y_true": va.label.values, "proba": p,
                                      "y_pred": (p >= THRESHOLD).astype("int8")}))
            print(f"  {cfg:20s} f1_macro {met[-1]['f1_macro']:.4f}  FN {met[-1]['fn']:>6}  FP {met[-1]['fp']:>6}"
                  f"  ({info['fit_time_s']} s)")

    json.dump(selected, open(parts / f"fold{k}_shap.json", "w"), indent=1)
    pd.DataFrame(met).to_csv(parts / f"fold{k}_metrics.csv", index=False)
    pd.concat(pred).to_parquet(done, index=False)


def combine(arch):
    out = OUT / arch / "cv"
    met = pd.concat(pd.read_csv(out / "parts" / f"fold{k}_metrics.csv") for k in range(N_FOLDS))
    met.to_csv(out / "metrics_folds.csv", index=False)
    pd.concat(pd.read_parquet(out / "parts" / f"fold{k}_pred.parquet") for k in range(N_FOLDS)) \
        .to_parquet(out / "oof_predictions.parquet", index=False)
    num = met.drop(columns=["arch", "fold", "model", "features", "resampling"]).groupby("config")
    summary = num.mean().add_suffix("_mean").join(num.std().add_suffix("_std"))
    summary.insert(0, "arch", arch)
    summary.to_csv(out / "summary.csv")
    print(summary[["f1_macro_mean", "f1_macro_std", "fn_mean", "fp_mean"]].round(4).to_string())


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--arch", required=True, choices=ARCHS + ["all"])
    args = ap.parse_args()
    check_env()
    for a in ARCHS if args.arch == "all" else [args.arch]:
        data, feats = pd.read_parquet(train_path(a)), load_features(a)
        for k in range(N_FOLDS):
            run_fold(a, k, data, feats)
        combine(a)
        del data
