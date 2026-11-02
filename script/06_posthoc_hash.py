"""Tahap 06 (tambahan, post-hoc): kenapa banyak hash Mirai lolos di ARM?

Hanya memakai prediksi test yang sudah tersimpan oleh tahap 04. Tidak membaca file test, tidak melatih model,
dan tidak mengubah hasil tahap sebelumnya. Hasilnya bersifat deskriptif, bukan uji sebab-akibat.

Pertanyaan: apakah hash Mirai yang lolos adalah hash dengan sedikit flow (jejak jaringan kecil, mirip Benign)?
Per hash dihitung: jumlah flow, rata-rata probabilitas Mirai, dan apakah hash itu lolos (rata-rata < 0,5).

Pemakaian: python script/06_posthoc_hash.py
"""
import pandas as pd

from config import ARCHS, OUT
from utils import check_env

CONFIGS = ["full_none_RF", "full_none_XGB", "full_smoteenn_XGB"]
BINS = [0, 5, 10, 20, 50, 100, 1_000_000]
LABELS = ["1-5", "6-10", "11-20", "21-50", "51-100", ">100"]


def per_hash(pred):
    h = pred.groupby("hash").agg(y_true=("y_true", "first"), n_flow=("proba", "size"), proba=("proba", "mean"))
    h["lolos"] = (h.y_true == 1) & (h.proba < 0.5)
    h["salah_benign"] = (h.y_true == 0) & (h.proba >= 0.5)
    h["bin"] = pd.cut(h.n_flow, BINS, labels=LABELS)
    return h


def main():
    check_env()
    pred = pd.concat(pd.read_parquet(OUT / a / "test" / "test_predictions.parquet") for a in ARCHS)
    rows, flows = [], []
    for (arch, cfg), p in pred[pred.config.isin(CONFIGS)].groupby(["arch", "config"]):
        h = per_hash(p)
        m = h[h.y_true == 1]
        rows.append({"arch": arch, "config": cfg, "hash_mirai": len(m), "lolos": int(m.lolos.sum()),
                     "median_flow_lolos": m[m.lolos].n_flow.median(), "median_flow_terdeteksi": m[~m.lolos].n_flow.median(),
                     "median_flow_benign": h[h.y_true == 0].n_flow.median(),
                     "flow_di_hash_lolos": int(m[m.lolos].n_flow.sum()),
                     "fn_baris": int(((p.y_true == 1) & (p.y_pred == 0)).sum())})
        if cfg == "full_none_XGB":
            t = m.groupby("bin", observed=False).agg(hash_mirai=("lolos", "size"), lolos=("lolos", "sum")).reset_index()
            t.insert(0, "arch", arch)
            t["persen_lolos"] = (100 * t.lolos / t.hash_mirai.where(t.hash_mirai > 0)).round(1)
            flows.append(t)
    summ = pd.DataFrame(rows)
    summ.to_csv(OUT / "tables" / "tab8_hash_lolos_ringkasan.csv", index=False)
    byflow = pd.concat(flows)
    byflow.to_csv(OUT / "tables" / "tab9_hash_mirai_lolos_per_jumlah_flow.csv", index=False)
    print(summ.to_string(index=False))
    print()
    print(byflow.to_string(index=False))


if __name__ == "__main__":
    main()
