# 05. Penelitian Terkait, Research Gap, dan Novelty

Tanggal penelusuran: **2 November 2026**. Penelusuran dilakukan lewat mesin pencari web (halaman dataset resmi, ScienceDirect, Research Square, GitHub, dan beberapa jurnal) dengan kata kunci seperti "CIC-YNU-IoTMal 2026", "Random Forest XGBoost Mirai IoT", "SMOTE-ENN intrusion detection", dan "SHAP IoT malware architecture". Ini **bukan** tinjauan literatur sistematis. Sebelum artikel dikirim, ulangi pencarian di Google Scholar, Scopus, Garuda, dan SINTA, lalu perbarui tanggal di atas.

## 1. Penelitian yang paling dekat

### Dadkhah dkk. (2026): makalah dataset
Memperkenalkan CIC-YNU-IoTMal sebagai dataset multilapis (PCAP, SAR, STRACE) untuk empat arsitektur CPU. Ini sumber dataset, bukan studi perbandingan model.

### Zhang dkk. (2026): audit protokol evaluasi (preprint, belum peer-review)
"Evaluation Pitfalls and Multimodal Baselines for the CIC-YNU-IoTMal2026 IoT Malware Dataset", Research Square, diunggah 26 Agustus 2026, DOI 10.21203/rs.3.rs-10427932/v1. Temuan yang relevan untuk V3:

- Split acak per baris bocor: **100%** window test berbagi hash dengan data latih, dan 3,04% punya vektor fitur kembar persis di data latih.
- Konflik label persis sangat jarang (112 dari 3,17 juta baris). Ini sejalan dengan langkah V3 membuang baris konflik.
- Metrik per window menyembunyikan sampel Mirai yang "tidur" di sandbox. Dengan protokol per binary, 15,8% binary serangan tidak terdeteksi. Rekomendasi mereka: laporkan juga metrik per binary/hash.
- ARM paling sulit dalam skenario lintas arsitektur (leave-one-architecture-out).
- Dalam distribusi yang sama, regresi logistik, RF, gradient boosting, dan MLP berbeda kurang dari 0,0004 macro-F1 pada fitur gabungan. Kesimpulan mereka: pilihan protokol lebih menentukan hasil daripada pilihan model.
- Tugas mereka adalah Benign vs Attack (Mirai dan famili lain, dengan "Unknown" diperlakukan khusus), dengan fokus pada audit protokol, multimodal, dan lintas arsitektur.

**Perbedaan dengan V3:** Zhang dkk. tidak membandingkan RF dan XGBoost per arsitektur dengan efek terisolasi dari resampling dan seleksi fitur. Mereka juga tidak menguji SMOTE-ENN atau seleksi fitur SHAP pada fitur PCAP. V3 mengikuti rekomendasi mereka (split per hash, metrik per hash, "Unknown" dikeluarkan).

### Repositori publik
Beberapa repositori GitHub sudah memakai dataset ini, misalnya untuk jaringan saraf ringan lintas arsitektur dengan split per hash (aragakerubo/iotmal-2026-research) dan transfer antar famili (wisam-makki-salim/cic-ynu-family-transfer). Repositori bukan publikasi ilmiah, tetapi menunjukkan bahwa dataset ini mulai dipakai dan bahwa split per hash sudah menjadi praktik.

### Studi RF vs XGBoost di dataset IoT lain
Dari proposal awal dan penelusuran ini: Onyebueke dkk. (2023) membandingkan RF dan XGBoost pada UNSW-NB15 dan KDD; Churcher dkk. (2021) memakai Bot-IoT; Khanday dkk. (2023) memakai XGBoost pada Bot-IoT; beberapa studi N-BaIoT dan CICIoT2023 melaporkan akurasi sekitar 99% untuk keduanya dengan selisih sangat kecil. Studi-studi yang ditemukan umumnya tidak menjelaskan split per sampel atau per perangkat, sehingga risiko kebocoran seperti yang ditunjukkan Zhang dkk. tidak bisa disingkirkan.

