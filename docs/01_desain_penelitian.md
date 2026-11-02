# 01. Desain Penelitian

## Judul kerja

Perbandingan Random Forest dan XGBoost dalam Klasifikasi Trafik Benign dan Mirai pada Empat Arsitektur Perangkat IoT: Efek SMOTE-ENN dan Seleksi Fitur Berbasis SHAP (Dataset CIC-YNU-IoTMal 2026)

## Rumusan masalah dan tujuan

| No | Rumusan masalah | Tujuan |
|---|---|---|
| RQ1 | Bagaimana performa Random Forest dibandingkan XGBoost dalam mengklasifikasikan flow Benign dan Mirai pada masing-masing arsitektur ARM, MIPS, MIPSEL, dan x86? | Mengukur dan membandingkan performa kedua model per arsitektur dengan protokol bebas kebocoran. |
| RQ2 | Bagaimana pengaruh SMOTE-ENN terhadap performa, khususnya jumlah Mirai yang lolos (FN) dan alarm palsu (FP)? | Mengisolasi efek SMOTE-ENN dengan membandingkan konfigurasi yang hanya berbeda pada resampling. |
| RQ3 | Bagaimana pengaruh seleksi fitur berbasis SHAP terhadap jumlah fitur dan performa model? | Mengisolasi efek seleksi SHAP dengan membandingkan konfigurasi yang hanya berbeda pada himpunan fitur. |
| RQ4 | Seberapa berbeda performa dan fitur terpenting antar arsitektur? | Membandingkan hasil antar arsitektur dan mengukur kemiripan fitur terpilih (indeks Jaccard). |

RQ3 pada proposal awal ("mekanisme deteksi kedua algoritma") dijawab lewat SHAP. SHAP menunjukkan fitur mana yang paling menentukan prediksi Mirai pada tiap model, jadi analisis mekanisme tetap ada, hanya alatnya lebih terukur dibanding feature importance biasa.

## Variabel

| Jenis | Variabel |
|---|---|
| Independen (faktor yang diubah) | Model (RF, XGB); himpunan fitur (semua, terpilih SHAP); resampling (tanpa, SMOTE-ENN) |
| Blok | Arsitektur (ARM, MIPS, MIPSEL, x86); tiap arsitektur dianalisis terpisah |
| Dependen | F1 Macro, Balanced Accuracy, MCC, ROC-AUC, PR-AUC, FN, FP, Total Error; juga accuracy, precision, recall, F1 kelas Mirai |
| Dikontrol | Seed 42, hyperparameter default yang ditulis eksplisit, ambang 0,5, split identik untuk semua konfigurasi |

## Desain faktorial 2 x 2 x 2

Ada delapan konfigurasi per arsitektur:

| Kode | Model | Fitur | Resampling |
|---|---|---|---|
| full_none_RF | RF | semua | tanpa |
| full_smoteenn_RF | RF | semua | SMOTE-ENN |
| shap_none_RF | RF | SHAP | tanpa |
| shap_smoteenn_RF | RF | SHAP | SMOTE-ENN |
| (empat yang sama untuk XGB) | XGB | | |

Efek satu faktor diukur dengan membandingkan dua konfigurasi yang **hanya berbeda pada faktor itu**. Contohnya, efek SMOTE-ENN pada RF dengan semua fitur adalah `full_smoteenn_RF` dikurangi `full_none_RF`, dihitung per fold. Cara ini disebut efek terisolasi. Kalau dua faktor diubah bersamaan, kita tidak tahu faktor mana yang membuat hasil berubah.

## Alur evaluasi

1. Data per arsitektur dibagi per grup menjadi data latih (sekitar 80%) dan test terkunci (sekitar 20%).
2. Di data latih dibuat 3 fold validasi silang per grup. Semua perbandingan RQ1 sampai RQ3 memakai hasil fold ini (rata-rata dan simpangan baku dari 3 fold).
3. Model final dilatih pada seluruh data latih, lalu dievaluasi **satu kali** pada test terkunci. Angka test adalah konfirmasi pada data yang belum pernah disentuh.

## Aturan keputusan (ditetapkan sebelum hasil ada)

Sebuah efek disebut **jelas** pada satu arsitektur jika nilai mutlak rata-rata selisih per fold lebih besar dari simpangan baku selisih per fold. Kesimpulan ditulis per metrik dan per model, dengan menyebut berapa arsitektur dari empat yang memenuhi aturan. Contoh kalimat yang benar: "FN RF dengan SMOTE-ENN lebih tinggi daripada tanpa resampling secara jelas di 3 dari 4 arsitektur."

