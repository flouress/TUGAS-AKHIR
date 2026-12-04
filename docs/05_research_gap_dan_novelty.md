# 05. Penelitian Terkait, Research Gap, dan Novelty

Tanggal penelusuran: **2 November 2026**. Cakupan yang benar-benar dilakukan:

| Sumber | Status |
|---|---|
| Web search (halaman dataset, ScienceDirect, Research Square, GitHub, jurnal) | dilakukan |
| OpenAlex (indeks ilmiah terbuka via API; lima kueri, 8 hasil teratas per kueri) | dilakukan |
| Crossref (pencocokan DOI semua referensi) | dilakukan |
| Garuda | hanya sebagian: pencarian "CIC-YNU-IoTMal" menghasilkan dokumen tidak relevan, dua pencarian lain gagal karena koneksi terputus |
| Google Scholar dan Scopus | **belum**; keduanya butuh browser dengan captcha atau login, jadi harus dilakukan sendiri |

Ini bukan tinjauan literatur sistematis. Sebelum artikel dikirim, ulangi pencarian di Google Scholar, Scopus, dan Garuda dengan kata kunci: "CIC-YNU-IoTMal", "IoTMal 2026", "Mirai Random Forest XGBoost", "SMOTE-ENN IoT", "SHAP seleksi fitur malware IoT", lalu perbarui tanggal di atas.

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

### Penelitian lain pada dataset ini (ditemukan lewat OpenAlex, 2 November 2026)

Selain Dadkhah dkk. dan Zhang dkk., penelusuran menemukan tiga makalah 2026 yang memakai dataset ini. Abstrak ketiganya dibaca; teks lengkap belum.

| Makalah | Tugas dan metode | Beda dengan V3 |
|---|---|---|
| Aldabbagh (2026). An adaptive sample-weighting framework for imbalanced IoT malware family classification. *SISTEMASI*. doi:10.32520/stmsi.v15i9.6932 | Subset ARM (737.651 baris), klasifikasi **famili** delapan kelas, XGBoost dengan pembobotan sampel tanpa membuat atau membuang sampel; membandingkan 36 fitur dan 22 fitur. Balanced accuracy 23,37% menjadi 41,43%. | Tugasnya multikelas famili, bukan Benign vs Mirai; hanya XGBoost dan hanya ARM; tidak memakai SMOTE-ENN atau SHAP. Jumlah fitur penuhnya (36) sama dengan jumlah fitur ARM di V3 setelah fitur konstan dibuang. Protokol split tidak diperiksa dari abstrak. |
| Reddy & Kuda (2026). ST-HAE detects spatio-temporal anomalies in heterogeneous IoT networks under realistic class imbalance. *Discover Networks*. doi:10.1007/s44354-026-00046-x | Detektor anomali tanpa pengawasan (autoencoder CNN-BiLSTM) yang dilatih hanya pada trafik Benign; dataset CIC-IoT 2023 dan IoTMal-2026 (rasio serangan terhadap benign 9,6 kali); akurasi 95,85% pada IoTMal-2026; analisis fitur dengan SHAP dan LIME. | Pendekatan tanpa pengawasan, bukan RF dan XGBoost; tidak per arsitektur; tidak ada SMOTE-ENN. Menariknya, rasio 9,6 kali mendukung pengamatan bahwa serangan adalah kelas mayoritas di dataset ini. |
| Arcenas dkk. (2026). Comparative behavioral profiling of ARM based IoT malware families. *SAR Journal*. doi:10.18421/sar93-04 | Profil statistik deskriptif famili malware ARM dari data SAR (aktivitas sistem). | Memakai modalitas SAR, bukan PCAP; deskriptif, tanpa model klasifikasi. |

**Dampak ke kebaruan.** Kalimat novelty di bagian 3 tetap benar menurut penelusuran ini, karena tidak satu pun dari makalah di atas membandingkan RF dan XGBoost per arsitektur dengan efek terisolasi SMOTE-ENN dan SHAP pada fitur PCAP. Tetapi jumlah makalah pada dataset ini bertambah cepat, jadi penelusuran harus diulang tepat sebelum pengiriman, dan ketiga makalah itu perlu dikutip sebagai penelitian terkait.

### Repositori publik
Beberapa repositori GitHub sudah memakai dataset ini, misalnya untuk jaringan saraf ringan lintas arsitektur dengan split per hash (aragakerubo/iotmal-2026-research) dan transfer antar famili (wisam-makki-salim/cic-ynu-family-transfer). Repositori bukan publikasi ilmiah, tetapi menunjukkan bahwa dataset ini mulai dipakai dan bahwa split per hash sudah menjadi praktik.

