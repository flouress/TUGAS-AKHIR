# Laporan Eksekusi Script V3

Dokumen ini ditulis oleh eksekutor pipeline. Isinya: fungsi tiap script, alur kerjanya, dan hasil yang benar-benar keluar saat script dijalankan pada data asli. Semua angka diambil dari log di `output/logs/` dan file hasil di `output/`, bukan dari perkiraan. Bagian yang belum dijalankan ditandai **belum dijalankan**.

Lingkungan: Python 3.13.7, scikit-learn 1.9.1, imbalanced-learn 0.14.2, xgboost 3.4.1, shap 0.52.0, pandas 3.0.6. Seed 42. Desain dikunci pada tag git `design-locked` (commit `aabd908`) sebelum data asli dijalankan.

## Ringkasan status

| Tahap | Script | Status | Waktu |
|---|---|---|---|
| Audit | `audit/check_leakage.py` | lolos sebelum dan sesudah tiap tahap | detik |
| 01 | `01_prepare.py` | selesai | 14 detik |
| 02 | `02_split.py` | selesai | 18 detik |
| 03 | `03_cv.py` | selesai, keempat arsitektur (exit 0) | 4 jam 21 menit (08:55 sampai 13:16) |
| 04 | `04_final_test.py` | selesai, keempat arsitektur (exit 0), test dibuka satu kali per arsitektur | 2 jam 38 menit (13:34 sampai 16:12) |
| 05 | `05_report.py` | selesai | beberapa detik |
| 06 | `06_posthoc_hash.py` (tambahan) | selesai, hanya prediksi tersimpan | beberapa detik |

## File pendukung

### `config.py`
Satu tempat untuk semua pengaturan: seed (42), jumlah fold (3 fold CV, test = 1 dari 5 fold grup), ambang grup dominan (1%), ambang keputusan (0,5), daftar model dan konfigurasi, parameter SHAP (500 baris per kelas, kumulatif 95%), nama kolom, dan path. Tidak menghasilkan keluaran. Nilainya dikunci oleh tag `design-locked`.

### `utils.py`
Fungsi yang dipakai bersama oleh script 03 dan 04.

| Fungsi | Tugas |
|---|---|
| `make_model` | Membuat RF (100 pohon, `max_features="sqrt"`) atau XGBoost (100 pohon, kedalaman 6, learning rate 0,3). Tanpa tuning. |
| `make_resampler` | SMOTE (5 tetangga) lalu ENN (3 tetangga), lewat `imblearn.combine.SMOTEENN`. |
| `fit_config` | Melatih satu konfigurasi dari data latih yang diberikan: fit imputer median, resampling jika diminta, fit model, catat waktu latih. |
| `predict_proba` | Probabilitas Mirai. RF dijalankan dengan 1 thread agar hasilnya persis sama antar run. |
| `shap_select` | Hitung nilai SHAP pada 500 baris asli per kelas, urutkan fitur menurut rata-rata nilai mutlak, ambil fitur teratas sampai kumulatif 95%. |
| `metrics`, `hash_metrics` | Delapan metrik utama plus accuracy, precision, recall, F1; versi per hash memakai rata-rata probabilitas semua flow dari satu hash. |
| `check_env` | Menghentikan program jika versi library berbeda dari `requirements.txt`, lalu menulis `output/reproducibility/env.json`. |

### `audit/check_leakage.py`
Memeriksa dua hal tanpa menjalankan model: (1) tidak ada script selain `04_final_test.py` yang membaca file test, dan tidak ada script lain yang memakai `clean.parquet` selain 01 dan 02; (2) dari `splits/<ARCH>/split.json`, tidak ada hash yang sama di data latih dan test, dan tidak ada grup yang sama di dua fold validasi. Keluar dengan kode 1 jika ada pelanggaran. Dijalankan sebelum setiap tahap.

Hasil: lolos pada semua pemanggilan. Setelah tahap 02: ARM latih 3.820 hash dan test 955 hash; MIPS 3.394 dan 839; MIPSEL 3.249 dan 796; x86 3.386 dan 841. Tidak ada overlap di keempat arsitektur.

---

## Tahap 01: `01_prepare.py`

**Fungsi.** Mengubah file mentah menjadi data bersih yang siap dipakai split, tanpa mempelajari statistik apa pun dari data (jadi belum ada risiko kebocoran).

**Alur.**
1. Baca `data/raw/<ARCH>/pcap.parquet`.
2. Simpan hanya baris `Benign` (label 0) dan `Mirai` (label 1). Famili lain dan "Unknown" dibuang.
3. Kolom `Hash`, `Arch`, `MalwareFamily` tidak dipakai sebagai fitur (tersisa 39 kolom fitur). Nilai `inf` diubah menjadi `NaN`.
4. Cari vektor fitur yang persis sama tetapi muncul dengan dua label berbeda. Semua baris dengan vektor itu dibuang, karena tidak mungkin diklasifikasikan benar.
5. Bentuk **grup**: hash yang berbagi minimal satu vektor fitur yang sama digabung (berantai) menjadi satu grup. Grup menjadi unit split di tahap 02.
6. Cek otomatis: tidak ada grup yang berisi dua label, dan tidak ada hash yang terpecah ke dua grup.
7. Tulis `data/processed/<ARCH>/clean.parquet` dan laporan `output/reports/01_prepare_<ARCH>.json`.

