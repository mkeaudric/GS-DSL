# GS-DSL 10E · Sintesis program dan uji generalisasi

Versi ini menggunakan bahasa dan interpreter 9F tanpa Hyper GS-DSL. Paket memuat mesin minimal untuk demo, keluaran 10D, kode 10E, hasil per kasus, dan sumber LaTeX preprint. Bagian 7.6 membahas eksperimen 10E. Pengujian dilakukan dengan Python 3.12.

## Langsung coba

Ekstrak ZIP, buka terminal di folder Stage10E, lalu jalankan perintah berikut. Demo dan pemeriksaan independen tidak memerlukan dataset ataupun log.

~~~powershell
python demo.py
python demo.py --prefix 1 2 5 9 9 2 1 0 4 9 8 9 4 8 7 --steps 10
python inspect10e.py A000008 25
python inspect10e.py A001312 25
python independent.py
~~~

Demo menerima 15 atau 25 bilangan dan menghasilkan hingga 30 suku. Demo hanya menjalankan empat cabang sintesis 10E. Apabila tidak ditemukan program, demo berhenti. Sistem lengkap tetap memakai hasil 10D untuk kasus seperti itu. Untuk sumber 9F dari log, gunakan opsi --run dengan lokasi folder run10000 pada inspect10e.py.

Dua ID pada contoh memiliki 50 suku awal yang sama. Dari 25 suku, program memilih partisi dengan ukuran bagian 1, 2, 5, 10. Program cocok untuk 25 suku berikutnya pada kedua ID. Suku ke-51 adalah 341 untuk A000008 dan 342 untuk A001312. Program memprediksi 341 untuk keduanya.

## Skor utama

Dari snapshot 10.000 ID, sebanyak 2.720 ID dipakai dalam pengembangan. Sebanyak 272 ID lain memiliki 15 suku pertama yang sama dengan ID pengembangan. Sisanya 7.008 ID dinilai pada dua panjang input. Prediksi kosong dihitung salah. Sepuluh suku harus tepat seluruhnya.

| Input | Metrik | Benar 10D | Tambahan benar | Kehilangan | Benar 10E | Akurasi |
|---|---|---:|---:|---:|---:|---:|
| 15 | Next-1 | 4.804 | 183 | 1 | 4.986 | 71,15% |
| 15 | Next-10 | 3.249 | 297 | 4 | 3.542 | 50,54% |
| 25 | Next-1 | 4.947 | 128 | 1 | 5.074 | 72,40% |
| 25 | Next-10 | 3.645 | 223 | 1 | 3.867 | 55,18% |

Kolom next1 dan block dinilai terpisah. Untuk setiap panjang input ada 1.000 perbedaan antara next1 dan block[0] dari 6.975 blok yang diterbitkan. Jika memakai block[0] langsung, Next-1 menjadi 68,79% dan 69,79%. Jika posisi pertama diganti dengan next1, hasil untuk satu vektor menjadi 70,83% dan 50,36% pada input 15 serta 72,06% dan 55,15% pada input 25. Vektor gabungan itu bersifat diagnostik dan bisa memadukan dua model.

## Cara pemilihan

1. Cari digit akar bilangan bulat dengan menguji interval menggunakan aritmetika bilangan bulat. Basis 2–16, pangkat 2–40, bilangan hingga 10.000, dan satu sampai tiga digit sebelum pemisah. Cabang ini mensyaratkan digit awal positif, sedikitnya tiga digit berbeda, dan basis pangkat panjang input minimal 10 pangkat 10.
2. Untuk awalan 1 dan nilai 0 hingga 1.000.000, balik transformasi Euler. Jika semua eksponen teramati bernilai 0 atau 1, coba empat ukuran bagian berbeda dengan nilai terbesar paling tinggi 12.
3. Untuk eksponen biner lainnya, coba dua sampai delapan ukuran. Nilai terbesar dibatasi oleh nilai terkecil antara 16 dan panjang input dikurangi enam. Kedua cabang partisi menganggap semua eksponen yang belum teramati bernilai nol.
4. Untuk deret prima naik, coba penyaringan residu pangkat dengan pangkat 2–10 dan parameter 2–120. Pilihan hanya diambil jika kandidat yang tersisa sepakat pada blok berikutnya.

Urutan di atas tetap. Sumber harus berhasil dieksekusi dan mereproduksi seluruh prefiks sebelum kedua prediksi diganti. Jika tidak, kedua keluaran 10D dipertahankan. Prediksi dibekukan sebelum evaluasi. Setelah sesi terputus, pembuatan ulang seluruh keluaran menghasilkan SHA-256 identik dengan catatan sesi semula.