### Studi RF vs XGBoost di dataset IoT lain
Dari proposal awal dan penelusuran ini: Onyebueke dkk. (2023) membandingkan RF dan XGBoost pada UNSW-NB15 dan KDD; Churcher dkk. (2021) memakai Bot-IoT; Khanday dkk. (2023) memakai XGBoost pada Bot-IoT; beberapa studi N-BaIoT dan CICIoT2023 melaporkan akurasi sekitar 99% untuk keduanya dengan selisih sangat kecil. Studi-studi yang ditemukan umumnya tidak menjelaskan split per sampel atau per perangkat, sehingga risiko kebocoran seperti yang ditunjukkan Zhang dkk. tidak bisa disingkirkan.

### Studi SMOTE / SMOTE-ENN dan SHAP pada IDS
Penelusuran menemukan studi yang memakai SMOTE atau SMOTE-ENN bersama RF/XGBoost atau model deep learning, dan studi yang memakai SHAP untuk seleksi fitur atau interpretasi (contoh dari hasil pencarian: studi CNN-LSTM dengan seleksi SHAP dan SMOTE-ENN, studi XGBoost dengan Optuna di CICIoT2023 yang melaporkan ablasi SMOTE). Hampir semuanya memperlakukan **serangan sebagai kelas minoritas** dan melaporkan akurasi atau F1 secara umum. Tidak ditemukan studi yang melaporkan efek SMOTE-ENN secara terpisah pada FN dan FP dengan test pada distribusi asli. Catatan: detail studi-studi ini belum diverifikasi dari teks lengkapnya. Baca teks lengkap sebelum mengutip angka apa pun.

## 2. Research gap

| No | Gap | Bukti dari penelusuran | Cara V3 mengisinya |
|---|---|---|---|
| G1 | **Dataset sangat baru.** CIC-YNU-IoTMal 2026 baru terbit tahun 2026; publikasi yang memakainya baru makalah dataset, satu preprint audit protokol, dan beberapa makalah dengan tugas atau metode berbeda (lihat bagian 1). | Dadkhah dkk. (2026); Zhang dkk. (2026); Aldabbagh (2026); Reddy & Kuda (2026); pencarian OpenAlex per 2 November 2026 | Perbandingan RF vs XGBoost pada subset Benign vs Mirai dari dataset ini. |
| G2 | **Evaluasi RF vs XGBoost di IoT rawan bocor.** Banyak perbandingan memakai split acak per baris dan test yang diseimbangkan, dengan akurasi mendekati sempurna. | Zhang dkk. (2026): split per baris membuat 100% test berbagi hash dengan data latih | Split per grup hash, 3 fold CV per grup, test terkunci pada distribusi asli, metrik per hash. |
| G3 | **Resampling saat serangan menjadi mayoritas.** Literatur IDS umumnya menganggap serangan minoritas. Di data ini Mirai mayoritas (sekitar 9 : 1 di ARM), jadi SMOTE menambah Benign sintetis. Efeknya pada FN (Mirai lolos) dan FP belum dilaporkan terpisah. | Tidak ditemukan studi yang melaporkan efek terisolasi SMOTE-ENN per metrik dengan test asli | Desain 2 x 2 x 2: efek SMOTE-ENN diukur sebagai selisih berpasangan per fold, per metrik (RQ2). |
| G4 | **SHAP umumnya dipakai untuk menjelaskan, bukan memilih fitur di dalam fold**, dan stabilitas fitur terpilih antar arsitektur CPU belum dilaporkan. | Tidak ditemukan studi tentang stabilitas fitur SHAP antar arsitektur pada data jaringan malware IoT | Seleksi SHAP di dalam tiap fold dari data latih; Jaccard antar fold dan antar arsitektur (RQ3, RQ4). |
| G5 | **Perbandingan per arsitektur dalam distribusi yang sama belum ada.** Zhang dkk. melaporkan hasil gabungan dan lintas arsitektur, bukan RF vs XGBoost di tiap arsitektur. | Zhang dkk. (2026), Tabel 12 (leave-one-architecture-out) | Delapan konfigurasi dievaluasi terpisah untuk ARM, MIPS, MIPSEL, x86 (RQ1, RQ4). |

## 3. Kalimat novelty yang aman