`self_check()` juga dijalankan setiap kali: menguji logika pembentukan grup dengan contoh empat hash.

**Hasil** (log: `output/logs/01_prepare.log`, 14 detik).

| Arsitektur | Baris Benign + Mirai | Sel NaN atau inf | Baris konflik dibuang | Benign (baris / hash / grup) | Mirai (baris / hash / grup) |
|---|---|---|---|---|---|
| ARM | 559.563 | 1.434 | 78 | 51.752 / 1.980 / 1.954 | 507.733 / 2.795 / 2.760 |
| MIPS | 686.478 | 1.218 | 0 | 83.968 / 2.617 / 2.613 | 602.510 / 1.616 / 1.509 |
| MIPSEL | 650.225 | 1.182 | 2 | 81.253 / 2.511 / 2.509 | 568.970 / 1.534 / 1.434 |
| x86 | 402.430 | 1.380 | 0 | 82.622 / 2.570 / 2.570 | 319.808 / 1.657 / 1.578 |

**Yang terbaca dari hasil.**
- Mirai mayoritas dalam jumlah baris di keempat arsitektur: rasio Mirai terhadap Benign sekitar 9,8 : 1 di ARM, 7,2 : 1 di MIPS, 7,0 : 1 di MIPSEL, dan 3,9 : 1 di x86.
- Dalam jumlah hash keadaannya berbeda: di ARM Mirai punya lebih banyak hash (2.795 vs 1.980), tetapi di MIPS, MIPSEL, dan x86 Benign punya lebih banyak hash (misalnya MIPS 2.617 Benign vs 1.616 Mirai). Artinya satu hash Mirai rata-rata menghasilkan jauh lebih banyak baris daripada satu hash Benign.
- Baris konflik sangat sedikit (78 di ARM, 2 di MIPSEL, 0 di MIPS dan x86), jadi tidak ada batas performa yang berarti dari label bertabrakan.
- Jumlah grup lebih sedikit dari jumlah hash (contoh Mirai MIPS: 1.616 hash menjadi 1.509 grup), artinya sebagian hash memang berbagi vektor fitur identik dan harus dijaga di sisi yang sama saat split.

---

## Tahap 02: `02_split.py`

**Fungsi.** Membagi data per grup menjadi test terkunci dan data latih berfold, serta menentukan daftar fitur akhir.

**Alur.**
1. Baca `clean.parquet`.
2. Grup dominan (lebih dari 1% baris kelasnya) dipisahkan dan dipaksa masuk data latih.
3. Sisa grup dibagi dengan `StratifiedGroupKFold` 5 fold; satu fold (sekitar 20%) menjadi **test terkunci**, empat fold lainnya menjadi data latih.
4. Grup non-dominan di data latih dibagi lagi menjadi 3 fold validasi. Kolom `fold` disimpan (nilai -1 untuk grup dominan, selalu ikut latih).
5. Fitur konstan dicari **di data latih saja** dan dibuang.
6. Cek otomatis: tidak ada hash atau grup yang sama di latih dan test, tidak ada grup dominan di test, tidak ada grup yang sama antara fold validasi dan bagian latih fold itu.
7. Tulis `train.parquet`, `test.parquet` (hanya ditulis, tidak dibaca), dan `splits/<ARCH>/split.json`.

**Hasil** (log: `output/logs/02_split.log`, 18 detik).

| Arsitektur | Fitur akhir | Fitur konstan dibuang | Grup dominan | Latih Benign / Mirai (baris) | Test Benign / Mirai (baris) | Porsi Mirai latih / test |
|---|---|---|---|---|---|---|
| ARM | 36 | SMTP, SSH, IRC | 2 | 41.399 / 435.826 | 10.353 / 71.907 | 0,913 / 0,874 |
| MIPS | 36 | SMTP, SSH, IRC | 3 | 67.167 / 493.702 | 16.801 / 108.808 | 0,880 / 0,866 |
| MIPSEL | 36 | SMTP, SSH, IRC | 4 | 65.000 / 468.623 | 16.253 / 100.347 | 0,878 / 0,861 |
| x86 | 37 | SMTP, IRC | 4 | 66.097 / 259.716 | 16.525 / 60.092 | 0,797 / 0,784 |

Jumlah hash: ARM latih 3.820 dan test 955; MIPS 3.394 dan 839; MIPSEL 3.249 dan 796; x86 3.386 dan 841. Porsi Mirai di tiap fold validasi sama dengan porsi di test untuk arsitektur itu (ARM 0,874; MIPS 0,866; MIPSEL 0,861; x86 0,784), jadi ketiga fold dan test punya komposisi kelas yang sebanding.

**Yang terbaca dari hasil.**
- Porsi Mirai di test sedikit lebih rendah daripada di data latih. Penyebabnya wajar: grup dominan (semuanya Mirai) selalu masuk data latih, sehingga menambah porsi Mirai di latih saja. Test dan fold validasi tetap pada distribusi asli grup non-dominan.
- SSH konstan di tiga arsitektur tetapi bervariasi di x86, sehingga x86 punya satu fitur lebih banyak (37). Ini diputuskan dari data latih, bukan dari data lain.
- Test berisi 20% hash (sekitar 840 sampai 955 hash per arsitektur), cukup untuk metrik per hash.
- Proporsi test terhadap seluruh baris sekitar 15% sampai 19%, bukan tepat 20%, karena baris grup dominan tidak ikut dihitung dalam pembagian 5 fold.

