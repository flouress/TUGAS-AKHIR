# 06. Persiapan Sidang: Pertanyaan yang Mungkin Muncul

Angka di jawaban bagian hasil diambil dari `output/tables/` dan `script/LAPORAN_SCRIPT.md`. Validasi silang dipakai untuk membandingkan konfigurasi, dan test terkunci dipakai sebagai konfirmasi.

## Tentang perubahan dari proposal

**1. Kenapa dataset diganti dari CIC IoT-DIAD 2024?**
CIC-YNU-IoTMal 2026 menyediakan kolom `Hash` untuk setiap sampel malware, sehingga data bisa dibagi per sampel dan flow dari satu malware tidak muncul di data latih sekaligus data uji. Dataset ini juga dipisah per arsitektur CPU (ARM, MIPS, MIPSEL, x86), yang membuka RQ4. Dataset ini juga lebih baru (2026).

**2. Di proposal Anda memakai random undersampling 50:50. Kenapa berubah?**
Ada dua alasan. Pertama, di dataset ini Mirai justru mayoritas (sekitar 9,8 kali Benign di ARM), jadi undersampling akan membuang ratusan ribu baris Mirai. Kedua, kalau penyeimbangan dilakukan sebelum split, test ikut seimbang dan metriknya tidak mencerminkan kondisi nyata. Di V3, penyeimbangan (SMOTE-ENN) hanya diterapkan pada data latih, dan test dibiarkan pada distribusi asli. SMOTE-ENN juga dijadikan faktor yang diuji, bukan langkah wajib.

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
Karena Mirai mayoritas. Model yang menebak "Mirai" untuk semua baris sudah mendapat accuracy sekitar 87% di test ARM (porsi Mirai 0,874) tanpa belajar apa pun. F1 Macro, Balanced Accuracy, dan MCC memberi bobot yang adil untuk kelas Benign. Accuracy, precision, dan recall tetap dilaporkan karena diminta di proposal.

**12. Kenapa FN dianggap paling penting?**
FN adalah trafik Mirai yang lolos sebagai Benign. Dalam IDS, serangan yang lolos lebih berbahaya daripada alarm palsu, karena perangkat yang terinfeksi bisa dipakai untuk DDoS.

## Tentang hasil (isi setelah eksperimen)

**13. Model mana yang lebih baik?**
Jawab per arsitektur dan per metrik. Dengan semua fitur dan tanpa resampling, F1 Macro XGBoost lebih tinggi daripada Random Forest secara jelas di 4 dari 4 arsitektur (validasi silang; selisih ARM +0,0244, MIPS +0,0018, MIPSEL +0,0019, x86 +0,0026). Selisih itu besar hanya di ARM. Di tiga arsitektur lain sekitar 0,002, jadi dalam praktik kedua model hampir setara. XGBoost punya FP lebih rendah (rata-rata 596 lebih sedikit per fold) tetapi FN lebih tinggi (rata-rata 358 lebih banyak), jelas di 4 dari 4 arsitektur. Dengan SMOTE-ENN selisih F1 Macro nyaris hilang (paling besar 0,0010, arahnya tidak seragam). Hasil test searah (contoh MIPS: RF 0,9763, XGB 0,9778). Ini konsisten dengan Zhang dkk. (2026) yang menemukan pilihan model berpengaruh kecil pada dataset ini, meski angkanya tidak bisa dibandingkan langsung karena fitur dan protokolnya berbeda. Jangan menyimpulkan "XGBoost lebih baik" tanpa menyebut bahwa selisihnya kecil di tiga arsitektur dan FN-nya justru lebih tinggi.

**14. Apakah SMOTE-ENN meningkatkan performa?**
Tidak, bukan secara umum. Di keempat arsitektur dan untuk kedua model, SMOTE-ENN menurunkan FP (RF: rata-rata 1.357 lebih sedikit per fold; XGB: 818) tetapi menaikkan FN (RF: +1.478; XGB: +1.210), dan total error naik di validasi silang (di test, MIPSEL RF turun tipis dari 1.205 menjadi 1.202). F1 Macro XGB naik di ARM (+0,0076) tetapi turun di MIPS (-0,0018), MIPSEL (-0,0024), dan x86 (-0,0046). Balanced Accuracy naik di 4 dari 4 arsitektur, tetapi itu karena kelas Benign kecil dan FP-nya turun, bukan karena lebih banyak Mirai terdeteksi. Di ARM pada tingkat hash, XGB dengan SMOTE-ENN melewatkan 272 dari 558 hash Mirai (tanpa resampling 134). Penjelasan yang masuk akal: SMOTE menambah Benign sintetis sampai jumlahnya sama dengan Mirai, sehingga model lebih jarang menyebut Mirai. Penjelasan ini cocok dengan pola FP turun dan FN naik, tetapi tidak diuji terpisah.

