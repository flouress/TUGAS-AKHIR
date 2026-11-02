# Random Forest vs XGBoost untuk Deteksi Trafik Mirai pada Empat Arsitektur IoT (CIC-YNU-IoTMal 2026)

Repositori ini berisi eksperimen skripsi David Fachrezi (Informatika, Universitas Pembangunan Jaya). Pertanyaannya sederhana: pada data flow jaringan dari sandbox malware IoT, mana yang lebih baik membedakan trafik Benign dan Mirai, Random Forest atau XGBoost? Lalu, apa efek SMOTE-ENN dan seleksi fitur berbasis SHAP kalau masing-masing diuji terpisah? Evaluasi dilakukan **di dalam arsitektur** (ARM, MIPS, MIPSEL, x86). Model dilatih dan diuji pada arsitektur yang sama, jadi penelitian ini tidak mengklaim generalisasi lintas arsitektur.

Pipeline sengaja dibuat ringkas: lima script pendek yang masing-masing bisa dijelaskan baris demi baris, dengan aturan anti kebocoran data yang diperiksa otomatis.

## Pertanyaan penelitian

| RQ | Pertanyaan | Jawaban diambil dari |
|---|---|---|
| RQ1 | Bagaimana performa RF dibanding XGBoost per arsitektur? | `tab2_cv`, `tab3_test`, `tab4b` (efek RQ1) |
| RQ2 | Apa efek SMOTE-ENN (terutama pada FN dan FP)? | `tab4b` (efek RQ2), `fig1` |
| RQ3 | Apa efek seleksi fitur SHAP (jumlah fitur dan perubahan metrik)? | `tab4b` (efek RQ3), `tab6` |
| RQ4 | Seberapa berbeda hasil dan fitur penting antar arsitektur? | `tab3_test`, `tab7_jaccard`, `fig4` |

## Mulai cepat

Semua perintah dijalankan dari folder `V3` dengan interpreter `.venv` di folder ini. Versinya sama persis dengan `requirements.txt`. Python global **tidak** bisa dipakai karena versinya berbeda, dan script akan berhenti sendiri kalau dijalankan dengan Python global.

```powershell
$PY = ".\.venv\Scripts\python.exe"
& $PY audit/check_leakage.py                 # jalankan sebelum setiap tahap
& $PY script/01_prepare.py --arch all
& $PY script/02_split.py   --arch all
& $PY script/03_cv.py      --arch ARM        # ulangi untuk MIPS, MIPSEL, x86 (bisa dicicil)
& $PY script/04_final_test.py --arch ARM     # SEKALI per arsitektur
& $PY script/05_report.py
```

Panduan lengkap, perkiraan waktu, dan cara melanjutkan proses yang terhenti ada di [docs/04_cara_menjalankan.md](docs/04_cara_menjalankan.md).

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
│   └── 05_report.py               tabel dan gambar dari hasil tersimpan
├── audit/check_leakage.py         cek akses test dan overlap hash
├── output/<ARCH>/cv/, output/<ARCH>/test/, output/tables/, output/figures/, output/reports/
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

## Status

| Tahap | Status |
|---|---|
| Persiapan (struktur, script, dokumentasi) | selesai; pipeline lolos uji asap pada data sintetis |
| 01 sampai 05 pada data asli | selesai, keempat arsitektur; test dibuka satu kali per arsitektur |
| 06 analisis tambahan (hash Mirai yang lolos di ARM) | selesai, hanya dari prediksi tersimpan |
| Dokumentasi (`docs/05`, `docs/06`, `docs/07`) | terisi dengan hasil sebenarnya |
| Penulisan Bab IV dan naskah artikel SINTA 3 | belum |

Laporan eksekusi tiap script beserta hasilnya: [script/LAPORAN_SCRIPT.md](script/LAPORAN_SCRIPT.md).

Lingkungan: Python 3.13.7, scikit-learn 1.9.1, imbalanced-learn 0.14.2, xgboost 3.4.1, shap 0.52.0, pandas 3.0.6 (lengkap di `requirements.txt`). Seed tunggal `SEED = 42`.
