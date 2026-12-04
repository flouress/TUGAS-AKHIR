"""Tahap 09 (tambahan, post hoc): angka untuk tabel tambahan pada revisi naskah.

Hanya memakai data bersih dan data latih (data/processed/<ARCH>/clean.parquet), split.json, hasil CV
(metrics_folds.csv), dan prediksi test yang sudah tersimpan oleh tahap 04. Tidak melatih model dan tidak membaca
berkas test.parquet. Dibuat setelah hasil test terlihat, sehingga statusnya deskriptif.

Keluaran (output/tables):
  tab14_ukuran_grup.csv        jumlah grup menurut banyaknya hash di dalam grup, per kelas dan arsitektur
  tab15_grup_dominan.csv       karakteristik grup dominan (jumlah baris, vektor fitur unik, median flow per hash)
  tab16_flow_per_hash.csv      median, Q1, Q3, minimum, maksimum flow per hash per kelas (seluruh data bersih)
  tab17_rentang_fold_selisih.csv  rata-rata, SD, minimum, maksimum selisih F1 Macro antar tiga fold (efek RQ1 sampai RQ3)
  tab18_transisi_rf_xgb.csv    keputusan per hash RF dan XGB di test (semua fitur, tanpa resampling) dan bootstrap
                               berpasangan atas hash (1000 ulangan, seed 42)

Pemakaian: python script/09_analisis_revisi.py   (butuh data/processed dari tahap 01 dan 02)
"""
import json

import numpy as np
import pandas as pd

from config import ARCHS, HASH_COL, OUT, SEED, clean_path, split_path
from utils import check_env

B = 1000                                           # ulangan bootstrap berpasangan
EFEK = [("RQ1 XGB-RF, semua fitur, tanpa resampling", "full_none_XGB", "full_none_RF"),
        ("RQ1 XGB-RF, semua fitur, SMOTE-ENN", "full_smoteenn_XGB", "full_smoteenn_RF"),
        ("RQ2 SMOTE-ENN, RF, semua fitur", "full_smoteenn_RF", "full_none_RF"),
        ("RQ2 SMOTE-ENN, XGB, semua fitur", "full_smoteenn_XGB", "full_none_XGB"),
        ("RQ3 SHAP, RF, tanpa resampling", "shap_none_RF", "full_none_RF"),
        ("RQ3 SHAP, XGB, tanpa resampling", "shap_none_XGB", "full_none_XGB"),
        ("RQ3 SHAP, RF, SMOTE-ENN", "shap_smoteenn_RF", "full_smoteenn_RF"),
        ("RQ3 SHAP, XGB, SMOTE-ENN", "shap_smoteenn_XGB", "full_smoteenn_XGB")]


def data_bersih():
    """Ukuran grup, grup dominan, dan flow per hash dari data bersih (sebelum pembagian, tanpa berkas test)."""
    grup, dom, flow = [], [], []
    for a in ARCHS:
        c = pd.read_parquet(clean_path(a))
        feats = [x for x in c.columns if x not in (HASH_COL, "group", "label")]
        c["vec"] = c.groupby(feats, dropna=False, sort=False).ngroup()             # kesamaan nilai penuh
        dominan = set(json.loads(split_path(a).read_text())["dominant_groups"])
        g = c.groupby("group").agg(label=("label", "first"), hashes=(HASH_COL, "nunique"))
        h = c.groupby(HASH_COL).agg(label=("label", "first"), n=("label", "size"))
        for lab, nama in ((0, "Benign"), (1, "Mirai")):
            s = g[g.label == lab].hashes
            grup.append({"arch": a, "kelas": nama, "grup": len(s), "satu_hash": int((s == 1).sum()), "dua_hash": int((s == 2).sum()),
                         "tiga_sampai_lima_hash": int(((s >= 3) & (s <= 5)).sum()), "lebih_dari_lima_hash": int((s > 5).sum()),
                         "hash_terbanyak": int(s.max())})
            n = h[h.label == lab].n
            flow.append({"arch": a, "kelas": nama, "hash": len(n), "median": n.median(), "q1": n.quantile(.25), "q3": n.quantile(.75),
                         "min": int(n.min()), "maks": int(n.max())})
        d, nd = c[c.group.isin(dominan)], c[(~c.group.isin(dominan)) & (c.label == 1)]
        ph, phn = d.groupby(HASH_COL).size(), nd.groupby(HASH_COL).size()
        dom.append({"arch": a, "grup_dominan": len(dominan), "hash": int(d[HASH_COL].nunique()), "baris": len(d),
                    "vektor_unik": int(d.vec.nunique()), "baris_per_vektor_unik": round(len(d) / d.vec.nunique(), 2),
                    "median_flow_per_hash": float(ph.median()), "hash_terbesar_persen_baris": round(100 * ph.max() / len(d), 1),
                    "mirai_nondominan_median_flow_per_hash": float(phn.median()),
                    "mirai_nondominan_baris_per_vektor_unik": round(len(nd) / nd.vec.nunique(), 2)})
    return pd.DataFrame(grup), pd.DataFrame(dom), pd.DataFrame(flow).round(2)


