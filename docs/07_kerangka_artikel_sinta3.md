# 07. Kerangka Artikel untuk Jurnal SINTA 3

## Aturan umum (cek ulang di pedoman jurnal tujuan)

Tidak ada aturan tunggal untuk semua jurnal SINTA 3. Dari pedoman beberapa jurnal informatika yang ditemukan saat persiapan:

- Struktur IMRaD (Pendahuluan, Metode, Hasil, Pembahasan, Kesimpulan) dipakai hampir semua jurnal.
- Panjang biasanya 8 sampai 15 halaman sesuai template jurnal.
- Referensi minimal 15 sampai 20, mayoritas artikel jurnal 5 sampai 10 tahun terakhir.
- Abstrak dalam bahasa Indonesia dan Inggris, 150 sampai 250 kata, dengan 3 sampai 5 kata kunci.

Pilih jurnal tujuan lewat portal SINTA (sinta.kemdiktisaintek.go.id) dengan filter bidang informatika atau ilmu komputer, peringkat S3. Unduh template-nya dan sesuaikan panjang naskah dengan template itu.

## Kerangka dan sumber angka

| Bagian | Isi | Panjang | Sumber di repositori |
|---|---|---|---|
| Judul | Maksimal sekitar 15 kata. Contoh: "Deteksi Trafik Mirai pada Empat Arsitektur IoT: Random Forest dan XGBoost dengan SMOTE-ENN dan SHAP" | | |
| Abstrak | Masalah (1 kalimat), metode (2 sampai 3 kalimat: dataset, split per hash, desain 2x2x2, metrik), hasil utama dengan angka (2 sampai 3 kalimat), kesimpulan (1 kalimat) | 200 kata | `tab3_test`, `tab4b` |
| 1. Pendahuluan | Ancaman Mirai pada IoT; RF vs XGBoost; masalah kebocoran evaluasi (Zhang dkk., 2026); research gap G1 sampai G5; kalimat novelty berpagar; RQ1 sampai RQ4; kontribusi | 1 sampai 1,5 halaman | `docs/05` |
| 2. Metode | 2.1 Dataset dan pembersihan; 2.2 Grup dan split (diagram alur); 2.3 Model dan hyperparameter; 2.4 SMOTE-ENN; 2.5 Seleksi SHAP; 2.6 Metrik dan aturan "efek jelas" | 2 sampai 3 halaman | `docs/02`, `docs/03`, `tab1_data` |
| 3. Hasil | 3.1 Deskripsi data (Tabel 1); 3.2 RQ1 (Tabel 2 test + Gambar 2); 3.3 RQ2 (Tabel 3 efek); 3.4 RQ3 (Tabel 4 fitur SHAP); 3.5 RQ4 (Gambar 3 SHAP top-10, Tabel 4 Jaccard) | 2,5 sampai 3 halaman | `tab2`, `tab3`, `tab4b`, `tab6`, `tab7`, `fig1`, `fig4` |
| 4. Pembahasan | Kenapa RF dan XGB mirip atau berbeda; trade-off FN vs FP dari SMOTE-ENN; makna fitur terpenting dikaitkan dengan perilaku Mirai (pemindaian Telnet, SYN); kenapa ARM berbeda; perbandingan dengan Zhang dkk. (2026); keterbatasan | 1,5 sampai 2 halaman | `tab5_test_per_hash`, `docs/06` |
| 5. Kesimpulan | Jawaban singkat RQ1 sampai RQ4 dengan angka; saran (lintas arsitektur, multimodal, famili lain) | 0,5 halaman | |
| Daftar pustaka | 20 sampai 30 referensi | | `docs/05` bagian 5 |

## Hasil utama untuk abstrak dan kesimpulan

Angka dari validasi silang (perbandingan konfigurasi) dan test terkunci (konfirmasi). Rincian dan sumbernya ada di `script/LAPORAN_SCRIPT.md`.

