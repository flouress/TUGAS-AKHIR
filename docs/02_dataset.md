# 02. Dataset

## Sumber

**CIC-YNU-IoTMal 2026**, dirilis oleh Canadian Institute for Cybersecurity (University of New Brunswick) bersama Yokohama National University.

- Halaman resmi: https://www.unb.ca/cic/datasets/ynu-iot-2026.html
- Sitasi utama: Dadkhah, S., Okey, O. D., Maret, S. A., Lo, Y.-W., Firouzi, A., Kuki, R., Sasaki, T., Yoshioka, K., Ban, T., Ozawa, S., & Ghorbani, A. A. (2026). CIC-YNU-IoTMal: A comprehensive multilayer dataset for static and dynamic analysis of IoT malware behavior. *Information Systems*, 102722. https://www.sciencedirect.com/science/article/pii/S0306437926000360
- Halaman resmi tidak mencantumkan lisensi atau tanggal rilis (dicek 2 November 2026). Periksa ulang sebelum artikel dikirim.

Sampel malware dikumpulkan dari IoTPOT dan dijalankan di sandbox berbasis QEMU untuk empat arsitektur CPU. Ada tiga modalitas per eksekusi: PCAP (fitur trafik jaringan), SAR (aktivitas sistem), dan STRACE (system call). **Penelitian ini hanya memakai PCAP.**

## File yang dipakai

`data/raw/<ARCH>/pcap.parquet` untuk ARM, MIPS, MIPSEL, dan x86. File ini disalin dari `../V2/data/raw/`. Tiap file berisi 42 kolom:

| Kelompok | Kolom |
|---|---|
| Label | `MalwareFamily` (Benign, Mirai, Unknown, DarkNexus, Gafgyt, Generic, Tsunami, Agent) |
| Identitas | `Hash` (SHA-256 file malware), `Arch` (konstan per file) |
| Fitur (39) | Header_Length, Protocol Type, Time_To_Live, Rate, fin/syn/rst/psh/ack/ece/cwr_flag_number, ack/syn/fin/rst_count, HTTP, HTTPS, DNS, Telnet, SMTP, SSH, IRC, TCP, UDP, DHCP, ARP, ICMP, IGMP, IPv, LLC, Tot sum, Min, Max, AVG, Std, Tot size, IAT, Number, Variance |

Satu baris adalah satu window/flow trafik. Satu hash (satu sampel malware atau benign) punya puluhan sampai ratusan baris.

Contoh komposisi ARM (dihitung dari file mentah): total 737.651 baris; Mirai 507.772; Unknown 113.620; Benign 51.791; DarkNexus 44.156; Gafgyt 10.450; Generic 9.050; Tsunami 786; Agent 26. Pada subset Benign vs Mirai, **Mirai adalah kelas mayoritas** (sekitar 9 : 1 di ARM).

## Pembersihan (script 01)

1. **Filter kelas.** Hanya `Benign` (label 0) dan `Mirai` (label 1). Famili lain dan "Unknown" dibuang karena di luar ruang lingkup. Zhang dkk. (2026) juga menunjukkan bahwa memasukkan "Unknown" sebagai serangan menggeser skor.
2. **Kolom identitas dibuang dari fitur.** `MalwareFamily` (sumber label), `Arch` (konstan), `Hash` (dipakai hanya untuk split dan analisis per hash). Data ini tidak berisi alamat IP, port, atau timestamp.
3. **Nilai inf menjadi NaN.** Nilai kosong diisi median, dan median dihitung dari data latih saja (di tahap model, bukan di sini).
4. **Baris berlabel konflik dibuang.** Jika satu vektor fitur yang persis sama muncul sebagai Benign dan sebagai Mirai, semua baris dengan vektor itu dibuang. Baris seperti ini tidak mungkin diklasifikasikan benar. Di V2 jumlahnya sangat kecil (76 baris di ARM, 2 di MIPSEL, 0 di MIPS dan x86).
5. **Fitur konstan.** Dicari di data latih (script 02). Di V2: SMTP dan IRC konstan di semua arsitektur, dan SSH konstan di ARM, MIPS, MIPSEL.

## Definisi grup (unit split)

Kalau split hanya per hash, masih ada celah: dua hash berbeda bisa punya baris yang vektor fiturnya identik. Baris kembar seperti itu bisa jatuh di latih dan test sekaligus. Karena itu dibuat **grup**: dua hash masuk satu grup jika keduanya punya minimal satu vektor fitur yang sama, dan aturan ini berlaku berantai (hash A sama dengan B, B sama dengan C, berarti A, B, C satu grup). Secara teknis ini adalah komponen terhubung pada graf hash dan vektor (`scipy.sparse.csgraph.connected_components`). Label tidak dipakai untuk membentuk grup, dan script memeriksa bahwa tidak ada grup yang berisi dua label.

## Grup dominan

Beberapa sampel Mirai menghasilkan sangat banyak baris. Di V2, dua grup Mirai di ARM berisi 29% dari seluruh baris Mirai. Kalau grup seperti itu jatuh ke test, metrik test akan didominasi satu sampel malware. Aturan V3: grup dengan lebih dari 1% baris kelasnya **selalu masuk data latih** dan tidak pernah dipakai sebagai fold validasi. Aturan ini ditetapkan sebelum hasil ada dan dicatat di `config.py` (`DOMINANT_FRAC`).

## Catatan untuk bagian keterbatasan

- Zhang dkk. (2026) menemukan sebagian sampel Mirai tampak "tidur" (dormant) di sandbox: jejak jaringannya sekecil sampel benign. Sampel seperti ini sulit dideteksi hanya dari fitur jaringan. Metrik per hash (`tab5_test_per_hash.csv`) membantu melihat masalah ini.
- Banyak kolom yang namanya seperti indikator (TCP, Telnet, syn_flag_number) ternyata bernilai pecahan antara 0 dan 1 (rasio di dalam window), bukan biner. SMOTE memperlakukan semua kolom sebagai kontinu, jadi hal ini tidak menjadi masalah teknis, tetapi perlu disebut saat menjelaskan data sintetis.