Gunakan kalimat berpagar tanpa tanggal penelusuran di naskah (tanggal cukup dicatat di dokumen ini). Jangan memakai "pertama di dunia" atau "belum pernah ada".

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
| G2 (evaluasi bebas kebocoran) | Split per grup hash, test terkunci pada distribusi asli, metrik per hash. Hasil test searah dengan validasi silang (selisih F1 Macro XGB paling besar 0,0047). | Tidak ada pembanding dengan split acak per baris, jadi besar inflasi akibat kebocoran tidak diukur di sini. Zhang dkk. (2026) menemukan kebocoran struktural tetapi dampak skor kecil pada dataset ini. |
| G3 (resampling saat serangan mayoritas) | SMOTE-ENN menurunkan FP dan menaikkan FN di 4 dari 4 arsitektur untuk RF dan XGB, total error naik di validasi silang (di test ada satu pengecualian tipis: MIPSEL RF), F1 Macro CV hanya naik di ARM (di test juga naik tipis di MIPSEL RF, 0,9787 menjadi 0,9791). Pada tingkat hash di ARM, XGB melewatkan 272 dari 558 hash Mirai (tanpa resampling 134). | Ini temuan untuk dataset ini; belum dibandingkan dengan teknik resampling lain. |
| G4 (SHAP dan stabilitas fitur) | SHAP mengurangi sekitar separuh fitur dengan perubahan F1 Macro CV paling besar 0,0012 tanpa resampling dan 0,0014 dengan SMOTE-ENN (ARM XGB). Fitur terpilih RF lebih stabil (Jaccard antar fold 0,886 sampai 1,000) daripada XGB (0,736 sampai 0,794). Fitur yang sama di keempat arsitektur: 16 (RF) dan 11 (XGB). | Tidak ada pembanding metode seleksi lain, jadi tidak ada klaim SHAP lebih baik. |
| G5 (per arsitektur) | ARM berbeda jauh dari tiga arsitektur lain (F1 Macro test 0,8151 sampai 0,8417 lawan 0,97 sampai 0,98). | Evaluasi di dalam arsitektur saja; tidak ada klaim lintas arsitektur. |

**Yang sejalan dengan Zhang dkk. (2026):** pilihan model berpengaruh kecil di tiga arsitektur (selisih F1 Macro XGB dan RF sekitar 0,002; angka mereka 0,0004 pada fitur gabungan, jadi tidak bisa dibandingkan langsung). Hash dengan jejak jaringan sekecil trafik Benign sulit dideteksi, dan di ARM sebagian besar hash Mirai yang lolos adalah hash dengan 21 sampai 50 flow. Dugaan bahwa sampel itu tidak aktif penuh di sandbox belum diuji di V3.

**Klaim yang tidak didukung hasil, jangan ditulis:** "XGBoost adalah model terbaik" (selisih kecil di tiga arsitektur, FN lebih tinggi); "SMOTE-ENN meningkatkan performa" (F1 Macro CV hanya naik di ARM, dengan FN naik); "SHAP meningkatkan akurasi"; "model bekerja di semua arsitektur" (ARM jauh lebih lemah).

**Kalimat novelty di bagian 3 tetap bisa dipakai**, karena yang diklaim adalah perbandingan per arsitektur dengan efek terisolasi, bukan pemenang model. Tambahkan kalimat hasil yang jujur di abstrak: perbedaan RF dan XGBoost kecil, dan SMOTE-ENN menukar FP dengan FN.

## 5. Daftar pustaka inti

Status verifikasi (2 November 2026): (✓) berarti judul, penulis, tahun, dan nama terbitan sudah dicocokkan dengan Crossref lewat DOI, atau dengan arXiv atau halaman penerbit untuk yang tanpa DOI. Yang belum terverifikasi ditandai di nomor 11 (nomor halaman) dan nomor 15.

