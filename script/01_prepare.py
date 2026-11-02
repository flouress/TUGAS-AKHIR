"""Tahap 01: ambil kelas Benign dan Mirai, bersihkan, lalu bentuk grup sampel.

Belum ada split dan belum ada statistik yang dipelajari dari data, jadi tahap ini tidak bisa membocorkan informasi.
1. Hanya baris Benign (0) dan Mirai (1) yang dipakai; famili lain dan "Unknown" dibuang.
2. Nilai inf diubah menjadi NaN (diisi median nanti, di dalam data latih saja).
3. Vektor fitur identik yang muncul dengan dua label dibuang (tidak mungkin dipelajari).
4. Hash yang berbagi vektor fitur identik digabung menjadi satu grup. Grup inilah unit split, supaya baris
   kembar tidak bisa muncul di data latih dan data uji sekaligus.

Pemakaian: python script/01_prepare.py --arch all
"""
import argparse
import json

import numpy as np
import pandas as pd
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

from config import ARCHS, DROP_COLS, HASH_COL, LABEL_COL, LABEL_MAP, OUT, clean_path, raw_path
from utils import check_env


def make_groups(hashes, vectors):
    """Komponen terhubung pada graf hash-vektor: dua hash satu grup jika punya minimal satu vektor fitur yang sama."""
    h, _ = pd.factorize(hashes)
    v, _ = pd.factorize(vectors)
    nh = h.max() + 1
    n = nh + v.max() + 1
    e = pd.DataFrame({"h": h, "v": v}).drop_duplicates()
    graph = coo_matrix((np.ones(len(e)), (e.h, nh + e.v)), shape=(n, n))
    _, comp = connected_components(graph, directed=False)
    return pd.factorize(comp[h])[0].astype("int32")


def prepare(arch):
    d = pd.read_parquet(raw_path(arch))
    d = d[d[LABEL_COL].isin(LABEL_MAP)].reset_index(drop=True)
    feats = [c for c in d.columns if c not in DROP_COLS]
    d[feats] = d[feats].astype("float64").replace([np.inf, -np.inf], np.nan).astype("float32")
    d["label"] = d[LABEL_COL].map(LABEL_MAP).astype("int8")
    rep = {"arch": arch, "rows_benign_mirai": len(d), "cells_nan_or_inf": int(d[feats].isna().sum().sum())}

    vec = d.groupby(feats, dropna=False, sort=False).ngroup()
    conflict = d.groupby(vec)["label"].transform("nunique") > 1
    rep["conflict_rows_removed"] = int(conflict.sum())
    d, vec = d[~conflict].reset_index(drop=True), vec[~conflict].reset_index(drop=True)

    d["group"] = make_groups(d[HASH_COL], vec)
    assert (d.groupby("group")["label"].nunique() == 1).all(), "ada grup yang berisi dua label"
    assert (d.groupby(HASH_COL)["group"].nunique() == 1).all(), "ada hash yang terpecah ke dua grup"

    d = d[[HASH_COL, "group", "label"] + feats]
    clean_path(arch).parent.mkdir(parents=True, exist_ok=True)
    d.to_parquet(clean_path(arch), index=False)

    for lab, name in [(0, "benign"), (1, "mirai")]:
        s = d[d.label == lab]
        rep[f"rows_{name}"] = len(s)
        rep[f"hashes_{name}"] = int(s[HASH_COL].nunique())
        rep[f"groups_{name}"] = int(s.group.nunique())
    (OUT / "reports").mkdir(parents=True, exist_ok=True)
    json.dump(rep, open(OUT / "reports" / f"01_prepare_{arch}.json", "w"), indent=1)
    print(json.dumps(rep, indent=1))


def self_check():
    """Hash a dan b berbagi vektor 'v1' -> satu grup; c sendiri."""
    g = make_groups(pd.Series(["a", "b", "b", "c"]), pd.Series(["v1", "v1", "v2", "v3"]))
    assert g[0] == g[1] == g[2] and g[3] != g[0]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--arch", default="all", choices=ARCHS + ["all"])
    args = ap.parse_args()
    self_check()
    check_env()
    for a in ARCHS if args.arch == "all" else [args.arch]:
        prepare(a)
