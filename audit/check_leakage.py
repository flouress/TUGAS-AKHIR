"""Audit otomatis. Jalankan sebelum setiap tahap. Keluar dengan kode 1 jika ada pelanggaran.

1. Hanya 04_final_test.py yang boleh membaca test (02_split.py hanya boleh menulisnya).
2. clean.parquet (berisi baris test) hanya boleh dipakai 01 dan 02.
3. Tidak ada hash/grup yang sama antara data latih dan test, dan antar fold validasi (dari splits/<ARCH>/split.json).
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "script"))
from config import ARCHS, split_path  # noqa: E402

problems = []
for f in sorted((ROOT / "script").glob("*.py")) + sorted((ROOT / "audit").glob("*.py")):
    if f.name in ("config.py", "check_leakage.py"):
        continue
    txt = f.read_text(encoding="utf-8")
    if re.search(r"test_path|\btest\.parquet", txt) and f.name not in ("02_split.py", "04_final_test.py"):
        problems.append(f"{f.name} menyebut file test")
    if f.name == "02_split.py" and re.search(r"read_parquet\(\s*test_path", txt):
        problems.append("02_split.py membaca file test")
    if re.search(r"clean_path|\bclean\.parquet", txt) and f.name not in ("01_prepare.py", "02_split.py"):
        problems.append(f"{f.name} memakai clean.parquet (berisi baris test)")

for a in ARCHS:
    if not split_path(a).exists():
        print(f"[{a}] split belum dibuat, cek overlap dilewati")
        continue
    s = json.loads(split_path(a).read_text())
    if set(s["train_hashes"]) & set(s["test_hashes"]):
        problems.append(f"[{a}] ada hash yang sama di latih dan test")
    v = [set(x) for x in s["val_groups"]]
    if any(v[i] & v[j] for i in range(len(v)) for j in range(i + 1, len(v))):
        problems.append(f"[{a}] ada grup yang muncul di dua fold validasi")
    print(f"[{a}] latih {len(s['train_hashes'])} hash, test {len(s['test_hashes'])} hash, tidak ada overlap: "
          f"{not set(s['train_hashes']) & set(s['test_hashes'])}")

if problems:
    print("GAGAL:\n  " + "\n  ".join(problems))
    sys.exit(1)
print("OK: hanya 04_final_test.py yang membaca test; tidak ada kebocoran hash.")
