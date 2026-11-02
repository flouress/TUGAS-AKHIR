# 06. Persiapan Sidang: Pertanyaan yang Mungkin Muncul

Jawaban di bawah adalah kerangka. Setelah eksperimen dijalankan, isi bagian bertanda [angka] dengan hasil sebenarnya dari `output/tables/`.

## Tentang perubahan dari proposal

**1. Kenapa dataset diganti dari CIC IoT-DIAD 2024?**
CIC-YNU-IoTMal 2026 menyediakan kolom `Hash` untuk setiap sampel malware, sehingga data bisa dibagi per sampel dan flow dari satu malware tidak muncul di data latih sekaligus data uji. Dataset ini juga dipisah per arsitektur CPU (ARM, MIPS, MIPSEL, x86), yang membuka RQ4. Dataset ini juga lebih baru (2026).

**2. Di proposal Anda memakai random undersampling 50:50. Kenapa berubah?**
Ada dua alasan. Pertama, di dataset ini Mirai justru mayoritas (sekitar sembilan kali Benign di ARM), jadi undersampling akan membuang ratusan ribu baris Mirai. Kedua, kalau penyeimbangan dilakukan sebelum split, test ikut seimbang dan metriknya tidak mencerminkan kondisi nyata. Di V3, penyeimbangan (SMOTE-ENN) hanya diterapkan pada data latih, dan test dibiarkan pada distribusi asli. SMOTE-ENN juga dijadikan faktor yang diuji, bukan langkah wajib.

**3. Kenapa tidak split 80:20 acak seperti di proposal?**
Satu sampel malware menghasilkan puluhan sampai ratusan flow. Pada split acak per baris, flow dari sampel yang sama bisa ada di latih dan uji, sehingga model cukup "menghafal" sampel itu. Zhang dkk. (2026) menunjukkan 100% window test berbagi hash dengan data latih pada split acak di dataset ini. Rasio 80:20 tetap dipakai, tetapi unitnya grup hash.

## Tentang metode

**4. Apa itu grup, dan kenapa tidak cukup split per hash?**
Dua hash berbeda kadang punya flow dengan nilai fitur yang identik. Kalau satu hash di latih dan satunya di test, model melihat baris yang sama di kedua sisi. Hash yang berbagi minimal satu vektor fitur digabung menjadi satu grup, dan grup itulah yang dibagi.

**5. Kenapa ada grup yang dipaksa masuk data latih?**
Beberapa sampel Mirai menghasilkan sangat banyak flow (lebih dari 1% baris kelasnya). Kalau satu sampel seperti itu masuk test, metrik test praktis hanya mengukur satu malware. Aturan ini ditetapkan sebelum ada hasil dan berlaku sama untuk semua konfigurasi.

**6. Kenapa memakai 3 fold, bukan 5 atau 10?**
SMOTE-ENN memakai KNN pada ratusan ribu baris dan butuh beberapa menit per fit. Ada 8 konfigurasi dan 4 arsitektur. Tiga fold memberi rata-rata dan simpangan baku dengan waktu yang masih wajar. Konsekuensinya, uji signifikansi statistik tidak dipakai; sebagai gantinya dipakai aturan "efek jelas" yang ditetapkan di awal.

**7. Apa bedanya validasi silang dengan test terkunci?**
Validasi silang dipakai untuk membandingkan konfigurasi (RQ1 sampai RQ3). Test terkunci hanya dibuka sekali di akhir untuk konfirmasi. Karena test tidak pernah dipakai untuk memilih apa pun, angka test adalah perkiraan jujur untuk data baru dari arsitektur yang sama.

**8. Kenapa hyperparameter tidak dituning?**
Tujuan RQ1 adalah membandingkan pendekatan bagging dan boosting pada kondisi yang setara. Tuning menambah satu sumber variasi lagi dan butuh data validasi tambahan. Nilai default ditulis eksplisit di `utils.py` dan di Bab III. Ini dicatat sebagai keterbatasan.

**9. Bagaimana SMOTE-ENN bekerja di data ini?**
SMOTE membuat sampel Benign sintetis (karena Benign minoritas) dengan interpolasi antar tetangga terdekat sampai jumlahnya sama dengan Mirai. Setelah itu ENN membuang sampel dari kedua kelas yang mayoritas tetangganya berbeda kelas. Semua ini hanya pada bagian latih.

**10. Bagaimana fitur dipilih dengan SHAP? Apakah tidak bocor?**
Model full_none dilatih pada bagian latih, SHAP dihitung pada 500 baris asli per kelas dari bagian latih yang sama, fitur diurutkan berdasarkan rata-rata |SHAP|, lalu diambil fitur teratas sampai kumulatifnya 95%. Data validasi dan test tidak dipakai. Seleksi diulang di setiap fold, dan untuk model final dihitung dari seluruh data latih.