---

## Tahap 03: `03_cv.py`

**Fungsi.** Validasi silang 3 fold di data latih untuk 8 konfigurasi (RF dan XGB × semua fitur dan SHAP × tanpa dan dengan SMOTE-ENN). Hasil tahap ini menjadi dasar jawaban RQ1 sampai RQ3.

**Alur untuk satu fold k dan satu model.**
1. Pisahkan bagian latih (fold selain k, termasuk grup dominan) dan bagian validasi (fold k). Cek bahwa tidak ada grup yang sama di keduanya.
2. `full_none`: fit imputer median di bagian latih, latih model dengan semua fitur, prediksi validasi.
3. Dari model `full_none` tadi, hitung seleksi SHAP (500 baris asli per kelas dari bagian latih). Simpan daftar fitur dan nilai SHAP.
4. `full_smoteenn`: fit imputer, resampling SMOTE-ENN pada bagian latih, latih model, prediksi validasi (tidak di-resample).
5. `shap_none` dan `shap_smoteenn`: sama, tetapi hanya dengan fitur terpilih SHAP, dengan imputer yang di-fit ulang pada kolom itu.
6. Simpan metrik, prediksi, dan fitur SHAP fold itu ke `output/<ARCH>/cv/parts/`. Fold yang sudah selesai dilewati jika script dijalankan ulang.
7. Setelah 3 fold, gabungkan menjadi `metrics_folds.csv`, `oof_predictions.parquet`, dan `summary.csv` (rata-rata dan simpangan baku antar fold).

**Hasil** (log: `output/logs/03_cv_<ARCH>.log`; angka di bawah adalah rata-rata 3 fold validasi).

Waktu jalan per arsitektur: ARM 78 menit, MIPS 82 menit, MIPSEL 75 menit, x86 26 menit. Sebagian besar waktu dipakai SMOTE-ENN (satu fit sekitar 5 sampai 7 menit di ARM, MIPS, dan MIPSEL, sekitar 2 menit di x86). Satu fit tanpa resampling hanya 1 sampai 8 detik.

F1 Macro dan FN/FP (rata-rata per fold), tanpa dan dengan SMOTE-ENN, semua fitur:

| Arsitektur | Konfigurasi | F1 Macro | Balanced Acc | MCC | FN | FP |
|---|---|---|---|---|---|---|
| ARM | RF | 0,8098 | 0,8190 | 0,6200 | 5.205 | 4.246 |
| ARM | XGB | 0,8341 | 0,8748 | 0,6761 | 6.412 | 2.532 |
| ARM | RF + SMOTE-ENN | 0,8427 | 0,9439 | 0,7224 | 9.467 | 185 |
| ARM | XGB + SMOTE-ENN | 0,8417 | 0,9471 | 0,7230 | 9.739 | 58 |
| MIPS | RF | 0,9782 | 0,9840 | 0,9565 | 1.179 | 534 |
| MIPS | XGB | 0,9800 | 0,9886 | 0,9603 | 1.262 | 318 |
| MIPS | RF + SMOTE-ENN | 0,9779 | 0,9924 | 0,9566 | 1.684 | 83 |
| MIPS | XGB + SMOTE-ENN | 0,9782 | 0,9928 | 0,9573 | 1.675 | 65 |
| MIPSEL | RF | 0,9793 | 0,9847 | 0,9587 | 1.077 | 487 |
| MIPSEL | XGB | 0,9812 | 0,9893 | 0,9626 | 1.148 | 278 |
| MIPSEL | RF + SMOTE-ENN | 0,9786 | 0,9921 | 0,9579 | 1.552 | 91 |
| MIPSEL | XGB + SMOTE-ENN | 0,9788 | 0,9925 | 0,9584 | 1.550 | 75 |
| x86 | RF | 0,9748 | 0,9779 | 0,9496 | 1.073 | 681 |
| x86 | XGB | 0,9774 | 0,9830 | 0,9551 | 1.144 | 434 |
| x86 | RF + SMOTE-ENN | 0,9731 | 0,9855 | 0,9473 | 1.742 | 162 |
| x86 | XGB + SMOTE-ENN | 0,9728 | 0,9864 | 0,9468 | 1.839 | 92 |

Seleksi SHAP: jumlah fitur terpilih dan kestabilannya antar fold (Jaccard rata-rata dari tiga pasangan fold).

| Arsitektur | Model | Fitur terpilih per fold (dari 36 atau 37) | Jaccard antar fold |
|---|---|---|---|
| ARM | RF | 16, 17, 16 | 0,886 |
| ARM | XGB | 15, 15, 15 | 0,736 |
| MIPS | RF | 17, 17, 17 | 0,926 |
| MIPS | XGB | 17, 17, 18 | 0,794 |
| MIPSEL | RF | 17, 17, 17 | 1,000 |
| MIPSEL | XGB | 16, 17, 17 | 0,793 |
| x86 | RF | 18, 19, 18 | 0,965 |
| x86 | XGB | 18, 16, 17 | 0,759 |

