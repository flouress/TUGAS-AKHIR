# 03. Metode dan Pipeline

Bagian ini menjelaskan apa yang dikerjakan setiap script dan kenapa. Tujuannya agar penulis bisa menjelaskan setiap langkah di sidang tanpa membuka kode.

## Gambaran alur

```
data/raw/<ARCH>/pcap.parquet
   │  01_prepare.py   filter Benign/Mirai, inf -> NaN, buang baris konflik, bentuk grup
   ▼
clean.parquet
   │  02_split.py     test terkunci ~20% per grup, 3 fold CV per grup, fitur konstan dari data latih
   ▼
train.parquet (+ kolom fold)            test.parquet (tidak disentuh sampai tahap 04)
   │  03_cv.py        8 konfigurasi x 3 fold
   ▼
output/<ARCH>/cv/   metrik per fold, prediksi out-of-fold, fitur SHAP per fold
   │  04_final_test.py  8 model final di seluruh data latih -> baca test -> evaluasi sekali
   ▼
output/<ARCH>/test/  metrik test, metrik per hash, prediksi test, model, fitur SHAP final
   │  05_report.py    tabel dan gambar dari file tersimpan saja
   ▼
output/tables/, output/figures/
```

## Pencegahan kebocoran data (ringkasan untuk sidang)

| Risiko | Pencegahan di V3 | Bukti otomatis |
|---|---|---|
| Flow dari sampel malware yang sama ada di latih dan test | Split per grup hash | `assert` di 02 dan 04; `audit/check_leakage.py` |
| Baris kembar dari hash berbeda di latih dan test | Hash yang berbagi vektor identik digabung jadi satu grup | `assert` di 01 |
| Test ikut dipakai melatih, memilih fitur, atau menyeimbangkan | Hanya 04 yang membaca test, dan hanya setelah semua model selesai dilatih | `audit/check_leakage.py` memeriksa kode semua script |
| Statistik imputasi dari data validasi/test | Imputer median di-fit pada bagian latih saja | Kode `fit_config` di `utils.py` |
| SMOTE-ENN sebelum split | SMOTE-ENN hanya pada bagian latih tiap fold | Kode `fit_config`; validasi dan test tidak pernah di-resample |
| SHAP dihitung dengan data validasi/test | SHAP dari model full_none pada bagian latih yang sama | Kode `03_cv.py`, `04_final_test.py` |
| Test dipakai berkali-kali sampai hasilnya bagus | 04 berhenti jika hasil test sudah ada | Pesan "test sudah pernah dievaluasi" |
| Kolom identitas jadi fitur | `Hash`, `Arch`, `MalwareFamily` dibuang dari fitur | `DROP_COLS` di `config.py` |

## Script 01: `01_prepare.py`

Lihat [02_dataset.md](02_dataset.md). Keluaran: `data/processed/<ARCH>/clean.parquet` dan laporan `output/reports/01_prepare_<ARCH>.json` (jumlah baris, hash, grup per kelas, baris konflik yang dibuang). Fungsi `self_check()` menguji logika pembentukan grup dengan contoh kecil setiap kali script dijalankan.

## Script 02: `02_split.py`

1. Grup dominan (> 1% baris kelasnya) dipisahkan dan selalu masuk data latih.
2. Sisa grup dibagi dengan `StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42)`. Satu fold (sekitar 20%) menjadi **test terkunci**. StratifiedGroupKFold menjaga proporsi kelas tetap mirip sambil memastikan satu grup hanya ada di satu sisi.
3. Grup non-dominan di data latih dibagi lagi menjadi 3 fold dengan cara yang sama. Kolom `fold` disimpan di `train.parquet` (nilai -1 untuk grup dominan, artinya selalu ikut latih).
4. Fitur konstan dicari di data latih saja.
5. `splits/<ARCH>/split.json` menyimpan daftar fitur, daftar hash latih dan test, grup validasi tiap fold, serta jumlah baris dan hash per kelas. File ini masuk git sebagai bukti split.

## Script 03: `03_cv.py`