**15. Apa manfaat seleksi SHAP?**
Jumlah fitur turun dari 36 menjadi 15 sampai 17 (ARM, MIPS, MIPSEL) dan dari 37 menjadi 17 sampai 19 (x86), kira-kira separuh. F1 Macro berubah sangat kecil. Tanpa resampling, RF turun jelas di 3 dari 4 arsitektur (-0,0003 sampai -0,0006), dan XGB jelas hanya di 1 dari 4 (-0,0001). Tanpa resampling perubahan terbesar, -0,0012 (ARM XGB), tidak jelas menurut aturan; dengan SMOTE-ENN, ARM XGB -0,0014 jelas (CV), dan di test juga -0,0014 (0,8388 menjadi 0,8374). FN dan FP berubah kecil dengan arah tidak seragam. Jadi manfaatnya model dengan separuh fitur dan performa hampir sama, bukan peningkatan akurasi. Jangan klaim SHAP lebih baik daripada metode seleksi lain karena tidak dibandingkan, dan jangan klaim inferensi lebih cepat karena waktu inferensi hanya diukur satu kali dan tidak diuji khusus untuk efek seleksi fitur.

**16. Kenapa ARM berbeda dari arsitektur lain?**
Ada dua pengamatan. Pertama, F1 Macro test ARM hanya 0,8151 sampai 0,8417, sedangkan tiga arsitektur lain 0,97 sampai 0,98, di semua konfigurasi. Kedua, pada tingkat hash 19,7% (RF) sampai 24,0% (XGB) hash Mirai ARM lolos tanpa resampling, sedangkan di MIPS dan MIPSEL tidak ada. Analisis tambahan (tahap 06) menunjukkan hash yang lolos adalah hash dengan sedikit flow: 64% hash Mirai ARM (356 dari 558) hanya punya 21 sampai 50 flow, sebesar hash Benign (median 26), dan 37% di antaranya lolos; hash Mirai dengan lebih dari 50 flow tidak pernah lolos (0 dari 200). Di MIPS dan MIPSEL hash Mirai hampir semuanya besar (median sekitar 340 flow). Ini sejalan dengan dugaan Zhang dkk. (2026) tentang sampel yang tidak aktif penuh di sandbox, tetapi dugaan itu belum diuji, dan analisisnya dibuat setelah melihat hasil test. Sebut sebagai penjelasan awal, bukan kesimpulan.

**17. Fitur apa yang paling menentukan, dan apakah sama di semua arsitektur?**
Dari `fig4_shap_top10.png` dan `tab7_jaccard_fitur.csv`. TCP masuk lima fitur teratas di semua delapan kombinasi arsitektur dan model. Telnet dan syn_flag_number juga masuk lima teratas di tujuh kombinasi; pengecualiannya ARM RF, yang lebih bergantung pada Header_Length, Rate, dan IAT. Pola ini sesuai perilaku Mirai yang memindai Telnet lewat koneksi TCP dengan paket SYN, tetapi hubungan sebab tidak diuji. Zhang dkk. (2026) juga menyebut Telnet dan inter-arrival time sebagai fitur menonjol. Fitur terpilih yang sama di keempat arsitektur: 16 fitur untuk RF dan 11 untuk XGB. Jaccard antar arsitektur: RF 0,889 sampai 1,000; XGB 0,600 sampai 0,789. Antar fold: RF 0,886 sampai 1,000; XGB 0,736 sampai 0,794, jadi pemilihan fitur RF lebih stabil. Skala nilai SHAP RF dan XGB berbeda satuan, jadi hanya urutan fitur yang dibandingkan.

## Tentang validitas

**18. Apakah hasil bisa direproduksi?**
Ya. Ada satu seed (42) untuk semua langkah, versi library dipin di `requirements.txt` dan dicek otomatis setiap script berjalan, file split disimpan di `splits/`, dan semua langkah tercatat di git.

**19. Bagaimana Anda memastikan test tidak dipakai lebih dari sekali?**
Script 04 berhenti jika hasil test sudah ada. `audit/check_leakage.py` memeriksa bahwa tidak ada script lain yang menyentuh file test. Tag git `design-locked` membuktikan desain ditetapkan sebelum eksperimen.

**20. Bagaimana membuktikan pengaturan tidak diubah setelah melihat hasil?**
Semua pengaturan ada di satu file (`config.py`) dan dikunci dengan tag git `design-locked` sebelum data asli dijalankan. Riwayat git memperlihatkan bahwa file itu tidak berubah setelah tag. Jika ada perubahan, perubahan itu tercatat di tabel deviasi beserta alasannya.

**21. Apa keterbatasan utama?**
Hanya fitur jaringan (PCAP). Tanpa tuning hyperparameter. Hanya 3 fold, sehingga aturan "efek jelas" bukan uji signifikansi dan selisih yang sangat kecil bisa tertandai jelas. Satu split test per arsitektur tanpa interval kepercayaan. Evaluasi di dalam arsitektur, tanpa klaim lintas arsitektur. Famili selain Mirai dan "Unknown" tidak diuji. Tidak ada pembanding metode seleksi fitur lain. Penyebab kesulitan ARM hanya dijelaskan secara deskriptif. Waktu latih dan inferensi hanya diukur satu kali.
