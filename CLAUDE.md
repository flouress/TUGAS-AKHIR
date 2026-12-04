# CLAUDE.md (V3): RF vs XGBoost, Benign vs Mirai, CIC-YNU-IoTMal 2026

Pipeline eksperimen skripsi dan artikel SINTA 3. Penulis harus bisa menjelaskan setiap baris di sidang,
jadi jaga kode tetap pendek. Evaluasi di dalam arsitektur (ARM, MIPS, MIPSEL, x86); jangan pernah menyebutnya
generalisasi lintas arsitektur.

## Aturan keras
1. Hanya `script/04_final_test.py` yang membaca test. `02_split.py` hanya menulisnya. Jalankan
   `audit/check_leakage.py` sebelum setiap tahap.
2. Unit split adalah grup (hash yang berbagi vektor fitur identik). Tidak ada hash/grup di dua sisi.
3. Imputer, SHAP, dan SMOTE-ENN di-fit hanya pada bagian latih (per fold, atau seluruh data latih untuk model final).
4. Test tidak di-resample. Ambang 0,5 tetap. Tidak ada tuning.
5. Test dievaluasi sekali per arsitektur. Jangan menghapus `test_metrics.csv` untuk menjalankan ulang.
6. Desain dikunci (tag git `design-locked`) sebelum data asli dijalankan. Jangan mengubah `config.py` karena hasil
   mengecewakan. Deviasi yang terpaksa dicatat di `docs/04_cara_menjalankan.md`.
7. Pakai interpreter `.venv\Scripts\python.exe` di folder ini. Jangan install atau upgrade library.
8. Penulis menetapkan V3 sebagai eksperimen pertama dan satu-satunya untuk skripsi; dokumen V3 tidak merujuk
   ke folder lain. Jangan menghapus atau mengubah folder lain di `D:\KULIAH\SINTA`.

## Aturan klaim
- Jangan klaim SMOTE-ENN meningkatkan performa secara umum; laporkan efeknya per metrik (FN, FP, F1 Macro).
- Jangan klaim SHAP lebih baik dari metode seleksi lain (V3 tidak membandingkannya). Klaim yang boleh: jumlah fitur
  turun dari X ke Y dengan perubahan metrik sebesar Z.
- Jangan klaim percepatan inferensi. Waktu latih hanya dilaporkan deskriptif.
- Efek dianggap jelas hanya jika |rata-rata selisih per fold| > std selisih per fold, dan disebut per metrik, per
  model, dan berapa arsitektur dari 4 (lihat `output/tables/tab4b_ringkasan_efek.csv`).
- Novelty dinyatakan sebagai rancangan evaluasi, bukan "belum ada studi" atau "pertama". Di naskah jangan menulis tanggal penelusuran, nama basis data yang belum dipakai, atau tanggal menjalankan skrip audit. Batas penelusuran cukup satu kalimat di Keterbatasan (tinjauan tidak sistematis, mungkin ada karya yang belum tercakup). Tanggal penelusuran hanya dicatat di `docs/05_research_gap_dan_novelty.md`.
- Hasil negatif atau netral tetap dilaporkan.

## Cara kerja
- Satu tahap per sesi: jalankan, periksa log, ringkas angka yang benar-benar terlihat, commit.
- Script harus bisa dilanjutkan (03 per fold, 04 per model).