Perubahan akibat SHAP (konfigurasi `shap_*` dikurangi `full_*`, rata-rata 3 fold, tanpa resampling): selisih F1 Macro berkisar dari -0,0012 (ARM XGB) sampai +0,0003 (ARM RF, rata-rata selisih per fold), dan di enam konfigurasi lainnya antara -0,0001 dan -0,0006; jumlah fitur turun sekitar separuh (36 menjadi 15 sampai 17, atau 37 menjadi 17 sampai 18; ini angka per fold, model final 15 sampai 17 dan 17 sampai 19 di x86). Dengan SMOTE-ENN selisih terbesar adalah ARM XGB -0,0014 (jelas menurut aturan).

**Yang terbaca dari hasil.** Ini angka deskriptif dari 3 fold. Penilaian "efek jelas" menurut aturan yang ditetapkan di awal dihitung di tahap 05.
- **ARM jauh lebih sulit** daripada arsitektur lain: F1 Macro terbaik sekitar 0,84, dibanding 0,97 sampai 0,98 di MIPS, MIPSEL, dan x86. Gap ini ada di semua konfigurasi, jadi bukan ulah satu model.
- **SMOTE-ENN menukar FP dengan FN.** Di semua arsitektur dan kedua model, FP turun tajam (contoh ARM XGB dari 2.532 ke 58) sedangkan FN naik (ARM XGB dari 6.412 ke 9.739; MIPS RF dari 1.179 ke 1.684). Balanced Accuracy naik, F1 Macro naik di ARM, tetapi di MIPS, MIPSEL, dan x86 F1 Macro tidak naik (selisih sekitar -0,0003 sampai -0,0046). Total error (FP + FN) di validasi silang justru naik di semua arsitektur dan kedua model (contoh MIPS RF: 1.713 menjadi 1.767; ARM XGB: 8.944 menjadi 9.797). Jadi SMOTE-ENN tidak boleh disebut meningkatkan performa secara umum.
- **XGB dan RF dekat.** Tanpa resampling, XGB lebih tinggi daripada RF di F1 Macro pada keempat arsitektur, dengan selisih 0,0018 sampai 0,0243 (terbesar di ARM). Dengan SMOTE-ENN selisihnya hampir hilang (paling besar 0,0010, dan arahnya tidak seragam: XGB sedikit lebih tinggi di MIPS dan MIPSEL, sedikit lebih rendah di ARM dan x86).
- **SHAP memangkas sekitar separuh fitur tanpa mengubah metrik secara berarti.** Selisih F1 Macro CV paling besar hanya 0,0012 tanpa resampling dan 0,0014 dengan SMOTE-ENN (ARM XGB, jelas menurut aturan). Ini sejalan dengan sebutan "reduksi fitur", bukan "peningkatan akurasi".
- **Pilihan fitur SHAP lebih stabil untuk RF** (Jaccard 0,89 sampai 1,00) **daripada XGB** (0,74 sampai 0,79).
- **Tidak ada tanda kebocoran atau bug.** Tidak ada konfigurasi yang bernilai sempurna atau mendekati 0,5, simpangan baku F1 antar fold kecil (maksimal 0,0024), dan hasilnya konsisten di keempat arsitektur.

---

## Tahap 04: `04_final_test.py`

**Fungsi.** Melatih 8 model final pada seluruh data latih lalu mengevaluasinya sekali pada test terkunci. Satu-satunya script yang boleh membaca test.

**Alur.**
1. Latih 8 model pada seluruh `train.parquet` dan simpan ke `output/<ARCH>/test/models/`. Seleksi SHAP final dihitung dari seluruh data latih.
2. Baru setelah delapan model ada, baca `test.parquet` dan cek tidak ada hash test di data latih.
3. Untuk tiap model: prediksi test (tanpa resampling, ambang 0,5), hitung metrik per baris dan per hash, catat waktu inferensi dan ukuran model.
4. Simpan hasil. `test_metrics.csv` ditulis paling akhir; jika file itu sudah ada, script menolak berjalan lagi.

**Hasil** (log: `output/logs/04_final_<ARCH>.log`). Waktu per arsitektur: ARM 41 menit, MIPS 52 menit, MIPSEL 48 menit, x86 17 menit. Semua exit 0, dan setiap arsitektur menghasilkan 8 model, `test_metrics.csv`, `test_metrics_per_hash.csv`, `test_predictions.parquet`, dan `shap_features_final.json`. Pengecekan otomatis lolos: tidak ada hash test di data latih. Test dibuka satu kali; dijalankan ulang, script menolak.

Ukuran test: ARM 82.260 baris (397 hash Benign, 558 hash Mirai); MIPS 125.609 baris (523, 316); MIPSEL 116.600 baris (503, 293); x86 76.617 baris (514, 327).

Metrik test per baris untuk konfigurasi semua fitur:

