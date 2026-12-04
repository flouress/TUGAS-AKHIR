# Random Forest vs XGBoost untuk Deteksi Trafik Mirai pada Empat Arsitektur CPU (CIC-YNU-IoTMal 2026)

Kode, hasil tersimpan, dan dokumentasi eksperimen skripsi David Fachrezi (Informatika, Universitas Pembangunan Jaya). Repositori ini cukup untuk menelusuri setiap angka hasil penelitian ke script dan berkas yang menghasilkannya.

Pertanyaannya: pada data flow jaringan dari sandbox malware IoT, mana yang lebih baik membedakan trafik Benign dan Mirai, Random Forest atau XGBoost? Apa efek SMOTE-ENN dan seleksi fitur berbasis SHAP kalau masing-masing diuji terpisah? Evaluasi dilakukan **di dalam arsitektur** (ARM, MIPS, MIPSEL, x86). Model dilatih dan diuji pada arsitektur yang sama, jadi penelitian ini tidak mengklaim generalisasi lintas arsitektur.

Data dibagi per **grup hash**: hash yang sama dan hash yang berbagi vektor fitur identik selalu berada di satu sisi pembagian. Klaim pencegahan kebocoran hanya mencakup hal itu; kemiripan perilaku, varian dengan hash berbeda, dan kebocoran temporal tidak tercakup.

## Pertanyaan penelitian

| RQ | Pertanyaan | Jawaban diambil dari |
|---|---|---|
| RQ1 | Bagaimana performa RF dibanding XGBoost (pengaturan bawaan) per arsitektur? | `tab2_cv`, `tab3_test`, `tab4b`, `tab12`, `tab18` |
| RQ2 | Apa efek SMOTE-ENN (terutama pada FN dan FP)? | `tab4b`, `tab5`, `fig1` |
| RQ3 | Apa efek seleksi fitur SHAP (jumlah fitur dan perubahan metrik)? | `tab4b`, `tab6` |
| RQ4 | (a) Seberapa berbeda hasil antar arsitektur, dan (b) seberapa stabil fitur terpilih? | `tab3_test`, `tab5`, `tab7_jaccard`, `tab9`, `fig4` |

## Data

Dataset **tidak disertakan** di repositori ini (folder `data/` tidak masuk git). Unduh CIC-YNU-IoTMal 2026 dari halaman resminya, <https://www.unb.ca/cic/datasets/ynu-iot-2026.html>, dan ikuti ketentuan lisensinya. Pustaka dataset: Dadkhah dkk., *CIC-YNU-IoTMal: A comprehensive multilayer dataset for static and dynamic analysis of IoT malware behavior*, Information Systems, vol. 140, 2026, doi:10.1016/j.is.2026.102722.

Hanya modalitas PCAP yang dipakai. Letakkan berkas PCAP tiap arsitektur sebagai `data/raw/<ARCH>/pcap.parquet` (ARM, MIPS, MIPSEL, x86). Tanpa data mentah, tahap 01 sampai 04 dan 09 tidak bisa dijalankan.

## Menjalankan

Semua perintah dijalankan dari folder `V3` dengan interpreter `.venv` di folder ini (Python 3.13.7, versi library sama dengan `requirements.txt`). Script berhenti sendiri bila versi library tidak cocok.

```powershell
$PY = ".\.venv\Scripts\python.exe"
& $PY audit/check_leakage.py                 # jalankan sebelum setiap tahap
& $PY script/01_prepare.py --arch all
& $PY script/02_split.py   --arch all
& $PY script/03_cv.py      --arch ARM        # ulangi untuk MIPS, MIPSEL, x86 (bisa dicicil)
& $PY script/04_final_test.py --arch ARM     # SEKALI per arsitektur
& $PY script/05_report.py
# analisis tambahan (post hoc, deskriptif, tanpa melatih ulang model)
& $PY script/06_posthoc_hash.py
& $PY script/07_sensitivitas_ketidakpastian.py
& $PY script/08_seed_fold_tambahan.py
& $PY script/09_analisis_revisi.py
```

Panduan lengkap, perkiraan waktu, dan cara melanjutkan proses yang terhenti ada di [docs/04_cara_menjalankan.md](docs/04_cara_menjalankan.md). Aturan keras: hanya `04_final_test.py` yang membaca `test.parquet`, test dievaluasi sekali per arsitektur, dan `config.py` tidak diubah setelah tag `design-locked`.

## Hasil dan berkas sumbernya

