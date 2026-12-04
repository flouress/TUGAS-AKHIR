"""Tahap 07 (tambahan, post hoc): sensitivitas ambang keputusan dan ketidakpastian bootstrap per hash.

Hanya memakai prediksi yang sudah tersimpan (CV: oof_predictions, test: test_predictions dari tahap 04).
Tidak melatih model, tidak membaca file test, dan tidak mengubah hasil tahap sebelumnya. Dibuat setelah hasil
test terlihat, sehingga statusnya deskriptif: ambang 0,5 tetap ambang resmi dan TIDAK dipilih dari test.

Keluaran (output/tables):
  tab10_threshold_cv.csv    FN, FP, total error, F1 Macro per baris pada ambang 0,1-0,9 (rata-rata 3 fold CV)
  tab11_threshold_test.csv  hal yang sama pada test terkunci, per baris dan per hash (deskriptif)
  tab12_bootstrap_hash.csv  interval persentil 95% dari bootstrap hash (1000 ulangan) untuk test pada ambang 0,5

Pemakaian: python script/07_sensitivitas_ketidakpastian.py
"""
import numpy as np
import pandas as pd

from config import ARCHS, N_FOLDS, OUT, SEED
from utils import check_env, metrics

THRS = [round(t, 1) for t in np.arange(0.1, 0.95, 0.1)]      # 0,1 ... 0,9
KEEP = ["fn", "fp", "total_error", "f1_macro"]
B = 1000                                                      # ulangan bootstrap


def threshold_cv(oof):
    rows = []
    for (arch, cfg, k), p in oof.groupby(["arch", "config", "fold"]):
        for t in THRS:
            rows.append({"arch": arch, "config": cfg, "fold": k, "ambang": t,
                         **{m: v for m, v in metrics(p.y_true, p.proba, t).items() if m in KEEP}})
    d = pd.DataFrame(rows)
    return d.groupby(["arch", "config", "ambang"])[KEEP].mean().round(4).reset_index()


def threshold_test(pred):
    rows = []
    for (arch, cfg), p in pred.groupby(["arch", "config"]):
        h = p.groupby("hash").agg(y_true=("y_true", "first"), proba=("proba", "mean"))   # satu hash = rata-rata flow
        for t in THRS:
            for level, y, pr in (("baris", p.y_true, p.proba), ("hash", h.y_true, h.proba)):
                rows.append({"arch": arch, "config": cfg, "level": level, "ambang": t,
                             **{m: v for m, v in metrics(y, pr, t).items() if m in KEEP}})
    return pd.DataFrame(rows).round(4)


def f1_macro(tn, fp, fn, tp):
    f1_mirai = 2 * tp / np.maximum(2 * tp + fp + fn, 1)
    f1_benign = 2 * tn / np.maximum(2 * tn + fn + fp, 1)
    return (f1_mirai + f1_benign) / 2


def bootstrap(pred):
    """Resampling HASH (bukan baris) dengan pengembalian: satu hash membawa semua flow-nya."""
    rng = np.random.default_rng(SEED)
    rows = []
    for (arch, cfg), p in pred.groupby(["arch", "config"]):
        yt, yp = p.y_true.to_numpy(), p.y_pred.to_numpy()              # y_pred sudah memakai ambang 0,5
        base = pd.DataFrame({"hash": p.hash.to_numpy(), "tn": (yt == 0) & (yp == 0), "fp": (yt == 0) & (yp == 1),
                             "fn": (yt == 1) & (yp == 0), "tp": (yt == 1) & (yp == 1)})
        cnt = base.groupby("hash")[["tn", "fp", "fn", "tp"]].sum()      # hitungan baris per hash
        h = p.groupby("hash").agg(y_true=("y_true", "first"), proba=("proba", "mean"))
        hy, hp = h.y_true.to_numpy(), (h.proba.to_numpy() >= 0.5).astype(int)
        hcnt = np.column_stack([(hy == 0) & (hp == 0), (hy == 0) & (hp == 1), (hy == 1) & (hp == 0),
                                (hy == 1) & (hp == 1)]).astype(float)   # tn, fp, fn, tp per hash
        for level, mat in (("baris", cnt.to_numpy(float)), ("hash", hcnt)):
            n = len(mat)
            idx = rng.integers(0, n, size=(B, n))
            tot = mat[idx].sum(axis=1)                                   # (B, 4): jumlah tn, fp, fn, tp tiap ulangan
            est = mat.sum(axis=0)
            for name, fn_ in (("f1_macro", lambda c: f1_macro(c[..., 0], c[..., 1], c[..., 2], c[..., 3])),
                              ("fn", lambda c: c[..., 2]), ("fp", lambda c: c[..., 1])):
                lo, hi = np.percentile(fn_(tot), [2.5, 97.5])
                rows.append({"arch": arch, "config": cfg, "level": level, "n_hash": n, "n_flow": len(p),
                             "metrik": name, "estimasi": float(fn_(est)), "bawah_95": float(lo), "atas_95": float(hi)})
    return pd.DataFrame(rows).round(4)


def main():
    check_env()
    tab = OUT / "tables"
    oof = pd.concat(pd.read_parquet(OUT / a / "cv" / "oof_predictions.parquet") for a in ARCHS)
    assert oof.fold.nunique() == N_FOLDS
    pred = pd.concat(pd.read_parquet(OUT / a / "test" / "test_predictions.parquet") for a in ARCHS)
    threshold_cv(oof).to_csv(tab / "tab10_threshold_cv.csv", index=False)
    threshold_test(pred).to_csv(tab / "tab11_threshold_test.csv", index=False)
    bootstrap(pred).to_csv(tab / "tab12_bootstrap_hash.csv", index=False)
    print("Selesai: tab10_threshold_cv.csv, tab11_threshold_test.csv, tab12_bootstrap_hash.csv")


if __name__ == "__main__":
    main()