### Studi SMOTE / SMOTE-ENN dan SHAP pada IDS
Penelusuran menemukan studi yang memakai SMOTE atau SMOTE-ENN bersama RF/XGBoost atau model deep learning, dan studi yang memakai SHAP untuk seleksi fitur atau interpretasi (contoh dari hasil pencarian: studi CNN-LSTM dengan seleksi SHAP dan SMOTE-ENN, studi XGBoost dengan Optuna di CICIoT2023 yang melaporkan ablasi SMOTE). Hampir semuanya memperlakukan **serangan sebagai kelas minoritas** dan melaporkan akurasi atau F1 secara umum. Tidak ditemukan studi yang melaporkan efek SMOTE-ENN secara terpisah pada FN dan FP dengan test pada distribusi asli. Catatan: detail studi-studi ini belum diverifikasi dari teks lengkapnya. Baca teks lengkap sebelum mengutip angka apa pun.

## 2. Research gap

| No | Gap | Bukti dari penelusuran | Cara V3 mengisinya |
|---|---|---|---|
| G1 | **Dataset sangat baru.** CIC-YNU-IoTMal 2026 baru terbit tahun 2026; publikasi yang memakainya baru makalah dataset dan satu preprint audit protokol. | Dadkhah dkk. (2026); Zhang dkk. (2026); hasil pencarian per 2 November 2026 | Perbandingan RF vs XGBoost pada subset Benign vs Mirai dari dataset ini. |
| G2 | **Evaluasi RF vs XGBoost di IoT rawan bocor.** Banyak perbandingan memakai split acak per baris dan test yang diseimbangkan, dengan akurasi mendekati sempurna. | Zhang dkk. (2026): split per baris membuat 100% test berbagi hash dengan data latih | Split per grup hash, 3 fold CV per grup, test terkunci pada distribusi asli, metrik per hash. |
| G3 | **Resampling saat serangan menjadi mayoritas.** Literatur IDS umumnya menganggap serangan minoritas. Di data ini Mirai mayoritas (sekitar 9 : 1 di ARM), jadi SMOTE menambah Benign sintetis. Efeknya pada FN (Mirai lolos) dan FP belum dilaporkan terpisah. | Tidak ditemukan studi yang melaporkan efek terisolasi SMOTE-ENN per metrik dengan test asli | Desain 2 x 2 x 2: efek SMOTE-ENN diukur sebagai selisih berpasangan per fold, per metrik (RQ2). |
| G4 | **SHAP umumnya dipakai untuk menjelaskan, bukan memilih fitur di dalam fold**, dan stabilitas fitur terpilih antar arsitektur CPU belum dilaporkan. | Tidak ditemukan studi tentang stabilitas fitur SHAP antar arsitektur pada data jaringan malware IoT | Seleksi SHAP di dalam tiap fold dari data latih; Jaccard antar fold dan antar arsitektur (RQ3, RQ4). |
| G5 | **Perbandingan per arsitektur dalam distribusi yang sama belum ada.** Zhang dkk. melaporkan hasil gabungan dan lintas arsitektur, bukan RF vs XGBoost di tiap arsitektur. | Zhang dkk. (2026), Tabel 12 (leave-one-architecture-out) | Delapan konfigurasi dievaluasi terpisah untuk ARM, MIPS, MIPSEL, x86 (RQ1, RQ4). |

## 3. Kalimat novelty yang aman

Gunakan kalimat berpagar dan sebutkan tanggal penelusuran. Jangan memakai "pertama di dunia" atau "belum pernah ada".

**Bahasa Indonesia (skripsi):**
> Berdasarkan penelusuran literatur hingga 2 November 2026, peneliti belum menemukan studi yang membandingkan Random Forest dan XGBoost pada klasifikasi trafik Benign dan Mirai dataset CIC-YNU-IoTMal 2026 secara terpisah untuk empat arsitektur CPU, dengan mengisolasi efek SMOTE-ENN dan seleksi fitur berbasis SHAP di bawah protokol split per sampel malware dan test pada distribusi kelas asli.

**Bahasa Inggris (abstrak artikel):**
> To the best of our knowledge, as of November 2026, no study has compared Random Forest and XGBoost on Benign versus Mirai traffic of CIC-YNU-IoTMal 2026 separately for each of four CPU architectures while isolating the effects of SMOTE-ENN and SHAP-based feature selection under a hash-grouped split and a test set kept at its natural class distribution.