**11. Kenapa accuracy bukan metrik utama?**
Karena Mirai mayoritas. Model yang menebak "Mirai" untuk semua baris sudah mendapat accuracy sekitar 90% di ARM tanpa belajar apa pun. F1 Macro, Balanced Accuracy, dan MCC memberi bobot yang adil untuk kelas Benign. Accuracy, precision, dan recall tetap dilaporkan karena diminta di proposal.

**12. Kenapa FN dianggap paling penting?**
FN adalah trafik Mirai yang lolos sebagai Benign. Dalam IDS, serangan yang lolos lebih berbahaya daripada alarm palsu, karena perangkat yang terinfeksi bisa dipakai untuk DDoS.

## Tentang hasil (isi setelah eksperimen)

**13. Model mana yang lebih baik?**
Jawab per arsitektur dan per metrik dari `tab4b_ringkasan_efek.csv` (efek RQ1). Contoh bentuk kalimat: "F1 Macro XGB lebih tinggi daripada RF secara jelas di [n] dari 4 arsitektur, dengan selisih rata-rata [angka]." Jika tidak ada efek jelas, katakan begitu. Ini konsisten dengan Zhang dkk. (2026), yang menemukan pilihan model hampir tidak berpengaruh di dataset ini.

**14. Apakah SMOTE-ENN meningkatkan performa?**
Jangan menjawab "ya" secara umum. Jawab per metrik dari `tab4b_ringkasan_efek.csv`. Pola yang perlu diwaspadai: SMOTE menambah sampel Benign sintetis, sehingga model bisa lebih jarang menyebut Mirai. Akibatnya FP turun tetapi FN naik. Kalau pola itu muncul, jelaskan sebagai trade-off, bukan peningkatan.

**15. Apa manfaat seleksi SHAP?**
Jumlah fitur turun dari [36/37] menjadi [angka], dengan perubahan F1 Macro [angka]. Jangan klaim SHAP lebih baik dari metode seleksi lain, karena V3 tidak membandingkannya. Jangan klaim inferensi lebih cepat, karena tidak diukur secara khusus.

**16. Kenapa ARM berbeda dari arsitektur lain?**
Lihat `tab3_test.csv` dan `tab5_test_per_hash.csv`. Kemungkinan penjelasan yang didukung literatur: Zhang dkk. (2026) menemukan ARM paling sulit dalam skenario lintas arsitektur dan mengaitkannya dengan pergeseran domain pada data benign ARM, serta adanya sampel Mirai yang tidak aktif di sandbox. Sebut ini sebagai kemungkinan, bukan kesimpulan, kecuali ada analisis yang membuktikannya.

**17. Fitur apa yang paling menentukan, dan apakah sama di semua arsitektur?**
Dari `fig4_shap_top10.png` dan `tab7_jaccard_fitur.csv`. Kaitkan dengan perilaku Mirai: pemindaian Telnet, SYN flag, IAT, dan jumlah paket. Zhang dkk. (2026) juga melaporkan Telnet dan IAT sebagai fitur penting.

## Tentang validitas

**18. Apakah hasil bisa direproduksi?**
Ya. Ada satu seed (42) untuk semua langkah, versi library dipin di `requirements.txt` dan dicek otomatis setiap script berjalan, file split disimpan di `splits/`, dan semua langkah tercatat di git.

**19. Bagaimana Anda memastikan test tidak dipakai lebih dari sekali?**
Script 04 berhenti jika hasil test sudah ada. `audit/check_leakage.py` memeriksa bahwa tidak ada script lain yang menyentuh file test. Tag git `design-locked` membuktikan desain ditetapkan sebelum eksperimen.

**20. Bagaimana membuktikan pengaturan tidak diubah setelah melihat hasil?**
Semua pengaturan ada di satu file (`config.py`) dan dikunci dengan tag git `design-locked` sebelum data asli dijalankan. Riwayat git memperlihatkan bahwa file itu tidak berubah setelah tag. Jika ada perubahan, perubahan itu tercatat di tabel deviasi beserta alasannya.

**21. Apa keterbatasan utama?**
Hanya fitur jaringan; tanpa tuning; 3 fold sehingga tanpa uji signifikansi; evaluasi di dalam arsitektur, jadi tidak ada klaim lintas arsitektur; famili selain Mirai dan "Unknown" tidak diuji; tidak ada pembanding metode seleksi fitur lain.