| Hasil | Berkas di `output/tables` (dan `output/figures`) |
|---|---|
| Jumlah baris dan hash per kelas (latih dan uji) | `tab1_data.csv` |
| Ukuran grup, grup dominan | `tab14_ukuran_grup.csv`, `tab15_grup_dominan.csv` |
| Flow per hash menurut kelas | `tab16_flow_per_hash.csv` |
| F1 Macro, FN, FP per baris di test, dan gambar terkait | `tab3_test.csv`, `fig1_test_f1_fn_fp.png` |
| Interval bootstrap hash | `tab12_bootstrap_hash.csv` |
| Keputusan per hash RF vs XGB, bootstrap berpasangan | `tab18_transisi_rf_xgb.csv` |
| Selisih F1 Macro CV per efek, dan rentang antar fold | `tab4_efek_per_arsitektur.csv`, `tab4b_ringkasan_efek.csv`, `tab17_rentang_fold_selisih.csv` |
| Fitur terpilih SHAP dan Jaccard | `tab6_fitur_shap.csv`, `tab7_jaccard_fitur.csv` |
| Sensitivitas ambang | `tab10_threshold_cv.csv`, `tab11_threshold_test.csv` |
| Kestabilan pembagian fold | `tab13_seed_stabilitas.csv`, `tab13b_ringkasan_seed.csv` |
| Hash Mirai lolos menurut jumlah flow (ARM) | `tab8_hash_lolos_ringkasan.csv`, `tab9_hash_mirai_lolos_per_jumlah_flow.csv` |

## Struktur folder

```
V3/
├── README.md, CLAUDE.md, requirements.txt, .gitignore
├── .venv/                         Python 3.13.7 + library sesuai requirements.txt (tidak masuk git)
├── data/raw/<ARCH>/pcap.parquet   data mentah (tidak masuk git)
├── data/processed/<ARCH>/         clean, train, test (tidak masuk git)
├── splits/<ARCH>/split.json       daftar hash latih/test, grup validasi per fold, daftar fitur
├── script/
│   ├── config.py                  semua pengaturan (seed, fold, ambang SHAP)
│   ├── utils.py                   model, SMOTE-ENN, seleksi SHAP, metrik
│   ├── 01_prepare.py              filter Benign/Mirai, bersihkan, bentuk grup
│   ├── 02_split.py                test terkunci + 3 fold, per grup
│   ├── 03_cv.py                   validasi silang 8 konfigurasi
│   ├── 04_final_test.py           model final + evaluasi test (satu kali)
│   ├── 05_report.py               tabel dan gambar dari hasil tersimpan
│   ├── 06_posthoc_hash.py         hash Mirai lolos di ARM menurut jumlah flow (post hoc)
│   ├── 07_sensitivitas_ketidakpastian.py   ambang 0,1-0,9 dan bootstrap hash (post hoc)
│   ├── 08_seed_fold_tambahan.py   kestabilan pembagian fold dengan seed tambahan (post hoc)
│   └── 09_analisis_revisi.py      ukuran grup, grup dominan, flow per hash, rentang fold, RF vs XGB berpasangan
├── audit/check_leakage.py         cek akses test dan overlap hash
├── output/<ARCH>/cv/, output/<ARCH>/test/, output/tables/, output/figures/, output/reports/, output/robustness/
└── docs/                          penjelasan untuk skripsi, artikel, dan sidang
```

## Dokumentasi

| File | Isi |
|---|---|
| [docs/01_desain_penelitian.md](docs/01_desain_penelitian.md) | RQ, variabel, desain 2 x 2 x 2, perubahan dari proposal awal beserta alasannya |
| [docs/02_dataset.md](docs/02_dataset.md) | CIC-YNU-IoTMal 2026, kolom, pembersihan, definisi grup |
| [docs/03_metode_pipeline.md](docs/03_metode_pipeline.md) | Penjelasan tiap script, pencegahan kebocoran, rumus metrik |
| [docs/04_cara_menjalankan.md](docs/04_cara_menjalankan.md) | Langkah menjalankan, perkiraan waktu, catatan deviasi |
| [docs/05_research_gap_dan_novelty.md](docs/05_research_gap_dan_novelty.md) | Penelitian terkait, research gap, kalimat novelty yang aman, daftar pustaka |
| [docs/06_tanya_jawab_sidang.md](docs/06_tanya_jawab_sidang.md) | Pertanyaan penguji yang mungkin muncul dan jawabannya |
| [docs/07_kerangka_artikel_sinta3.md](docs/07_kerangka_artikel_sinta3.md) | Kerangka artikel IMRaD, tabel/gambar yang dipakai, aturan klaim |

Laporan eksekusi tiap script beserta hasilnya: [script/LAPORAN_SCRIPT.md](script/LAPORAN_SCRIPT.md).

## Status

| Tahap | Status |
|---|---|
| 01 sampai 05 pada data asli | selesai, keempat arsitektur; test dibuka satu kali per arsitektur |
| 06 sampai 09 (analisis tambahan, post hoc) | selesai; hanya dari data bersih dan prediksi tersimpan |

Lingkungan: Python 3.13.7, scikit-learn 1.9.1, imbalanced-learn 0.14.2, xgboost 3.4.1, shap 0.52.0, pandas 3.0.6 (lengkap di `requirements.txt`). Seed tunggal `SEED = 42`.

## Lisensi dan cara mengutip

Lisensi kode belum dipilih; tambahkan berkas `LICENSE` sebelum repositori dibuka untuk umum. Lisensi dataset mengikuti penyedia dataset.
