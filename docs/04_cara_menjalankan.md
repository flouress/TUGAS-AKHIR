# 04. Cara Menjalankan

## Sebelum mulai

1. Buka PowerShell di `D:\KULIAH\SINTA\V3`.
2. Pakai interpreter `.venv` di folder ini (versi library sudah sama dengan `requirements.txt`):
   ```powershell
   $PY = ".\.venv\Scripts\python.exe"
   ```
   Jangan memakai `python` biasa. Python global di laptop ini memakai scikit-learn 1.7.2, pandas 2.3.3, dan versi lain yang berbeda. Setiap script memanggil `check_env()` dan langsung berhenti jika versinya tidak cocok. Ini disengaja, karena hasil split bisa berbeda antar versi scikit-learn walaupun seed-nya sama.
3. Jangan menjalankan `pip install` atau upgrade apa pun.
4. Pastikan desain sudah dikunci di git (tag `design-locked`) sebelum data asli dijalankan.

## Urutan

Jalankan `& $PY audit/check_leakage.py` sebelum setiap langkah. Jika keluar dengan "GAGAL", berhenti dan perbaiki dulu.

| Langkah | Perintah | Keluaran utama | Perkiraan waktu |
|---|---|---|---|
| 1 | `& $PY script/01_prepare.py --arch all` | `data/processed/<ARCH>/clean.parquet`, `output/reports/` | beberapa menit |
| 2 | `& $PY script/02_split.py --arch all` | `train.parquet`, `test.parquet`, `splits/<ARCH>/split.json` | beberapa menit |
| 3 | `& $PY script/03_cv.py --arch ARM` (lalu MIPS, MIPSEL, x86) | `output/<ARCH>/cv/` | 1,5 sampai 3 jam per arsitektur |
| 4 | `& $PY script/04_final_test.py --arch ARM` (lalu lainnya) | `output/<ARCH>/test/` | sekitar 1 jam per arsitektur |
| 5 | `& $PY script/05_report.py` | `output/tables/`, `output/figures/` | 1 menit |

Perkiraan waktu dihitung kasar dari ukuran data (SMOTE-ENN dengan KNN pada sekitar 800 ribu baris butuh beberapa menit per fit; SHAP RF sekitar setengah detik per baris). Angka ini hanya perkiraan dan akan tercatat di kolom `fit_time_s`. MIPS dan MIPSEL lebih besar dari ARM, x86 lebih kecil. Waktu sebenarnya pada run ini (2 November 2026): tahap 03 selama 4 jam 21 menit (ARM 78, MIPS 82, MIPSEL 75, x86 26 menit) dan tahap 04 selama 2 jam 38 menit (ARM 41, MIPS 52, MIPSEL 48, x86 17 menit), jadi total sekitar 7 jam. Tahap 01, 02, 05, dan 06 masing-masing hanya beberapa detik.

## Melanjutkan proses yang terhenti

- **03**: tiap fold disimpan begitu selesai (`output/<ARCH>/cv/parts/fold{k}_pred.parquet`). Jalankan ulang perintah yang sama, dan fold yang sudah ada akan dilewati.
- **04**: tiap model final disimpan begitu selesai dilatih (`output/<ARCH>/test/models/*.joblib`). Jalankan ulang, dan model yang sudah ada akan dimuat. Test baru dibaca setelah delapan model ada.
- **04 tidak bisa diulang** setelah `test_metrics.csv` ada. Jangan hapus file itu untuk mencoba lagi. Kalau ternyata ada bug, catat di bagian deviasi di bawah, perbaiki, lalu jelaskan di skripsi bahwa test dievaluasi ulang dan kenapa.

## Pemeriksaan setelah tiap langkah

| Setelah | Periksa |
|---|---|
| 01 | Jumlah baris Benign dan Mirai per arsitektur masuk akal; `conflict_rows_removed` kecil |
| 02 | Porsi Mirai di test mirip dengan di data latih; test sekitar 20% hash; tidak ada pesan assert |
| 03 | F1 Macro per fold tidak ada yang aneh (misalnya 0,5 atau 1,0 di semua konfigurasi); jumlah fitur SHAP per fold mirip |
| 04 | Ada 8 baris di `test_metrics.csv` per arsitektur |
| 05 | Semua tabel dan gambar terbentuk; buka gambar dan cek labelnya |

Commit ke git setiap tahap selesai, dengan pesan yang menyebut tahapnya.

## Uji asap (sudah dilakukan saat persiapan)

Seluruh pipeline 01 sampai 05 sudah dijalankan pada data sintetis kecil (160 hash palsu per arsitektur) di folder sementara, bukan di folder ini. Semua tahap selesai tanpa error, audit lolos, 04 menolak dijalankan dua kali, dan tabel serta gambar terbentuk. Angka dari uji asap tidak berarti apa-apa dan tidak disimpan di repositori.

## Catatan deviasi

Tulis di sini setiap perubahan desain setelah tag `design-locked`, beserta tanggal dan alasannya. Deviasi yang tidak dicatat tidak boleh terjadi.

| Tanggal | Perubahan | Alasan | Sebelum atau sesudah melihat hasil? |
|---|---|---|---|
| (belum ada) | | | |
