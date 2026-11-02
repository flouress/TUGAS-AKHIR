"""Tahap 02: bagi data menjadi test terkunci (sekitar 20%) dan data latih dengan 3 fold validasi silang.

Pencegahan kebocoran:
- Unit split adalah grup (gabungan hash dari tahap 01), sehingga satu sampel malware tidak pernah muncul di dua sisi.
- Grup yang sangat besar (> 1% baris kelasnya) selalu masuk data latih dan tidak pernah jadi validasi, supaya
  satu sampel malware tidak mendominasi metrik test atau satu fold.
- Fitur konstan dicari di data latih saja.
- Script ini hanya MENULIS test.parquet, tidak membacanya.

Pemakaian: python script/02_split.py --arch all
"""
import argparse
import json

import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold

from config import (ARCHS, DOMINANT_FRAC, HASH_COL, N_FOLDS, SEED, TEST_FOLDS, clean_path, split_path,
                    test_path, train_path)
from utils import check_env


def group_folds(df, n_splits):
    """Indeks baris validasi tiap fold StratifiedGroupKFold (stratifikasi label, unit = grup)."""
    sgkf = StratifiedGroupKFold(n_splits=n_splits, shuffle=True, random_state=SEED)
    return [va for _, va in sgkf.split(df, df.label, df.group)]


def counts(df):
    return {name: {"rows": int((df.label == lab).sum()), "hashes": int(df[df.label == lab][HASH_COL].nunique()),
                   "groups": int(df[df.label == lab].group.nunique())} for lab, name in [(0, "benign"), (1, "mirai")]}


def split(arch):
    d = pd.read_parquet(clean_path(arch))
    feats = [c for c in d.columns if c not in (HASH_COL, "group", "label")]

    g = d.groupby("group").agg(label=("label", "first"), rows=("label", "size"))
    class_rows = d.label.value_counts()
    dominant = set(g.index[g.rows > DOMINANT_FRAC * g.label.map(class_rows)])

    pool = d[~d.group.isin(dominant)].reset_index(drop=True)
    test_groups = set(pool.group.iloc[group_folds(pool, TEST_FOLDS)[0]])
    is_test = d.group.isin(test_groups)
    train, test = d[~is_test].reset_index(drop=True), d[is_test].reset_index(drop=True)

    train["fold"] = np.int8(-1)                       # -1 = grup dominan, selalu ikut data latih
    cand = np.flatnonzero(~train.group.isin(dominant))
    for k, va in enumerate(group_folds(train.iloc[cand], N_FOLDS)):
        train.loc[cand[va], "fold"] = k

    const = [c for c in feats if train[c].nunique(dropna=True) <= 1]
    features = [c for c in feats if c not in const]

    # cek kebocoran otomatis
    assert not set(train[HASH_COL]) & set(test[HASH_COL]), "hash bocor ke test"
    assert not set(train.group) & set(test.group), "grup bocor ke test"
    assert not dominant & set(test.group), "grup dominan masuk test"
    for k in range(N_FOLDS):
        va = train.fold == k
        assert va.any() and not set(train.group[va]) & set(train.group[~va]), f"grup bocor di fold {k}"

    train.to_parquet(train_path(arch), index=False)
    test.to_parquet(test_path(arch), index=False)
    out = {"arch": arch, "seed": SEED, "features": features, "constant_dropped": const,
           "dominant_groups": sorted(int(x) for x in dominant),
           "counts": {"train": counts(train), "test": counts(test),
                      **{f"fold{k}_val": counts(train[train.fold == k]) for k in range(N_FOLDS)}},
           "train_hashes": sorted(train[HASH_COL].unique()), "test_hashes": sorted(test[HASH_COL].unique()),
           "val_groups": [sorted(int(x) for x in train.group[train.fold == k].unique()) for k in range(N_FOLDS)]}
    split_path(arch).parent.mkdir(parents=True, exist_ok=True)
    json.dump(out, open(split_path(arch), "w"), indent=1)

    print(f"[{arch}] fitur: {len(features)} (konstan dibuang: {const}); grup dominan: {len(dominant)}")
    for part, c in out["counts"].items():
        mir = c["mirai"]["rows"] / max(1, c["mirai"]["rows"] + c["benign"]["rows"])
        print(f"  {part:10s} benign {c['benign']['rows']:>8,} ({c['benign']['hashes']} hash)  "
              f"mirai {c['mirai']['rows']:>8,} ({c['mirai']['hashes']} hash)  porsi Mirai {mir:.3f}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--arch", default="all", choices=ARCHS + ["all"])
    args = ap.parse_args()
    check_env()
    for a in ARCHS if args.arch == "all" else [args.arch]:
        split(a)
