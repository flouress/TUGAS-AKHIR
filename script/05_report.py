"""Tahap 05: tabel dan gambar untuk skripsi dan artikel, HANYA dari file hasil yang sudah tersimpan.

Tidak ada model yang dilatih ulang dan file test terkunci tidak dibaca.
Aturan "efek jelas" (ditetapkan sebelum hasil ada): sebuah selisih dianggap jelas jika |rata-rata selisih per fold|
lebih besar dari simpangan baku selisih per fold. Aturan ini dihitung per arsitektur, lalu dihitung berapa
arsitektur (dari 4) yang memenuhinya.

Pemakaian: python script/05_report.py
"""
import json
from itertools import combinations

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import FuncFormatter
from sklearn.metrics import ConfusionMatrixDisplay, roc_auc_score, roc_curve

from config import ARCHS, OUT, split_path
from utils import check_env

TAB, FIG = OUT / "tables", OUT / "figures"
MAIN = ["f1_macro", "balanced_acc", "mcc", "roc_auc", "pr_auc", "fn", "fp", "total_error"]
EFFECT_METRICS = ["f1_macro", "balanced_acc", "mcc", "fn", "fp"]
# (nama efek, kolom yang dibandingkan, nilai baru, nilai acuan) -> selisih = baru - acuan
EFFECTS = [("RQ1: XGB - RF", "model", "XGB", "RF"),
           ("RQ2: SMOTE-ENN - tanpa", "resampling", "smoteenn", "none"),
           ("RQ3: SHAP - semua fitur", "features", "shap", "full")]


def table_data():
    rows = []
    for a in ARCHS:
        c = json.loads(split_path(a).read_text())
        for part in ("train", "test"):
            for cls in ("benign", "mirai"):
                rows.append({"arch": a, "bagian": part, "kelas": cls, **c["counts"][part][cls]})
        rows[-1]["n_fitur"] = len(c["features"])
    pd.DataFrame(rows).to_csv(TAB / "tab1_data.csv", index=False)


def table_cv_test():
    cv = pd.concat(pd.read_csv(OUT / a / "cv" / "metrics_folds.csv") for a in ARCHS)
    g = cv.groupby(["arch", "config"])[MAIN]
    pd.concat([g.mean().round(4).add_suffix("_mean"), g.std().round(4).add_suffix("_std")], axis=1) \
        .to_csv(TAB / "tab2_cv.csv")
    te = pd.concat(pd.read_csv(OUT / a / "test" / "test_metrics.csv") for a in ARCHS)
    te[["arch", "config", "n_features", "accuracy", "precision", "recall", "f1"] + MAIN
       + ["fit_time_s", "infer_ms_per_1000_rows", "model_file_mb"]] \
        .round(4).to_csv(TAB / "tab3_test.csv", index=False)
    th = pd.concat(pd.read_csv(OUT / a / "test" / "test_metrics_per_hash.csv") for a in ARCHS)
    th[["arch", "config"] + MAIN].round(4).to_csv(TAB / "tab5_test_per_hash.csv", index=False)
    return cv, te


def table_effects(cv):
    """Selisih berpasangan per fold: konfigurasi yang hanya berbeda di satu faktor."""
    rows = []
    for name, col, new, ref in EFFECTS:
        others = [c for c in ("model", "features", "resampling") if c != col]
        keys = ["arch", "fold"] + others
        a = cv[cv[col] == new].set_index(keys)[EFFECT_METRICS]
        b = cv[cv[col] == ref].set_index(keys)[EFFECT_METRICS]
        delta = (a - b).reset_index()
        for (arch, *rest), d in delta.groupby(["arch"] + others):
            for m in EFFECT_METRICS:
                mean, std = d[m].mean(), d[m].std()
                rows.append({"efek": name, "arch": arch, **dict(zip(others, rest)), "metrik": m,
                             "selisih_rata2": round(mean, 4), "std_selisih": round(std, 4),
                             "jelas": abs(mean) > std})
    eff = pd.DataFrame(rows)
    eff.to_csv(TAB / "tab4_efek_per_arsitektur.csv", index=False)
    group = ["efek", "model", "features", "resampling", "metrik"]
    summ = eff.groupby([c for c in group if c in eff.columns], dropna=False).agg(
        arsitektur_jelas=("jelas", "sum"), selisih_rata2_4arch=("selisih_rata2", "mean")).reset_index()
    summ.to_csv(TAB / "tab4b_ringkasan_efek.csv", index=False)


def table_shap():
    rows, sets = [], {}
    for a in ARCHS:
        sel = json.loads((OUT / a / "test" / "shap_features_final.json").read_text())
        for m, s in sel.items():
            sets[(a, m)] = set(s["features"])
            rows.append({"arch": a, "model": m, "n_fitur_shap": len(s["features"]), "fitur": ", ".join(s["features"])})
    pd.DataFrame(rows).to_csv(TAB / "tab6_fitur_shap.csv", index=False)
    jac = []
    for m in ("RF", "XGB"):
        for a, b in combinations(ARCHS, 2):
            x, y = sets[(a, m)], sets[(b, m)]
            jac.append({"model": m, "arch_1": a, "arch_2": b, "jaccard": round(len(x & y) / len(x | y), 3)})
        shared = set.intersection(*(sets[(a, m)] for a in ARCHS))
        jac.append({"model": m, "arch_1": "semua", "arch_2": "4 arsitektur", "jaccard": np.nan,
                    "fitur_bersama": ", ".join(sorted(shared))})
    # stabilitas antar fold di dalam satu arsitektur
    for a in ARCHS:
        for m in ("RF", "XGB"):
            folds = [set(json.loads((OUT / a / "cv" / "parts" / f"fold{k}_shap.json").read_text())[m]["features"])
                     for k in range(3)]
            vals = [len(x & y) / len(x | y) for x, y in combinations(folds, 2)]
            jac.append({"model": m, "arch_1": a, "arch_2": "antar fold", "jaccard": round(float(np.mean(vals)), 3)})
    pd.DataFrame(jac).to_csv(TAB / "tab7_jaccard_fitur.csv", index=False)