**Kontribusi yang boleh ditulis** (setelah hasil ada, sesuaikan dengan angka sebenarnya):
1. Perbandingan RF vs XGBoost per arsitektur dengan protokol bebas kebocoran pada dataset 2026.
2. Bukti efek terisolasi SMOTE-ENN per metrik (FN, FP, F1 Macro) saat kelas serangan menjadi mayoritas.
3. Bukti efek seleksi SHAP terhadap jumlah fitur dan metrik, serta stabilitas fitur terpilih antar fold dan antar arsitektur.

**Yang harus diantisipasi:** Zhang dkk. menemukan pilihan model hampir tidak berpengaruh dalam distribusi yang sama. Kalau RQ1 V3 juga menunjukkan selisih kecil, itu **konsisten** dengan literatur dan tetap hasil yang sah. Kontribusi V3 terletak pada bukti per arsitektur dan efek terisolasi praproses, bukan pada "model mana yang menang".

## 4. Posisi hasil V3 terhadap literatur dan gap

Bagian ini ditulis setelah eksperimen selesai. Rujukan angka: `script/LAPORAN_SCRIPT.md`.

| Gap | Apa yang ditunjukkan hasil V3 | Catatan kehati-hatian |
|---|---|---|
| G1 (dataset baru) | Perbandingan RF dan XGBoost pada Benign vs Mirai dari fitur PCAP dataset ini sudah dilakukan untuk empat arsitektur. | Berlaku sebatas penelusuran web per 2 November 2026; ulangi di Google Scholar, Scopus, Garuda. |
| G2 (evaluasi bebas kebocoran) | Split per grup hash, test terkunci pada distribusi asli, metrik per hash. Hasil test searah dengan validasi silang (selisih F1 Macro XGB paling besar 0,005). | Tidak ada pembanding dengan split acak per baris, jadi besar inflasi akibat kebocoran tidak diukur di sini. Zhang dkk. (2026) menemukan kebocoran struktural tetapi dampak skor kecil pada dataset ini. |
| G3 (resampling saat serangan mayoritas) | SMOTE-ENN menurunkan FP dan menaikkan FN di 4 dari 4 arsitektur untuk RF dan XGB, total error naik, F1 Macro hanya naik di ARM. Pada tingkat hash di ARM, XGB melewatkan 272 dari 558 hash Mirai (tanpa resampling 134). | Ini temuan untuk dataset ini; belum dibandingkan dengan teknik resampling lain. |
| G4 (SHAP dan stabilitas fitur) | SHAP mengurangi sekitar separuh fitur dengan perubahan F1 Macro paling besar 0,0012. Fitur terpilih RF lebih stabil (Jaccard antar fold 0,886 sampai 1,000) daripada XGB (0,736 sampai 0,794). Fitur yang sama di keempat arsitektur: 16 (RF) dan 11 (XGB). | Tidak ada pembanding metode seleksi lain, jadi tidak ada klaim SHAP lebih baik. |
| G5 (per arsitektur) | ARM berbeda jauh dari tiga arsitektur lain (F1 Macro sekitar 0,82 sampai 0,84 lawan 0,97 sampai 0,98). | Evaluasi di dalam arsitektur saja; tidak ada klaim lintas arsitektur. |

**Yang sejalan dengan Zhang dkk. (2026):** pilihan model berpengaruh kecil di tiga arsitektur (selisih F1 Macro XGB dan RF sekitar 0,002; angka mereka 0,0004 pada fitur gabungan, jadi tidak bisa dibandingkan langsung). Hash dengan jejak jaringan sekecil trafik Benign sulit dideteksi, dan di ARM sebagian besar hash Mirai yang lolos adalah hash dengan 21 sampai 50 flow. Dugaan bahwa sampel itu tidak aktif penuh di sandbox belum diuji di V3.

**Klaim yang tidak didukung hasil, jangan ditulis:** "XGBoost adalah model terbaik" (selisih kecil di tiga arsitektur, FN lebih tinggi); "SMOTE-ENN meningkatkan performa" (F1 Macro hanya naik di ARM, dengan FN naik); "SHAP meningkatkan akurasi"; "model bekerja di semua arsitektur" (ARM jauh lebih lemah).