1. Random Forest dan XGBoost hampir setara. Tanpa resampling XGBoost unggul tipis di F1 Macro pada keempat arsitektur (sekitar +0,002 di MIPS, MIPSEL, x86; +0,024 di ARM), dengan FP lebih rendah tetapi FN lebih tinggi.
2. SMOTE-ENN menukar alarm palsu dengan serangan yang lolos: FP turun dan FN naik di keempat arsitektur untuk kedua model, total error naik (CV; di test MIPSEL RF turun tipis), dan F1 Macro CV hanya naik di ARM (di test juga naik tipis di MIPSEL RF).
3. Seleksi SHAP mengurangi sekitar separuh fitur (36 atau 37 menjadi 15 sampai 19) dengan perubahan F1 Macro CV paling besar 0,0012 tanpa resampling dan 0,0014 dengan SMOTE-ENN (ARM XGB).
4. ARM jauh lebih sulit (F1 Macro test 0,8151 sampai 0,8417 dibanding 0,97 sampai 0,98). Pada tingkat hash, 19,7% (RF) sampai 24,0% (XGB) hash Mirai ARM lolos, terutama hash dengan 21 sampai 50 flow (analisis tambahan, deskriptif).
5. TCP, Telnet, dan syn_flag_number konsisten menjadi fitur teratas. Fitur terpilih yang sama di keempat arsitektur: 16 fitur (RF) dan 11 fitur (XGB).

Untuk skripsi, hasil negatif dan netral (poin 1 dan 3) dilaporkan apa adanya.

## Tabel dan gambar yang direkomendasikan (maksimal 4 tabel + 3 gambar)

| No | Isi | File |
|---|---|---|
| Tabel 1 | Jumlah baris dan hash per kelas, latih dan test, per arsitektur | `tab1_data.csv` |
| Tabel 2 | F1 Macro, MCC, FN, FP test untuk 8 konfigurasi x 4 arsitektur (atau ringkas: hanya F1 Macro dan FN) | `tab3_test.csv` |
| Tabel 3 | Ringkasan efek RQ1 sampai RQ3: selisih rata-rata dan jumlah arsitektur dengan efek jelas | `tab4b_ringkasan_efek.csv` |
| Tabel 4 | Jumlah fitur SHAP dan fitur yang sama di 4 arsitektur, Jaccard antar arsitektur | `tab6`, `tab7` |
| Gambar 1 | Diagram alur penelitian (buat manual, berdasarkan `docs/03` bagian "Gambaran alur") | |
| Gambar 2 | F1 Macro, FN, FP test per arsitektur | `fig1_test_f1_fn_fp.png` |
| Gambar 3 | 10 fitur SHAP teratas per arsitektur | `fig4_shap_top10.png` |

Tabel CV lengkap (`tab2_cv.csv`), confusion matrix, ROC, dan metrik per hash cukup untuk skripsi atau lampiran.

## Aturan klaim saat menulis

| Jangan tulis | Tulis |
|---|---|
| "XGBoost lebih baik dari RF" | "F1 Macro XGBoost lebih tinggi daripada RF secara jelas di 4 dari 4 arsitektur tanpa resampling (selisih rata-rata +0,0077; terbesar di ARM, +0,0244; sekitar +0,002 di tiga lainnya)" |
| "SMOTE-ENN meningkatkan performa" | "SMOTE-ENN menurunkan FP dan menaikkan FN di 4 dari 4 arsitektur untuk RF dan XGB, dan total error naik" |
| "SHAP meningkatkan akurasi" | "Seleksi SHAP mengurangi fitur dari 36 (ARM, MIPS, MIPSEL) atau 37 (x86) menjadi 15 sampai 19, dengan perubahan F1 Macro antara -0,0014 dan +0,0003 (CV)" |
| "Model dapat mendeteksi Mirai di semua arsitektur" | "Dalam evaluasi di dalam arsitektur, ..." (tidak ada klaim lintas arsitektur) |
| "Penelitian pertama yang..." | Kalimat novelty berpagar tanpa tanggal penelusuran (`docs/05` bagian 3) |
| "Inferensi lebih cepat dengan SHAP" | Tidak diklaim. Waktu latih hanya dilaporkan deskriptif. |
| "Signifikan" | "Jelas menurut aturan yang ditetapkan sebelumnya" (tidak ada uji statistik) |

Hasil netral atau negatif tetap ditulis. Kalimat seperti "tidak ada perbedaan jelas antara RF dan XGBoost di 3 dari 4 arsitektur" adalah temuan yang sah dan sejalan dengan Zhang dkk. (2026).

## Hubungan artikel dengan skripsi

| Skripsi (6 bab) | Artikel |
|---|---|
| Bab I Pendahuluan | Bagian 1 (diringkas) |
| Bab II Tinjauan Pustaka | Sebagian masuk Bagian 1 (gap) dan 2 (teori singkat RF, XGB, SMOTE-ENN, SHAP) |
| Bab III Metode dan Bab IV Perancangan | Bagian 2 |
| Bab V Hasil dan Pembahasan | Bagian 3 dan 4 |
| Bab VI Penutup | Bagian 5 |