Untuk setiap fold k (0, 1, 2) dan setiap model (RF, XGB), empat konfigurasi dijalankan berurutan:

1. **full_none**: imputer median di-fit pada bagian latih, lalu model dilatih dengan semua fitur.
2. **Seleksi SHAP** dihitung dari model full_none tadi: 500 baris asli per kelas diambil acak dari bagian latih, nilai SHAP dihitung dengan `TreeExplainer`, fitur diurutkan berdasarkan rata-rata |SHAP|, lalu diambil fitur teratas sampai jumlah kumulatifnya mencapai 95% dari total.
3. **full_smoteenn**: imputer di-fit, bagian latih di-resample dengan SMOTE-ENN, lalu model dilatih.
4. **shap_none** dan **shap_smoteenn**: sama seperti di atas, tetapi hanya memakai fitur terpilih SHAP. Imputer di-fit ulang pada kolom terpilih.

Setiap konfigurasi memprediksi fold validasi (yang tidak di-resample). Hasil per fold langsung disimpan di `output/<ARCH>/cv/parts/`, jadi script bisa dihentikan lalu dilanjutkan. Setelah 3 fold selesai, hasilnya digabung menjadi `metrics_folds.csv`, `oof_predictions.parquet`, dan `summary.csv` (rata-rata dan simpangan baku).

## Script 04: `04_final_test.py`

Langkahnya sama dengan satu fold di 03, tetapi data latihnya adalah **seluruh** `train.parquet`. Seleksi SHAP final juga dihitung dari seluruh data latih. Delapan model disimpan ke `output/<ARCH>/test/models/`. Setelah semuanya selesai, barulah `test.parquet` dibaca, diprediksi, dan dievaluasi. Selain metrik per baris, dihitung juga **metrik per hash**: satu hash diprediksi Mirai jika rata-rata probabilitas semua flow-nya >= 0,5. Ini mengikuti rekomendasi Zhang dkk. (2026) agar sampel malware dengan sedikit flow tidak tertutup oleh sampel dengan banyak flow.

## Script 05: `05_report.py`

Hanya membaca file hasil. Keluaran:

| File | Isi | Menjawab |
|---|---|---|
| `tab1_data.csv` | Jumlah baris, hash, grup per kelas di latih dan test | Deskripsi data |
| `tab2_cv.csv` | Rata-rata dan std metrik CV per konfigurasi | RQ1 sampai RQ3 |
| `tab3_test.csv` | Metrik test per konfigurasi | Konfirmasi RQ1 sampai RQ4 |
| `tab4_efek_per_arsitektur.csv` | Selisih berpasangan per fold dan status "jelas" | RQ1 sampai RQ3 |
| `tab4b_ringkasan_efek.csv` | Berapa arsitektur (dari 4) yang efeknya jelas | Kalimat kesimpulan |
| `tab5_test_per_hash.csv` | Metrik test per hash | Analisis tambahan |
| `tab6_fitur_shap.csv` | Fitur terpilih SHAP final per arsitektur dan model | RQ3, RQ4 |
| `tab7_jaccard_fitur.csv` | Kemiripan fitur antar arsitektur, antar fold, dan fitur yang sama di keempat arsitektur | RQ4 |
| `fig1_test_f1_fn_fp.png` | F1 Macro, FN, FP test per arsitektur | RQ1, RQ2 |
| `fig2_confusion_test.png` | Confusion matrix RF dan XGB (semua fitur) | RQ1 |
| `fig3_roc_test.png` | Kurva ROC RF dan XGB | RQ1 |
| `fig4_shap_top10.png` | 10 fitur dengan rata-rata \|SHAP\| tertinggi | RQ3, RQ4, mekanisme deteksi |

## Model dan hyperparameter

| Model | Pengaturan |
|---|---|
| Random Forest (`sklearn.ensemble.RandomForestClassifier`) | n_estimators=100, max_features="sqrt", kedalaman tidak dibatasi, kriteria gini, random_state=42 |
| XGBoost (`xgboost.XGBClassifier`) | n_estimators=100, max_depth=6, learning_rate=0.3, tree_method="hist", random_state=42 |