Aturan ini sengaja sederhana dan bukan uji signifikansi statistik. Dengan hanya 3 fold, uji seperti Wilcoxon tidak punya daya. Keterbatasan ini ditulis terbuka di bagian keterbatasan.

## Perubahan dari proposal awal (Sempro) dan alasannya

Tabel ini penting untuk sidang karena penguji akan membandingkan skripsi dengan proposal.

| Aspek | Proposal awal | V3 (sekarang) | Alasan |
|---|---|---|---|
| Dataset | CIC IoT-DIAD 2024 | CIC-YNU-IoTMal 2026 (Dadkhah dkk., 2026) | Dataset baru ini menyediakan `Hash` per sampel malware, sehingga split bebas kebocoran per sampel bisa dilakukan. Datanya juga terbagi per arsitektur CPU (empat arsitektur), yang tidak ada di IoT-DIAD 2024. |
| Distribusi kelas | Diasumsikan Benign mayoritas | Mirai mayoritas (ARM: 507.772 baris Mirai vs 51.791 Benign) | Fakta dari data. Akibatnya random undersampling akan membuang sebagian besar baris Mirai. |
| Penyeimbangan | Random undersampling 50:50 sebelum split | SMOTE-ENN hanya pada bagian latih; test tetap pada distribusi asli | Menyeimbangkan sebelum split atau menyeimbangkan test membuat metrik tidak mencerminkan kondisi nyata. SMOTE-ENN menjadi faktor yang diuji (RQ2), bukan langkah wajib. |
| Pembagian data | Stratified random split 80:20 per baris | Split per grup hash 80:20, ditambah 3 fold CV per grup di data latih | Split acak per baris membuat flow dari sampel malware yang sama muncul di latih dan uji. Zhang dkk. (2026) menunjukkan 100% window test berbagi hash dengan data latih pada split per baris. |
| Seleksi fitur | Tidak ada (feature importance untuk interpretasi) | Seleksi SHAP (kumulatif 95%) di dalam tiap fold | Menjawab RQ3 dan memberi analisis mekanisme yang terukur. |
| Metrik | Accuracy, precision, recall, F1, AUC-ROC, confusion matrix | Semua metrik proposal tetap ada, ditambah F1 Macro, Balanced Accuracy, MCC, PR-AUC, FN, FP | Karena Mirai mayoritas, accuracy dan precision kelas Mirai bisa tinggi walaupun banyak Benign salah. Metrik tambahan ini tidak bias terhadap kelas mayoritas. |
| Hyperparameter | Default, disesuaikan bila perlu | Default, ditulis eksplisit, tanpa tuning | Penguji II meminta konfigurasi dijelaskan. Tanpa tuning, perbandingan RF vs XGB setara dan tidak ada risiko tuning memakai data test. |
| Analisis per arsitektur | Tidak ada | Empat arsitektur dianalisis terpisah (RQ4) | Mengikuti struktur dataset baru dan menambah sudut pandang novelty. |

## Ruang lingkup dan batasan

- Klasifikasi biner Benign vs Mirai. Famili lain (Gafgyt, DarkNexus, Tsunami, Generic, Agent) dan label "Unknown" dibuang.
- Hanya fitur jaringan (PCAP, 39 kolom fitur). Modalitas SAR dan STRACE tidak dipakai.
- Evaluasi di dalam arsitektur. Model ARM hanya diuji pada data ARM.
- Offline, memakai data historis. Tidak ada deployment real-time.
- Tidak ada tuning hyperparameter dan tidak ada pembanding metode seleksi fitur lain (MDI, permutation). Pembanding itu ada di V2, tetapi sengaja dikeluarkan dari V3 agar skripsi tetap fokus.

## Hubungan V3 dengan V2

V2 (`../V2`, tag `v1`) adalah versi sebelumnya yang jauh lebih lengkap. V3 dibuat ulang dengan pipeline yang lebih ringkas agar setiap langkah bisa dijelaskan di sidang. V3 adalah hasil utama skripsi. Desainnya dikunci (tag `design-locked`) sebelum dijalankan, dan hasilnya dilaporkan apa adanya, termasuk jika berbeda dari V2. Penulis sudah melihat hasil V2, dan hal itu ditulis jujur sebagai ancaman validitas. Mitigasinya adalah desain V3 ditetapkan sebelum V3 dijalankan dan tidak diubah berdasarkan hasil.