| Arsitektur | Konfigurasi | F1 Macro | Balanced Acc | MCC | ROC-AUC | PR-AUC | FN | FP |
|---|---|---|---|---|---|---|---|---|
| ARM | RF | 0,8156 | 0,8271 | 0,6320 | 0,9598 | 0,9941 | 3.898 | 3.018 |
| ARM | XGB | 0,8388 | 0,8832 | 0,6866 | 0,9643 | 0,9951 | 4.852 | 1.720 |
| ARM | RF + SMOTE-ENN | 0,8417 | 0,9438 | 0,7210 | 0,9525 | 0,9905 | 7.173 | 131 |
| ARM | XGB + SMOTE-ENN | 0,8401 | 0,9469 | 0,7209 | 0,9615 | 0,9947 | 7.421 | 30 |
| MIPS | RF | 0,9763 | 0,9836 | 0,9528 | 0,9976 | 0,9996 | 1.004 | 397 |
| MIPS | XGB | 0,9778 | 0,9881 | 0,9560 | 0,9984 | 0,9998 | 1.090 | 230 |
| MIPS | RF + SMOTE-ENN | 0,9754 | 0,9919 | 0,9517 | 0,9950 | 0,9987 | 1.432 | 52 |
| MIPS | XGB + SMOTE-ENN | 0,9754 | 0,9921 | 0,9518 | 0,9976 | 0,9996 | 1.439 | 44 |
| MIPSEL | RF | 0,9787 | 0,9842 | 0,9575 | 0,9978 | 0,9996 | 825 | 380 |
| MIPSEL | XGB | 0,9806 | 0,9888 | 0,9615 | 0,9985 | 0,9998 | 883 | 220 |
| MIPSEL | RF + SMOTE-ENN | 0,9791 | 0,9926 | 0,9589 | 0,9957 | 0,9989 | 1.146 | 56 |
| MIPSEL | XGB + SMOTE-ENN | 0,9791 | 0,9931 | 0,9590 | 0,9976 | 0,9996 | 1.167 | 35 |
| x86 | RF | 0,9757 | 0,9788 | 0,9515 | 0,9967 | 0,9989 | 784 | 484 |
| x86 | XGB | 0,9782 | 0,9839 | 0,9565 | 0,9983 | 0,9995 | 847 | 299 |
| x86 | RF + SMOTE-ENN | 0,9743 | 0,9864 | 0,9495 | 0,9924 | 0,9969 | 1.264 | 103 |
| x86 | XGB + SMOTE-ENN | 0,9740 | 0,9873 | 0,9491 | 0,9971 | 0,9993 | 1.334 | 53 |

Tabel lengkap untuk kedelapan konfigurasi (termasuk yang memakai fitur SHAP) ada di `output/tables/tab3_test.csv`.

Metrik per hash (satu hash dianggap Mirai jika rata-rata probabilitas semua flow-nya 0,5 atau lebih). Angka FN adalah jumlah **hash Mirai** yang lolos, dari total hash Mirai di test:

| Arsitektur | Hash Mirai di test | RF | XGB | XGB + SMOTE-ENN |
|---|---|---|---|---|
| ARM | 558 | 110 lolos (19,7%) | 134 lolos (24,0%) | 272 lolos (48,7%) |
| MIPS | 316 | 0 | 0 | 4 |
| MIPSEL | 293 | 0 | 0 | 1 |
| x86 | 327 | 2 | 2 | 14 |

Di semua konfigurasi tanpa resampling, FP per hash sama dengan nol di MIPS, MIPSEL, dan x86; di ARM FP per hash hanya 5 (RF) atau 1 (XGB) dengan semua fitur, dan 7 (RF) atau 0 (XGB) dengan fitur SHAP.

Efisiensi (satu kali pengukuran, hanya deskriptif): waktu latih tanpa resampling 1 sampai 12 detik. Dengan SMOTE-ENN: ARM sekitar 510 sampai 620 detik (satu pengecualian, ARM shap_smoteenn_XGB, 26 detik yang belum dijelaskan), MIPS 640 sampai 800 detik, MIPSEL 580 sampai 720 detik, x86 180 sampai 230 detik. Untuk konfigurasi semua fitur, waktu inferensi RF 3,4 sampai 7,0 ms per 1.000 baris dan XGB 0,55 sampai 0,77 ms per 1.000 baris; ukuran file model RF 3,8 sampai 49,8 MB (model RF setelah SMOTE-ENN jauh lebih kecil, sebabnya belum diperiksa) dan XGB sekitar 0,1 MB.

**Yang terbaca dari hasil.**
- **Hasil test konsisten dengan validasi silang.** Contoh F1 Macro XGB semua fitur, CV lawan test: ARM 0,8341 dan 0,8388; MIPS 0,9800 dan 0,9778; MIPSEL 0,9812 dan 0,9806; x86 0,9774 dan 0,9782. Selisih terbesar 0,0047. Tidak ada tanda pemilihan konfigurasi yang terlalu pas ke validasi.
- **ARM tetap yang terburuk di test**, bukan kebetulan satu fold. F1 Macro 0,8151 sampai 0,8417 (8 konfigurasi) dibanding 0,97 sampai 0,98.
- **Pada tingkat hash, kesulitan ARM lebih jelas.** Di MIPS dan MIPSEL, tanpa resampling hampir semua hash Mirai terdeteksi (0 lolos), tetapi di ARM 19,7% (RF) sampai 24,0% (XGB) hash Mirai lolos. Penyebab belum diperiksa. Zhang dkk. (2026) menyebut kemungkinan sampel Mirai yang tidak aktif di sandbox, tetapi hal itu belum diuji di sini.
- **SMOTE-ENN sangat merugikan di ARM pada tingkat hash**: XGB kehilangan 272 dari 558 hash Mirai (48,7%), dibanding 134 tanpa resampling. Metrik per baris menyembunyikan ini (F1 Macro per baris naik sedikit).
- **Pengukuran inferensi dan waktu hanya sekali jalan** dan bisa dipengaruhi beban mesin, jadi hanya dilaporkan deskriptif, bukan sebagai klaim efisiensi.

