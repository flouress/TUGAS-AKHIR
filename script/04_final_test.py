"""Tahap 04: latih 8 model final pada SELURUH data latih, lalu evaluasi SEKALI pada test terkunci.

Ini satu-satunya script yang boleh membaca test.parquet.
- Semua model dilatih dan disimpan lebih dulu; test baru dibaca setelah itu.
- Seleksi SHAP final dihitung dari seluruh data latih (tidak memakai test).
- Test tidak di-resample dan ambang tetap 0,5.
- Kalau hasil test sudah ada, script berhenti. Test hanya dipakai sekali.

Pemakaian: python script/04_final_test.py --arch ARM   (atau --arch all)
"""
import argparse
import json
import time

import joblib
import pandas as pd

from config import ARCHS, HASH_COL, MODELS, OUT, SETTINGS, THRESHOLD, test_path, train_path
from utils import check_env, fit_config, hash_metrics, load_features, metrics, predict_proba, shap_select


def train_final(arch, out):
    tr, feats = pd.read_parquet(train_path(arch)), load_features(arch)
    (out / "models").mkdir(parents=True, exist_ok=True)
    selected, infos = {}, {}
    for m in MODELS:
        shap_feats = None
        for fs, rs in SETTINGS:
            cfg = f"{fs}_{rs}_{m}"
            path = out / "models" / f"{cfg}.joblib"
            use = feats if fs == "full" else shap_feats
            if path.exists():                                   # lanjutkan kalau sempat terhenti
                imp, model, use, infos[cfg] = joblib.load(path)
            else:
                imp, model, infos[cfg] = fit_config(m, tr, tr.label, use, rs == "smoteenn")
                joblib.dump((imp, model, use, infos[cfg]), path, compress=3)
            if (fs, rs) == ("full", "none"):
                shap_feats, ranking = shap_select(model, imp, tr, tr.label, feats)
                selected[m] = {"features": shap_feats, "mean_abs_shap": ranking.round(6).to_dict()}
            print(f"[{arch}] model final {cfg}: {len(use)} fitur, {infos[cfg]['fit_time_s']} s")
    json.dump(selected, open(out / "shap_features_final.json", "w"), indent=1)
    return set(tr[HASH_COL]), infos


def evaluate(arch):
    out = OUT / arch / "test"
    if (out / "test_metrics.csv").exists():
        print(f"[{arch}] test sudah pernah dievaluasi. Test hanya dipakai sekali, jadi tidak dijalankan ulang.")
        return
    train_hashes, infos = train_final(arch, out)

    te = pd.read_parquet(test_path(arch))                     # test dibaca di sini, setelah semua model selesai
    assert not train_hashes & set(te[HASH_COL]), "hash test muncul di data latih"
    met, met_hash, pred = [], [], []
    for m in MODELS:
        for fs, rs in SETTINGS:
            cfg = f"{fs}_{rs}_{m}"
            path = out / "models" / f"{cfg}.joblib"
            imp, model, use, _ = joblib.load(path)
            t0 = time.perf_counter()
            p = predict_proba(imp, model, te, use)
            cost = {"infer_ms_per_1000_rows": round(1000 * 1000 * (time.perf_counter() - t0) / len(te), 2),
                    "model_file_mb": round(path.stat().st_size / 1e6, 2)}   # deskriptif saja
            row = {"arch": arch, "config": cfg, "model": m, "features": fs, "resampling": rs, "n_features": len(use)}
            met.append({**row, **infos[cfg], **cost, **metrics(te.label, p)})
            pr = pd.DataFrame({"arch": arch, "config": cfg, "hash": te[HASH_COL].values, "group": te.group.values,
                               "y_true": te.label.values, "proba": p, "y_pred": (p >= THRESHOLD).astype("int8")})
            met_hash.append({**row, **hash_metrics(pr)})
            pred.append(pr)
            print(f"  {cfg:20s} f1_macro {met[-1]['f1_macro']:.4f}  FN {met[-1]['fn']:>6}  FP {met[-1]['fp']:>6}")

    pd.concat(pred).to_parquet(out / "test_predictions.parquet", index=False)
    pd.DataFrame(met_hash).to_csv(out / "test_metrics_per_hash.csv", index=False)
    pd.DataFrame(met).to_csv(out / "test_metrics.csv", index=False)   # paling akhir = penanda selesai


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--arch", required=True, choices=ARCHS + ["all"])
    args = ap.parse_args()
    check_env()
    for a in ARCHS if args.arch == "all" else [args.arch]:
        evaluate(a)