~~~text
fe55db70ff9b07e75b1f9086fb7db9f7eb4df989ce9a2b554fa9a7c1cc60b51c
~~~

## Apa yang terverifikasi

- Keempat cabang memilih program dalam 781 kasus. Jumlah ini menghitung pasangan ID dan panjang input. Sebanyak 759 benar hingga 10 suku. Pemeriksaan terpisah menggunakan pencarian biner akar, penghitungan partisi, dan enumerasi residu mereproduksi semua keluaran cabang baru.
- Dari 689 kasus yang benar hingga 10 suku serta memiliki 30 suku untuk diperiksa, 684 tetap benar hingga 30 suku. Lima kegagalan lanjutan terjadi pada A008631 dan A045318 dengan 15 input serta A001312, A033552 dan A059349 dengan 25 input. Sebanyak 70 keberhasilan awal lainnya tidak memiliki data sepanjang itu.
- Sebanyak 706 ekspor tambahan kini melengkapi 2.574 kasus 10D yang sudah lolos. Semua 3.280 kasus pilihan program 10D mereproduksi prefiks dan prediksi sepuluh suku di interpreter asli. Beberapa terjemahan menggunakan jumlah register atau rentang pencarian terbatas. Kecocokan eksekusi tidak menjamin rumus benar untuk semua indeks.
- Setelah pergantian kandidat, tersedia sumber yang menghasilkan blok terpilih pada 5.020 dan 4.669 kasus. Jika semua blok tanpa sumber dihitung salah, Next-10 mencapai 3.494/7.008 dan 3.816/7.008, yaitu 49,86% dan 54,45%. Statistik jangka panjang untuk kelompok ini ada di metrics.json pada bagian native. Kolom short_record memisahkan data yang terlalu pendek dari execution_limit.
- Mengembalikan hanya pilihan empat ukuran ke 10D mengurangi Next-10 menjadi 47,57% dan 53,38%. Pada analisis terpisah, jika hanya memakai ID yang prefiksnya unik di dalam evaluasi, Next-10 mencapai 51,49% dan 55,42%. Hasil historis ini sensitif terhadap komposisi keluarga. Baseline TM-OEIS tidak dijalankan ulang.

## Reproduksi

Gunakan paket lokal 9F dan folder log lengkap yang sudah ada. Tidak perlu menjalankan benchmark 20.000 trial lagi. Letakkan Stage10E sejajar dengan benchmark_full.py. Dari direktori 9F, jalankan perintah ini. Sesuaikan run10000 bila lokasi log berbeda.

~~~powershell
python Stage10E/select10e.py . run10000 --out replay10E
python Stage10E/independent.py --out replay10E
python Stage10E/replay.py . run10000 --out replay10E
python Stage10E/recover.py . run10000 --out replay10E
python Stage10E/score.py . run10000 --out replay10E
~~~

Untuk menilai ulang langsung dari arsip, jalankan perintah berikut tanpa menjalankan tahap sintesis lainnya. Perintah menulis ulang metrics.json dari keluaran yang ada. Sebaiknya gunakan salinan folder evidence jika ingin mempertahankan arsip asli.

~~~powershell
python Stage10E/score.py . run10000 --out Stage10E/evidence
~~~

Opsional, jalankan python Stage10E/pilot.py . run10000 --out replay10E untuk diagnostik empat cabang pada ID pengembangan. Skor pengembangan membandingkan blok dari generator dan fallback pengembangan yang tersedia. Paket ini tidak memuat dataset atau log penuh 9F. Integritas keduanya diperiksa terhadap checksum snapshot yang dipakai.

## Berkas bukti

| Berkas dalam evidence | Isi |
|---|---|
| predictions.jsonl | 14.016 keluaran utama beserta 781 sumber dan parameter baru |
| extended.jsonl | Kelanjutan program dari empat cabang 10E |
| legacy.jsonl | Jejak interpreter untuk pilihan lama dari 9F, 10B, dan 10D sebelum pergantian 10E |
| recovered.jsonl | Ekspor dan hasil eksekusi tambahan atas 706 kasus 10D |
| development.json | Diagnostik empat cabang pada ID pengembangan |
| metrics.json | Perbandingan, cakupan sumber, panjang horizon dan sensitivitas |

Jika beberapa berkas memuat pasangan yang sama, penghitungan 10E mendahulukan extended, kemudian recovered, lalu legacy. Sumber 10B berada di programs10b.jsonl, sumber 10D di Stage10D/evidence/programs.jsonl dan sumber 9F di log lokal. Folder runtime berisi modul interpreter dari paket 9F untuk demo. Tidak ada perubahan pada parser.