---

## Tahap 05: `05_report.py`

**Fungsi.** Membuat tabel dan gambar hanya dari file hasil yang sudah tersimpan. Tidak melatih model dan tidak membaca test.

**Alur.** Baca metrik CV dan test, hitung selisih berpasangan per fold untuk tiga efek (RQ1: XGB dikurangi RF; RQ2: SMOTE-ENN dikurangi tanpa; RQ3: SHAP dikurangi semua fitur), tandai sebuah efek "jelas" jika nilai mutlak rata-rata selisih lebih besar dari simpangan baku selisih, hitung berapa arsitektur dari empat yang jelas, lalu hitung Jaccard fitur SHAP antar arsitektur dan antar fold, dan gambar.

**Hasil** (log: `output/logs/05_report.log`, exit 0). Terbentuk 8 tabel di `output/tables/` dan 4 gambar di `output/figures/`. Keempat gambar sudah dilihat; label legenda dan sumbu terbaca.

| File | Isi |
|---|---|
| `tab1_data.csv` | jumlah baris, hash, grup per kelas, latih dan test |
| `tab2_cv.csv` | rata-rata dan simpangan baku metrik validasi silang per konfigurasi |
| `tab3_test.csv` | metrik test per konfigurasi, plus waktu latih, waktu inferensi, ukuran model |
| `tab4_efek_per_arsitektur.csv` | selisih berpasangan per fold dan status "jelas", per arsitektur |
| `tab4b_ringkasan_efek.csv` | berapa arsitektur dari empat yang efeknya jelas |
| `tab5_test_per_hash.csv` | metrik test per hash |
| `tab6_fitur_shap.csv` | fitur terpilih SHAP final |
| `tab7_jaccard_fitur.csv` | Jaccard fitur antar arsitektur dan antar fold, fitur bersama |
| `fig1` sampai `fig4` | F1/FN/FP test, confusion matrix, ROC, 10 fitur SHAP teratas |

Aturan "jelas" menghitung apakah |rata-rata selisih per fold| lebih besar daripada simpangan baku selisih per fold. Aturan ini tidak memuat arah efek, jadi arahnya selalu dicek per arsitektur (di bawah).

---

## Tahap 06 (tambahan, post-hoc): `06_posthoc_hash.py`

**Fungsi.** Menjawab pertanyaan yang muncul setelah tahap 04: kenapa 19,7% (RF) sampai 24,0% (XGB) hash Mirai di ARM lolos, padahal di MIPS dan MIPSEL hampir tidak ada? Ini analisis tambahan yang dibuat **setelah** melihat hasil test, jadi statusnya deskriptif dan tidak boleh dipakai untuk mengubah desain atau memilih model.

**Alur.** Membaca hanya `output/<ARCH>/test/test_predictions.parquet` (prediksi yang sudah tersimpan). Tidak membaca file test dan tidak melatih apa pun. Per hash dihitung jumlah flow di test, rata-rata probabilitas Mirai, dan apakah hash Mirai itu lolos (rata-rata di bawah 0,5). Lalu hash Mirai dikelompokkan menurut jumlah flow. Keluaran: `tab8_hash_lolos_ringkasan.csv` dan `tab9_hash_mirai_lolos_per_jumlah_flow.csv` (isinya hanya konfigurasi XGB `full_none`, tanpa kolom konfigurasi); log di `output/logs/06_posthoc_hash.log`.

**Hasil.** Median jumlah flow per hash:

| Arsitektur | Hash Mirai di test | Median flow hash Mirai yang terdeteksi (XGB) | Median flow hash Benign |
|---|---|---|---|
| ARM | 558 | 43,5 | 26 |
| MIPS | 316 | 346 | 31 |
| MIPSEL | 293 | 342 | 31 |
| x86 | 327 | 167 | 32 |

Di ARM, hash Mirai yang lolos (XGB tanpa resampling, 134 hash) punya median 25 flow, hampir sama dengan hash Benign (26 flow). Hash Mirai ARM menurut jumlah flow (XGB tanpa resampling):

| Jumlah flow per hash | Hash Mirai | Lolos | Persen lolos |
|---|---|---|---|
| 11 sampai 20 | 2 | 2 | 100,0% |
| 21 sampai 50 | 356 | 132 | 37,1% |
| 51 sampai 100 | 34 | 0 | 0,0% |
| lebih dari 100 | 166 | 0 | 0,0% |

Di MIPS dan MIPSEL, hampir semua hash Mirai punya lebih dari 100 flow (276 dari 316 dan 254 dari 293), dan tidak ada yang lolos. Di x86, 215 dari 327 hash Mirai punya lebih dari 100 flow; hanya 2 hash lolos (satu dengan 1 sampai 5 flow, satu dengan 21 sampai 50).

Hash yang lolos menyumbang sebagian besar FN per baris di ARM: 2.763 dari 3.898 baris FN pada RF (71%), 3.347 dari 4.852 pada XGB (69%), dan 7.144 dari 7.421 pada XGB dengan SMOTE-ENN (96%).

