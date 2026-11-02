"""Semua pengaturan eksperimen V3. Nilai di file ini dikunci sebelum eksperimen pertama dijalankan.

Jangan mengubah nilai setelah ada hasil. Kalau terpaksa berubah, catat alasannya di docs/04_cara_menjalankan.md
bagian "Catatan deviasi".
"""
from pathlib import Path

SEED = 42                    # satu seed untuk split, model, SMOTE-ENN, dan sampel SHAP
ARCHS = ["ARM", "MIPS", "MIPSEL", "x86"]

# ---- split ----
TEST_FOLDS = 5               # 1 dari 5 fold grup (sekitar 20%) menjadi test terkunci
N_FOLDS = 3                  # validasi silang di data latih
DOMINANT_FRAC = 0.01         # grup dengan > 1% baris kelasnya selalu masuk data latih

# ---- model ----
N_JOBS = 6
THRESHOLD = 0.5              # ambang P(Mirai); tidak dituning
MODELS = ["RF", "XGB"]
# urutan penting: full_none harus pertama karena model itu dipakai untuk menghitung SHAP
SETTINGS = [("full", "none"), ("full", "smoteenn"), ("shap", "none"), ("shap", "smoteenn")]

# ---- seleksi fitur SHAP ----
SHAP_PER_CLASS = 500         # baris asli per kelas (bukan data sintetis) untuk menghitung SHAP
SHAP_CUM = 0.95              # ambil fitur teratas sampai kumulatif mean|SHAP| >= 95%

# ---- kolom dataset ----
LABEL_COL = "MalwareFamily"
HASH_COL = "Hash"            # identitas sampel malware; hanya untuk split dan analisis, bukan fitur
DROP_COLS = ["MalwareFamily", "Arch", "Hash"]
LABEL_MAP = {"Benign": 0, "Mirai": 1}

# ---- path ----
ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
PROC = ROOT / "data" / "processed"
SPLITS = ROOT / "splits"
OUT = ROOT / "output"


def raw_path(arch): return RAW / arch / "pcap.parquet"
def clean_path(arch): return PROC / arch / "clean.parquet"   # hanya 01 dan 02 yang boleh memakai
def train_path(arch): return PROC / arch / "train.parquet"
def test_path(arch): return PROC / arch / "test.parquet"     # HANYA 04_final_test.py yang boleh membaca
def split_path(arch): return SPLITS / arch / "split.json"