def rentang_fold():
    """Selisih F1 Macro per fold untuk delapan efek; angka rata-rata dan SD harus sama dengan tab4."""
    rows = []
    for a in ARCHS:
        pv = pd.read_csv(OUT / a / "cv" / "metrics_folds.csv").pivot(index="fold", columns="config", values="f1_macro")
        for nama, x, y in EFEK:
            d = (pv[x] - pv[y]).to_numpy()
            rows.append({"efek": nama, "arch": a, "rata_rata": d.mean(), "sd": d.std(ddof=1), "min": d.min(), "maks": d.max()})
    return pd.DataFrame(rows).round(4)


def f1_macro(tn, fp, fn, tp):
    return (2 * tp / np.maximum(2 * tp + fp + fn, 1) + 2 * tn / np.maximum(2 * tn + fn + fp, 1)) / 2


def transisi():
    """Keputusan per hash RF vs XGB (ambang 0,5) dan bootstrap berpasangan: satu hash membawa semua flow-nya."""
    pred = pd.concat(pd.read_parquet(OUT / a / "test" / "test_predictions.parquet") for a in ARCHS)
    rng, rows = np.random.default_rng(SEED), []
    for a in ARCHS:
        P = {}
        for cfg in ("full_none_RF", "full_none_XGB"):
            p = pred[(pred.arch == a) & (pred.config == cfg)]
            h = p.groupby("hash").agg(y=("y_true", "first"), pr=("proba", "mean"))
            h["pred"] = (h.pr >= 0.5).astype(int)
            c = p.assign(tn=(p.y_true == 0) & (p.y_pred == 0), fp=(p.y_true == 0) & (p.y_pred == 1),
                         fn=(p.y_true == 1) & (p.y_pred == 0), tp=(p.y_true == 1) & (p.y_pred == 1)).groupby("hash")[["tn", "fp", "fn", "tp"]].sum()
            P[cfg] = (h, c)
        hr, cr = P["full_none_RF"]
        hx, cx = P["full_none_XGB"]
        hx, cx = hx.loc[hr.index], cx.loc[cr.index]
        mir = hr.y == 1
        lr, lx = ((hr.pred == 0) & mir).to_numpy(float), ((hx.pred == 0) & mir).to_numpy(float)   # hash Mirai lolos
        idx = rng.integers(0, len(hr), size=(B, len(hr)))
        dm = (lx[idx] - lr[idx]).sum(axis=1)
        tr, tx = cr.to_numpy(float)[idx].sum(axis=1), cx.to_numpy(float)[idx].sum(axis=1)
        df1 = f1_macro(*tx.T) - f1_macro(*tr.T)
        est = f1_macro(*cx.to_numpy(float).sum(axis=0)) - f1_macro(*cr.to_numpy(float).sum(axis=0))
        rows.append({"arch": a, "hash_mirai": int(mir.sum()),
                     "lolos_keduanya": int(((hr.pred == 0) & (hx.pred == 0) & mir).sum()),
                     "lolos_RF_saja": int(((hr.pred == 0) & (hx.pred == 1) & mir).sum()),
                     "lolos_XGB_saja": int(((hr.pred == 1) & (hx.pred == 0) & mir).sum()),
                     "terdeteksi_keduanya": int(((hr.pred == 1) & (hx.pred == 1) & mir).sum()),
                     "benign_salah_keduanya": int(((hr.pred == 1) & (hx.pred == 1) & ~mir).sum()),
                     "benign_salah_RF_saja": int(((hr.pred == 1) & (hx.pred == 0) & ~mir).sum()),
                     "benign_salah_XGB_saja": int(((hr.pred == 0) & (hx.pred == 1) & ~mir).sum()),
                     "selisih_hash_lolos_XGB_minus_RF": int(lx.sum() - lr.sum()),
                     "selisih_bawah_95": np.percentile(dm, 2.5), "selisih_atas_95": np.percentile(dm, 97.5),
                     "selisih_F1_baris_XGB_minus_RF": est, "F1_bawah_95": np.percentile(df1, 2.5), "F1_atas_95": np.percentile(df1, 97.5)})
    return pd.DataFrame(rows).round(4)


def main():
    check_env()
    tab = OUT / "tables"
    grup, dom, flow = data_bersih()
    grup.to_csv(tab / "tab14_ukuran_grup.csv", index=False)
    dom.to_csv(tab / "tab15_grup_dominan.csv", index=False)
    flow.to_csv(tab / "tab16_flow_per_hash.csv", index=False)
    rentang_fold().to_csv(tab / "tab17_rentang_fold_selisih.csv", index=False)
    transisi().to_csv(tab / "tab18_transisi_rf_xgb.csv", index=False)
    print("Selesai: tab14 sampai tab18 di output/tables")


if __name__ == "__main__":
    main()