**Yang terbaca.**
- Di ARM, 64% hash Mirai (356 dari 558) punya 21 sampai 50 flow, ukuran yang sama dengan hash Benign. Hampir semua hash yang lolos ada di kelompok ini. Tidak ada satu pun hash Mirai dengan lebih dari 50 flow yang lolos (0 dari 200).
- Di MIPS dan MIPSEL, hash Mirai hampir semuanya besar (median sekitar 340 flow), sehingga mudah dibedakan dari Benign (median 31).
- SMOTE-ENN memperburuk keadaan di ARM terutama pada hash kecil: median flow hash yang lolos tetap sekitar 25 sampai 26, tetapi jumlah hash yang lolos naik dari 134 menjadi 272.

**Batas penafsiran.**
1. Ini korelasi pada data test, bukan bukti sebab. Hasil ini **sejalan** dengan dugaan bahwa sebagian sampel Mirai ARM menghasilkan jejak jaringan sekecil trafik Benign (misalnya karena tidak aktif penuh di sandbox, seperti yang disebut Zhang dkk., 2026), tetapi dugaan itu tidak diuji di sini. Data tidak memuat status eksekusi sampel.
2. Jumlah flow per hash adalah sifat data hasil sandbox, bukan fitur yang dipakai model. Fitur model hanya statistik tiap flow.
3. Analisis ini dibuat setelah melihat hasil test dan terbatas pada satu split. Perlakukan sebagai penjelasan awal untuk pembahasan, bukan temuan yang sudah teruji.

---

## Ringkasan jawaban per pertanyaan penelitian

Semua kalimat di bawah menyebut metrik, model, dan jumlah arsitektur dari empat, sesuai aturan klaim di `CLAUDE.md`. Angka berasal dari validasi silang (`tab4_efek_per_arsitektur.csv`); hasil test dipakai sebagai konfirmasi.

**RQ1: RF dibanding XGBoost.**
- Tanpa resampling dan dengan semua fitur, F1 Macro XGB lebih tinggi daripada RF di 4 dari 4 arsitektur dan selisihnya jelas menurut aturan di keempatnya (ARM +0,0244; MIPS +0,0018; MIPSEL +0,0019; x86 +0,0026). XGB punya FN lebih tinggi (rata-rata +358 per fold) dan FP lebih rendah (rata-rata -596), jelas di 4 dari 4 arsitektur. Pola yang sama muncul di test (contoh MIPS: F1 Macro RF 0,9763, XGB 0,9778).
- Dengan SMOTE-ENN, F1 Macro tidak lagi berbeda secara berarti: selisih jelas hanya di 2 dari 4 arsitektur dan arahnya berlawanan (ARM -0,0010, MIPS +0,0003).
- Selisih di MIPS, MIPSEL, dan x86 kecil (sekitar 0,002), dan hanya di ARM selisihnya besar.

**RQ2: efek SMOTE-ENN.**
- FN naik dan FP turun di 4 dari 4 arsitektur, untuk RF maupun XGB, dengan semua fitur (RF: FN +1.478 dan FP -1.357 per fold rata-rata; XGB: FN +1.210 dan FP -818).
- Total error naik di semua arsitektur dan kedua model pada validasi silang. Di test ada satu pengecualian tipis: MIPSEL RF turun dari 1.205 menjadi 1.202 (semua fitur) dan dari 1.242 menjadi 1.240 (SHAP). F1 Macro test MIPSEL RF juga naik tipis (0,9787 menjadi 0,9791).
- F1 Macro XGB naik di ARM (+0,0076) dan turun di MIPS (-0,0018), MIPSEL (-0,0024), dan x86 (-0,0046), semuanya jelas menurut aturan. F1 Macro RF naik di ARM (+0,0329), turun di x86 (-0,0016), dan tidak jelas di MIPS dan MIPSEL.
- Balanced Accuracy naik di 4 dari 4 arsitektur untuk RF dan XGB. Kenaikan itu datang dari turunnya FP pada kelas Benign yang kecil, bukan dari lebih banyak Mirai yang terdeteksi.
- Pada tingkat hash di ARM, SMOTE-ENN membuat XGB melewatkan 272 dari 558 hash Mirai di test (tanpa resampling 134).
- Jadi SMOTE-ENN menukar alarm palsu dengan serangan yang lolos. Tidak ada dasar untuk menyebutnya meningkatkan performa.

**RQ3: efek seleksi SHAP.**
- Jumlah fitur turun dari 36 menjadi 15 sampai 17 (ARM, MIPS, MIPSEL) dan dari 37 menjadi 17 sampai 19 (x86), untuk model final.
- Perubahan F1 Macro sangat kecil. Tanpa resampling, RF: jelas dan negatif di 3 dari 4 arsitektur (MIPS -0,0006; MIPSEL -0,0003; x86 -0,0006), tidak jelas di ARM (+0,0003). XGB: jelas hanya di 1 dari 4 arsitektur (MIPSEL, -0,0001).
- Perubahan FN dan FP kecil dan arahnya tidak seragam (contoh RF: FN turun 30 di ARM tetapi naik 22 di MIPS dan 30 di x86).
- Hasil test: F1 Macro ARM RF 0,8156 dengan semua fitur dan 0,8151 dengan SHAP (-0,0005). Di CV selisih ARM RF +0,0003, jadi arahnya berlawanan; keduanya kecil dan tidak jelas menurut aturan. Perubahan terbesar: ARM XGB dengan SMOTE-ENN -0,0014 (CV, jelas); di test ARM XGB tanpa resampling 0,8388 menjadi 0,8374 (-0,0014).
- Karena V3 tidak membandingkan SHAP dengan metode seleksi lain, tidak ada klaim bahwa SHAP lebih baik daripada alternatif.