Nilai di atas sama dengan default library dan ditulis eksplisit agar mudah dilaporkan. Tidak ada tuning. Ambang keputusan 0,5 pada P(Mirai).

## SMOTE-ENN

- **SMOTE** (Chawla dkk., 2002) membuat sampel sintetis kelas minoritas dengan interpolasi antara satu sampel dan salah satu dari 5 tetangga terdekatnya. Di dataset ini kelas minoritasnya **Benign**, jadi yang ditambah adalah sampel Benign sintetis sampai jumlahnya sama dengan Mirai.
- **ENN** (Wilson, 1972) lalu membuang sampel (dari kedua kelas) yang mayoritas 3 tetangga terdekatnya berbeda kelas. Efeknya membersihkan daerah perbatasan antar kelas.
- Kombinasi keduanya diusulkan Batista dkk. (2004). Implementasi: `imblearn.combine.SMOTEENN`.
- Diterapkan hanya pada bagian latih. Validasi dan test tetap pada distribusi asli (Mirai mayoritas).

## SHAP

SHAP (Lundberg & Lee, 2017) memberi setiap fitur nilai kontribusi terhadap satu prediksi, berdasarkan nilai Shapley dari teori permainan. Untuk model pohon, `TreeExplainer` (Lundberg dkk., 2020) menghitungnya secara eksak dan cepat. Rata-rata nilai mutlak SHAP pada banyak baris menjadi ukuran pentingnya fitur secara global. Untuk RF dipakai nilai SHAP kelas Mirai.

Kenapa 500 baris per kelas? TreeSHAP pada Random Forest dengan pohon tanpa batas kedalaman mahal, kira-kira setengah detik per baris pada perangkat penelitian. Dengan 500 per kelas (1.000 baris), satu seleksi butuh sekitar 7 sampai 8 menit, dan ada 16 seleksi RF (4 arsitektur x (3 fold + 1 final)). Stabilitas pilihan fitur dari sampel ini diperiksa lewat Jaccard antar fold (`tab7`).

## Metrik

TP = Mirai terdeteksi, TN = Benign benar, FP = Benign dianggap Mirai (alarm palsu), FN = Mirai lolos (paling berbahaya).

| Metrik | Rumus / arti | Catatan |
|---|---|---|
| Accuracy | (TP + TN) / total | Menyesatkan karena Mirai mayoritas |
| Precision, Recall, F1 (kelas Mirai) | TP/(TP+FP), TP/(TP+FN), rata-rata harmonik keduanya | Diminta proposal; tinggi walau Benign banyak salah |
| F1 Macro | rata-rata F1 Benign dan F1 Mirai | Metrik utama; adil untuk kedua kelas |
| Balanced Accuracy | rata-rata recall Benign dan recall Mirai | Tidak terpengaruh proporsi kelas |
| MCC | (TP·TN − FP·FN) / √((TP+FP)(TP+FN)(TN+FP)(TN+FN)) | Memakai keempat sel confusion matrix (Chicco & Jurman, 2020) |
| ROC-AUC | Luas di bawah kurva TPR vs FPR | Kemampuan memisahkan kelas di semua ambang |
| PR-AUC | Luas di bawah kurva precision vs recall | Average precision |
| FN, FP, Total Error | Jumlah absolut | FN paling penting untuk keamanan |
| Waktu latih | Detik, termasuk SMOTE-ENN | Hanya deskriptif |
| Waktu inferensi | Milidetik per 1.000 baris test (RF dengan 1 thread) | Hanya deskriptif; tidak dipakai untuk klaim percepatan |
| Ukuran model | MB file joblib (imputer + model, terkompresi) | Hanya deskriptif |

Saat prediksi, Random Forest dijalankan dengan satu thread (`n_jobs=1`). Dengan banyak thread, urutan penjumlahan probabilitas antar pohon tidak tetap, sehingga probabilitas bisa berbeda sangat sedikit antar run (pada orde 1e-16). Dengan satu thread, prediksi tersimpan bisa direproduksi persis.
