"""Tahap 08 (tambahan, post hoc): kestabilan efek RQ1 dan RQ3 terhadap pembagian fold CV group-aware lain.

Permintaan dosen: "uji kestabilan dengan beberapa seed/pembagian group-aware tambahan, jika memungkinkan".
Versi ringan yang dikerjakan di sini:
- Hanya data latih yang dibaca. File test terkunci dan split.json resmi (seed 42) tidak diubah.
- Yang diganti hanya seed pembagian 3 fold validasi (StratifiedGroupKFold pada grup non-dominan). Grup dominan
  tetap di data latih, dan grup tidak pernah terbelah antar fold. Seed model dan seed sampel SHAP tetap 42.
- Hanya konfigurasi tanpa resampling (full/shap x RF/XGB). SMOTE-ENN (sekitar 600 detik per konfigurasi) tidak diulang,
  jadi kestabilan RQ2 tidak diuji di sini.
Keluaran: output/robustness/cv_<arsitektur>_seed<s>.csv, output/tables/tab13_seed_stabilitas.csv (per seed) dan
tab13b_ringkasan_seed.csv (rentang antar seed, seed resmi 42 ikut). Dapat dilanjutkan: bagian yang sudah ada dilewati.

Pemakaian: python script/08_seed_fold_tambahan.py
"""
import json

import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold

from config import ARCHS, MODELS, N_FOLDS, OUT, SEED, split_path, train_path
from utils import check_env, fit_config, load_features, metrics, predict_proba, shap_select

EXTRA_SEEDS = [7, 11, 23]                         # seed pembagian fold tambahan (seed resmi = 42)
KEEP = ["f1_macro", "fn", "fp"]
RAW = OUT / "robustness"


def assign_folds(tr, dominant, seed):
    """Nomor fold 0-2 untuk grup non-dominan; -1 untuk grup dominan (selalu ikut latih), sama seperti tahap 02."""
    fold = np.full(len(tr), -1, dtype=np.int8)
    cand = np.flatnonzero(~tr.group.isin(dominant))
    sub = tr.iloc[cand]
    sgkf = StratifiedGroupKFold(n_splits=N_FOLDS, shuffle=True, random_state=seed)
    for k, (_, va) in enumerate(sgkf.split(sub, sub.label, sub.group)):
        fold[cand[va]] = k
    return fold


def run(arch, seed, tr, feats, dominant):
    out = RAW / f"cv_{arch}_seed{seed}.csv"
    if out.exists():
        print(f"[{arch}] seed {seed} sudah ada, dilewati")
        return
    fold = assign_folds(tr, dominant, seed)
    rows = []
    for k in range(N_FOLDS):
        trn, va = tr[fold != k], tr[fold == k]
        assert not set(trn.group) & set(va.group), "grup bocor antara latih dan validasi"
        for m in MODELS:
            shap_feats = None
            for fs in ("full", "shap"):               # full dulu: modelnya dipakai untuk memilih fitur SHAP
                use = feats if fs == "full" else shap_feats
                imp, model, _ = fit_config(m, trn, trn.label, use, False)
                p = predict_proba(imp, model, va, use)
                if fs == "full":
                    shap_feats, _ = shap_select(model, imp, trn, trn.label, feats)
                met = metrics(va.label, p)
                rows.append({"arch": arch, "seed": seed, "fold": k, "model": m, "features": fs,
                             **{x: met[x] for x in KEEP}})
        print(f"[{arch}] seed {seed} fold {k} selesai", flush=True)
    RAW.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(out, index=False)


def effects(d):
    """Selisih berpasangan per fold, aturan indikasi deskriptif sama dengan tahap 05 (|rata-rata| > SD)."""
    rows = []
    for (arch, seed), g in d.groupby(["arch", "seed"]):
        specs = [("RQ1: XGB - RF, semua fitur", g[g.features == "full"], "model", "XGB", "RF"),
                 ("RQ3: SHAP - semua fitur, RF", g[g.model == "RF"], "features", "shap", "full"),
                 ("RQ3: SHAP - semua fitur, XGB", g[g.model == "XGB"], "features", "shap", "full")]
        for name, sub, col, new, ref in specs:
            delta = sub[sub[col] == new].set_index("fold")[KEEP] - sub[sub[col] == ref].set_index("fold")[KEEP]
            for m in KEEP:
                mean, std = delta[m].mean(), delta[m].std()
                rows.append({"efek": name, "arch": arch, "seed": seed, "metrik": m, "selisih_rata2": round(mean, 4),
                             "std_selisih": round(std, 4), "indikasi": bool(abs(mean) > std)})
    return pd.DataFrame(rows)


def summarize():
    # hanya seed yang sudah selesai untuk SEMUA arsitektur, supaya perbandingan antar arsitektur setara
    done = [s for s in EXTRA_SEEDS if all((RAW / f"cv_{a}_seed{s}.csv").exists() for a in ARCHS)]
    if not done:
        print("Belum ada seed yang selesai untuk semua arsitektur.")
        return
    print("Seed tambahan yang diringkas:", done)
    extra = pd.concat(pd.read_csv(RAW / f"cv_{a}_seed{s}.csv") for a in ARCHS for s in done)
    official = pd.concat(pd.read_csv(OUT / a / "cv" / "metrics_folds.csv") for a in ARCHS)
    official = official[official.resampling == "none"].assign(seed=SEED)[extra.columns]
    eff = effects(pd.concat([official, extra]))
    eff.to_csv(OUT / "tables" / "tab13_seed_stabilitas.csv", index=False)
    g = eff.groupby(["efek", "arch", "metrik"])
    summ = g.agg(n_seed=("seed", "size"), seed_indikasi=("indikasi", "sum"), min_selisih=("selisih_rata2", "min"),
                 max_selisih=("selisih_rata2", "max"),
                 arah_sama=("selisih_rata2", lambda s: bool((s > 0).all() or (s < 0).all()))).reset_index()
    summ.to_csv(OUT / "tables" / "tab13b_ringkasan_seed.csv", index=False)
    print(summ[summ.metrik == "f1_macro"].to_string(index=False))


if __name__ == "__main__":
    check_env()
    for s in EXTRA_SEEDS:                             # per seed: satu seed selesai untuk semua arsitektur lebih dulu
        for a in ARCHS:
            if (RAW / f"cv_{a}_seed{s}.csv").exists():
                print(f"[{a}] seed {s} sudah ada, dilewati")
                continue
            tr = pd.read_parquet(train_path(a))
            dominant = set(json.loads(split_path(a).read_text())["dominant_groups"])
            run(a, s, tr, load_features(a), dominant)
            del tr
        summarize()                                   # ringkasan diperbarui tiap seed selesai