1. (✓) Dadkhah, S., Okey, O. D., Maret, S. A., Lo, Y.-W., Firouzi, A., Kuki, R., Sasaki, T., Yoshioka, K., Ban, T., Ozawa, S., & Ghorbani, A. A. (2026). CIC-YNU-IoTMal: A comprehensive multilayer dataset for static and dynamic analysis of IoT malware behavior. *Information Systems*, 102722. https://doi.org/10.1016/j.is.2026.102722
2. (✓) Zhang, X., Xing, Y., Guo, Z., & Li, J. (2026). Evaluation pitfalls and multimodal baselines for the CIC-YNU-IoTMal2026 IoT malware dataset [Preprint]. Research Square. https://doi.org/10.21203/rs.3.rs-10427932/v1
3. (✓) Canadian Institute for Cybersecurity. (2026). CIC-YNU-IoTMal Dataset 2026. https://www.unb.ca/cic/datasets/ynu-iot-2026.html
4. (✓) Breiman, L. (2001). Random forests. *Machine Learning*, 45(1), 5-32. https://doi.org/10.1023/A:1010933404324
5. (✓) Chen, T., & Guestrin, C. (2016). XGBoost: A scalable tree boosting system. *Proceedings of the 22nd ACM SIGKDD*, 785-794. https://doi.org/10.1145/2939672.2939785
6. (✓) Chawla, N. V., Bowyer, K. W., Hall, L. O., & Kegelmeyer, W. P. (2002). SMOTE: Synthetic minority over-sampling technique. *Journal of Artificial Intelligence Research*, 16, 321-357. https://doi.org/10.1613/jair.953
7. (✓) Wilson, D. L. (1972). Asymptotic properties of nearest neighbor rules using edited data. *IEEE Transactions on Systems, Man, and Cybernetics*, 2(3), 408-421. https://doi.org/10.1109/TSMC.1972.4309137
8. (✓) Batista, G. E., Prati, R. C., & Monard, M. C. (2004). A study of the behavior of several methods for balancing machine learning training data. *ACM SIGKDD Explorations Newsletter*, 6(1), 20-29. https://doi.org/10.1145/1007730.1007735
9. (✓) Lundberg, S. M., & Lee, S.-I. (2017). A unified approach to interpreting model predictions. *Advances in Neural Information Processing Systems 30*. arXiv:1705.07874 (tanpa DOI)
10. (✓) Lundberg, S. M., Erion, G., Chen, H., dkk. (2020). From local explanations to global understanding with explainable AI for trees. *Nature Machine Intelligence*, 2, 56-67. https://doi.org/10.1038/s42256-019-0138-9
11. (✓ judul dan konferensi, halaman USENIX) Antonakakis, M., April, T., Bailey, M., dkk. (2017). Understanding the Mirai botnet. *26th USENIX Security Symposium*, 1093-1110. Tanpa DOI; nomor halaman belum dicocokkan.
12. (✓) Arp, D., Quiring, E., Pendlebury, F., dkk. (2022). Dos and don'ts of machine learning in computer security. *31st USENIX Security Symposium*. arXiv:2010.09470 (tanpa DOI)
13. (✓) Kapoor, S., & Narayanan, A. (2023). Leakage and the reproducibility crisis in machine-learning-based science. *Patterns*, 4(9), 100804. https://doi.org/10.1016/j.patter.2023.100804
14. (✓) Chicco, D., & Jurman, G. (2020). The advantages of the Matthews correlation coefficient (MCC) over F1 score and accuracy in binary classification evaluation. *BMC Genomics*, 21, 6. https://doi.org/10.1186/s12864-019-6413-7
15. Dari proposal awal:
    - (✓) Churcher, A., Ullah, R., Ahmad, J., dkk. (2021). An experimental analysis of attack classification using machine learning in IoT networks. *Sensors*. https://doi.org/10.3390/s21020446
    - (✓) Hossain, M. A., & Islam, M. S. (2023). A novel hybrid feature selection and ensemble-based machine learning approach for botnet detection. *Scientific Reports*. https://doi.org/10.1038/s41598-023-48230-1
    - (✓) Khanday, S. A., Fatima, H., Rakesh, N. (2023). Implementation of intrusion detection model for DDoS attacks in lightweight IoT networks. *Expert Systems with Applications*. https://doi.org/10.1016/j.eswa.2022.119330
    - (✓) Altulaihan, E., Almaiah, M. A., Aljughaiman, A. (2024). Anomaly detection IDS for detecting DoS attacks in IoT networks based on machine learning algorithms. *Sensors*. https://doi.org/10.3390/s24020713
    - (✓) Gelgi, M., Guan, Y., Arunachala, S., dkk. (2024). Systematic literature review of IoT botnet DDoS attacks and evaluation of detection techniques. *Sensors*. https://doi.org/10.3390/s24113571
    - (✓) Lu, Y., Cao, Y., Wang, S., dkk. (2024). Research on intrusion detection based on an enhanced random forest algorithm. *Applied Sciences*. https://doi.org/10.3390/app14020714
    - **BELUM TERVERIFIKASI:** Onyebueke dkk. (2023), *Network intrusion detection system using XGBoost and Random Forest algorithms*. Tidak ditemukan di Crossref dan halaman jurnal (jofmath.com) menolak akses otomatis (403). Buka tautan dari proposal secara manual, atau ganti dengan sumber lain yang bisa diverifikasi.
    - **DOI SALAH DI PROPOSAL:** "Vanin dkk. (2022)" di proposal memakai DOI 10.3389/frai.2024.1397480, tetapi DOI itu milik Sahu & Mazumdar (2024), "Exploring security threats and solutions techniques for Internet of Things (IoT): from vulnerabilities to vigilance", *Frontiers in Artificial Intelligence*. Periksa entri ini di proposal dan di daftar pustaka skripsi sebelum dipakai.
16. (✓ dari OpenAlex, hanya abstrak dibaca) Aldabbagh (2026), SISTEMASI, https://doi.org/10.32520/stmsi.v15i9.6932; Reddy & Kuda (2026), *Discover Networks*, https://doi.org/10.1007/s44354-026-00046-x; Arcenas dkk. (2026), *SAR Journal*, https://doi.org/10.18421/sar93-04. Baca teks lengkap sebelum mengutip angka dari makalah ini.

Untuk SINTA 3, targetkan sekitar 20 sampai 30 referensi, mayoritas artikel jurnal atau prosiding 5 tahun terakhir. Cek aturan pasti di pedoman jurnal tujuan, karena tiap jurnal berbeda.