**Kalimat novelty di bagian 3 tetap bisa dipakai**, karena yang diklaim adalah perbandingan per arsitektur dengan efek terisolasi, bukan pemenang model. Tambahkan kalimat hasil yang jujur di abstrak: perbedaan RF dan XGBoost kecil, dan SMOTE-ENN menukar FP dengan FN.

## 5. Daftar pustaka inti

Sumber bertanda (✓) sudah diperiksa langsung pada sesi persiapan ini. Sumber lain adalah referensi baku yang dikenal luas atau berasal dari proposal awal; cocokkan DOI dan halamannya sebelum dipakai.

1. (✓) Dadkhah, S., Okey, O. D., Maret, S. A., Lo, Y.-W., Firouzi, A., Kuki, R., Sasaki, T., Yoshioka, K., Ban, T., Ozawa, S., & Ghorbani, A. A. (2026). CIC-YNU-IoTMal: A comprehensive multilayer dataset for static and dynamic analysis of IoT malware behavior. *Information Systems*, 102722. https://www.sciencedirect.com/science/article/pii/S0306437926000360
2. (✓) Zhang, X., Xing, Y., Guo, Z., & Li, J. (2026). Evaluation pitfalls and multimodal baselines for the CIC-YNU-IoTMal2026 IoT malware dataset [Preprint]. Research Square. https://doi.org/10.21203/rs.3.rs-10427932/v1
3. (✓) Canadian Institute for Cybersecurity. (2026). CIC-YNU-IoTMal Dataset 2026. https://www.unb.ca/cic/datasets/ynu-iot-2026.html
4. Breiman, L. (2001). Random forests. *Machine Learning*, 45(1), 5-32.
5. Chen, T., & Guestrin, C. (2016). XGBoost: A scalable tree boosting system. *Proceedings of the 22nd ACM SIGKDD*, 785-794.
6. Chawla, N. V., Bowyer, K. W., Hall, L. O., & Kegelmeyer, W. P. (2002). SMOTE: Synthetic minority over-sampling technique. *Journal of Artificial Intelligence Research*, 16, 321-357.
7. Wilson, D. L. (1972). Asymptotic properties of nearest neighbor rules using edited data. *IEEE Transactions on Systems, Man, and Cybernetics*, 2(3), 408-421.
8. Batista, G. E., Prati, R. C., & Monard, M. C. (2004). A study of the behavior of several methods for balancing machine learning training data. *ACM SIGKDD Explorations Newsletter*, 6(1), 20-29.
9. Lundberg, S. M., & Lee, S.-I. (2017). A unified approach to interpreting model predictions. *Advances in Neural Information Processing Systems 30*.
10. Lundberg, S. M., Erion, G., Chen, H., dkk. (2020). From local explanations to global understanding with explainable AI for trees. *Nature Machine Intelligence*, 2, 56-67.
11. Antonakakis, M., April, T., Bailey, M., dkk. (2017). Understanding the Mirai botnet. *26th USENIX Security Symposium*, 1093-1110.
12. Arp, D., Quiring, E., Pendlebury, F., dkk. (2022). Dos and don'ts of machine learning in computer security. *31st USENIX Security Symposium*.
13. Kapoor, S., & Narayanan, A. (2023). Leakage and the reproducibility crisis in machine-learning-based science. *Patterns*, 4(9), 100804.
14. Chicco, D., & Jurman, G. (2020). The advantages of the Matthews correlation coefficient (MCC) over F1 score and accuracy in binary classification evaluation. *BMC Genomics*, 21, 6.
15. Dari proposal awal (DOI tercantum di proposal): Churcher dkk. (2021), Hossain & Islam (2023), Khanday dkk. (2023), Onyebueke dkk. (2023), Altulaihan dkk. (2024), Gelgi dkk. (2024), Lu dkk. (2024).

Untuk SINTA 3, targetkan sekitar 20 sampai 30 referensi, mayoritas artikel jurnal atau prosiding 5 tahun terakhir. Cek aturan pasti di pedoman jurnal tujuan, karena tiap jurnal berbeda.