def koma(axis):
    """Pemisah desimal koma pada sumbu (format Indonesia)."""
    axis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}".replace(".", ",")))


def figures(te):
    order = [f"{fs}_{rs}_{m}" for m in ("RF", "XGB") for fs in ("full", "shap") for rs in ("none", "smoteenn")]
    def label(cfg):                                   # "shap_smoteenn_RF" -> "RF + SHAP + SE"
        fs, rs, m = cfg.split("_")
        return m + (" + SHAP" if fs == "shap" else "") + (" + SE" if rs == "smoteenn" else "")
    labels = [label(o) for o in order]
    t = te.set_index(["arch", "config"])
    x = np.arange(len(ARCHS))
    w = 0.8 / len(order)

    fig, axes = plt.subplots(1, 3, figsize=(16, 4.5))
    for ax, metric, title in zip(axes, ["f1_macro", "fn", "fp"], ["F1 Macro", "False Negative (Mirai lolos)",
                                                                   "False Positive (alarm palsu)"]):
        for i, cfg in enumerate(order):
            ax.bar(x + i * w, [t.loc[(a, cfg), metric] for a in ARCHS], w, label=labels[i])
        ax.set_xticks(x + 0.4 - w / 2, ARCHS)
        ax.set_title(title)
        koma(ax.yaxis)
    axes[0].set_ylim(0.80, 1.0)          # sumbu F1 Macro dimulai dari 0,80 agar selisih terlihat
    axes[0].set_title("F1 Macro (sumbu mulai 0,80)")
    fig.legend(*axes[0].get_legend_handles_labels(), loc="lower center", ncol=8, fontsize=8)
    fig.suptitle("Hasil test terkunci per arsitektur (SE = SMOTE-ENN)")
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    fig.savefig(FIG / "fig1_test_f1_fn_fp.png", dpi=200)
    plt.close(fig)

    pred = pd.concat(pd.read_parquet(OUT / a / "test" / "test_predictions.parquet") for a in ARCHS)
    fig, axes = plt.subplots(2, 4, figsize=(16, 7.5))
    for j, a in enumerate(ARCHS):
        for i, m in enumerate(("RF", "XGB")):
            p = pred[(pred.arch == a) & (pred.config == f"full_none_{m}")]
            ConfusionMatrixDisplay.from_predictions(p.y_true, p.y_pred, display_labels=["Benign", "Mirai"],
                                                    ax=axes[i, j], colorbar=False, values_format=",")
            axes[i, j].set_xlabel("Prediksi")
            axes[i, j].set_ylabel("Aktual")
            for t in axes[i, j].texts:
                t.set_text(t.get_text().replace(",", "."))
            axes[i, j].set_title(f"{a}, {m}")
    fig.suptitle("Confusion matrix test (semua fitur, tanpa resampling)")
    fig.tight_layout()
    fig.savefig(FIG / "fig2_confusion_test.png", dpi=200)
    plt.close(fig)

    fig, axes = plt.subplots(1, 4, figsize=(16, 4))
    for j, a in enumerate(ARCHS):
        for m in ("RF", "XGB"):
            p = pred[(pred.arch == a) & (pred.config == f"full_none_{m}")]
            fpr, tpr, _ = roc_curve(p.y_true, p.proba)
            auc = f"{roc_auc_score(p.y_true, p.proba):.4f}".replace(".", ",")
            axes[j].plot(fpr, tpr, label=f"{m} (AUC = {auc})")
        axes[j].set_title(a)
        axes[j].set_xlabel("Laju false positive")
        axes[j].set_ylabel("Laju true positive")
        axes[j].legend(loc="lower right")
        koma(axes[j].xaxis)
        koma(axes[j].yaxis)
    fig.tight_layout()
    fig.savefig(FIG / "fig3_roc_test.png", dpi=200)
    plt.close(fig)

    fig, axes = plt.subplots(2, 4, figsize=(18, 8))
    for j, a in enumerate(ARCHS):
        sel = json.loads((OUT / a / "test" / "shap_features_final.json").read_text())
        for i, m in enumerate(("RF", "XGB")):
            r = pd.Series(sel[m]["mean_abs_shap"]).sort_values().tail(10)
            axes[i, j].barh(r.index, r.values)
            axes[i, j].set_title(f"{a}, {m}: 10 fitur teratas")
            axes[i, j].set_xlabel("rata-rata |SHAP|")
            koma(axes[i, j].xaxis)
    fig.tight_layout()
    fig.savefig(FIG / "fig4_shap_top10.png", dpi=200)
    plt.close(fig)


if __name__ == "__main__":
    check_env()
    TAB.mkdir(parents=True, exist_ok=True)
    FIG.mkdir(parents=True, exist_ok=True)
    table_data()
    cv, te = table_cv_test()
    table_effects(cv)
    table_shap()
    figures(te)
    print("Tabel:", sorted(p.name for p in TAB.glob("*.csv")))
    print("Gambar:", sorted(p.name for p in FIG.glob("*.png")))