**RQ4: perbedaan antar arsitektur dan stabilitas fitur.**
- ARM berbeda dari tiga arsitektur lain: F1 Macro 0,8151 sampai 0,8417 lawan 0,97 sampai 0,98, dan 19,7% (RF) sampai 24,0% (XGB) hash Mirai lolos tanpa resampling (arsitektur lain hampir 0).
- Fitur terpenting konsisten: TCP masuk lima fitur teratas di semua delapan kombinasi arsitektur dan model. Telnet dan syn_flag_number juga masuk lima teratas di tujuh kombinasi; satu pengecualian adalah ARM RF, di mana syn_flag_number berada di urutan ke-6 dan Telnet tidak masuk sepuluh teratas (ARM RF lebih bergantung pada Header_Length, Rate, dan IAT). Pola ini sesuai pola pemindaian Telnet oleh Mirai, tetapi hubungan sebab belum diuji.
- Fitur terpilih yang sama di keempat arsitektur: 16 fitur untuk RF dan 11 fitur untuk XGB.
- Jaccard fitur terpilih antar arsitektur: RF 0,889 sampai 1,000; XGB 0,600 sampai 0,789. Antar fold dalam satu arsitektur: RF 0,886 sampai 1,000; XGB 0,736 sampai 0,794.
- Skala nilai SHAP RF (sekitar 0,09) dan XGB (sekitar 3) berbeda satuan, jadi besaran tidak dibandingkan antar model; hanya urutan fitur yang dibandingkan.

## Keterbatasan dan catatan eksekutor

1. **Hanya 3 fold.** Aturan "jelas" bukan uji signifikansi. Dengan simpangan baku dari 3 nilai, beberapa selisih yang sangat kecil (contoh 0,0001) bisa ditandai jelas. Baca selisih beserta besarnya, bukan hanya status jelas.
2. **Satu pengukuran waktu.** Waktu latih, waktu inferensi, dan ukuran model berasal dari satu kali jalan, bukan ulangan.
3. **Satu pengecualian waktu yang belum dijelaskan:** ARM shap_smoteenn_XGB selesai dalam 26 detik padahal SMOTE-ENN konfigurasi lain di ARM butuh 500 sampai 600 detik (juga terlihat di validasi silang, 29 detik rata-rata). Sebabnya belum diperiksa. Karena itu waktu resampling tidak dipakai sebagai klaim efisiensi.
4. **Penyebab kesulitan ARM hanya dijelaskan secara deskriptif** (tahap 06): hash Mirai yang lolos adalah hash dengan sedikit flow, sebesar hash Benign. Sebab pastinya (misalnya sampel tidak aktif di sandbox) belum diuji.
5. **Satu split test per arsitektur.** Tidak ada interval kepercayaan untuk metrik test.
6. **Tidak ada penyimpangan dari desain yang dikunci** (`design-locked`). `config.py` tidak diubah sejak tag, dan tabel deviasi di `docs/04_cara_menjalankan.md` tetap kosong.


## Tahap 09 (tambahan, post hoc): angka untuk tabel tambahan pada revisi naskah

Dijalankan 2 Desember 2026 dengan `script/09_analisis_revisi.py`. Hanya data bersih (`data/processed/<ARCH>/clean.parquet`), `split.json`, `metrics_folds.csv`, dan prediksi test tersimpan yang dibaca; tidak ada model dilatih ulang dan `test.parquet` tidak dibaca. Keluaran: `tab14` sampai `tab18` di `output/tables`.

- `tab14_ukuran_grup.csv`: grup berisi lebih dari satu hash hanya 47 (ARM), 72 (MIPS), 48 (MIPSEL), dan 55 (x86); hash terbanyak dalam satu grup 7, 24, 35, dan 6.
- `tab15_grup_dominan.csv`: di ARM 12 hash dengan median 3.085 flow per hash (Mirai non-dominan: 31); 140.284 vektor fitur unik dari 148.241 baris (1,06 baris per vektor unik), jadi bukan duplikat persis. Kemiripan yang tidak identik tidak diukur.
- `tab16_flow_per_hash.csv`: median, Q1, Q3, minimum, maksimum flow per hash per kelas dan arsitektur.
- `tab17_rentang_fold_selisih.csv`: rata-rata dan SD sama dengan `tab4`; ditambah minimum dan maksimum selisih antar tiga fold.
- `tab18_transisi_rf_xgb.csv`: di ARM, dari 558 hash Mirai, 96 lolos pada RF dan XGB, 14 hanya pada RF, 38 hanya pada XGB. Selisih hash lolos (XGB dikurangi RF) +24, interval bootstrap berpasangan 95% 10 sampai 38 (1.000 ulangan, seed 42). Di MIPS dan MIPSEL tidak ada hash Mirai yang lolos pada kedua model, dan di x86 hanya 2 hash lolos pada keduanya.

Status: post hoc dan deskriptif, satu pembagian test per arsitektur. Ambang resmi tetap 0,5.