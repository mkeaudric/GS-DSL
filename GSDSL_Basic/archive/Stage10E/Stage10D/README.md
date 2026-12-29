# GS-DSL 10D — Perluasan kandidat dan audit prediksi

Paket ini melanjutkan hasil 9F dan pilihan 10A–10C. Tidak perlu mengulang 20.000 trial. Untuk membaca keluaran atau melihat contoh, cukup ekstrak ZIP dan jalankan perintah ini di dalam folder Stage10D.

~~~powershell
python show.py A000219 25
~~~

Contoh tersebut memakai transformasi Euler dengan bobot j. Program menghasilkan 696033 sebagai prediksi pertama. Ganti ID dan panjang input (15 atau 25) untuk memeriksa kasus lain. Keluaran mencakup kode GS-DSL jika ekspornya lolos pengujian. Sumber LaTeX ada di folder paper, §7.5 membahas 10D.

## Hasil utama

Sebanyak 7.008 ID yang sama dinilai per panjang input. Dari 10.000 ID, 2.720 dipakai dalam pengembangan dan 272 lagi memiliki 15 suku awal yang sama dengan salah satu ID pengembangan. Data ini pernah dipakai dalam pengembangan sebelumnya. Hasilnya bersifat historis. Eksperimen ini tidak menjalankan ulang model simbolik atau numerik TM-OEIS.

| Input | Metrik | Acuan | Benar sebelumnya | Salah → benar | Benar → salah | Benar 10D | Akurasi 10D |
|---|---|---|---:|---:|---:|---:|---:|
| 15 | Next-1 | 10C | 4.731 | 76 | 3 | 4.804 | 68,55% |
| 15 | Next-10 | 10B | 2.701 | 571 | 23 | 3.249 | 46,36% |
| 25 | Next-1 | 10C | 4.854 | 95 | 2 | 4.947 | 70,59% |
| 25 | Next-10 | 10B | 3.151 | 500 | 6 | 3.645 | 52,01% |

Next-10 mensyaratkan kesepuluh bilangan tepat. Keluaran kosong dihitung salah. Skor Next-1 memakai kolom next1. Skor Next-10 memakai kolom block. Ada 1.077 dan 1.059 kasus dengan next1 berbeda dari block[0] pada input 15 dan 25. Jika hanya mengambil block[0], skor satu langkah menjadi 66,11% dan 67,81%.

## Cara kerja

1. Bangun katalog 115.870 kombinasi parameter dari generator matematika, termasuk predikat digit, hasil kali Euler, fungsi pembangkit rekursif, fungsi multiplikatif dan segitiga dengan koefisien afin. Jumlah kombinasi ini mencakup generator yang menghasilkan suku sama.
2. Cari kandidat dari sepuluh suku pertama pada setiap representasi. Cocokkan seluruh input pada pergeseran yang diizinkan. Urutan representasi di engine.py dimulai dari data asli, lalu beda pertama, beda kedua, invers Euler, resiprokal, dan dua transformasi binomial. Dua representasi invers mensyaratkan suku awal 1.
3. Pada representasi pertama yang cocok, setiap jejak unik hingga 40 suku setelah pergeseran mendapat satu suara. Satu blok harus memiliki lebih dari separuh suara. Filter policies.py menolak beberapa keluarga pada input pendek. Untuk representasi hasil transformasi, hanya Euler, resiprokal dan binomial yang dapat diterima dengan satu kelanjutan unik. Penolakan menghentikan pencarian untuk input tersebut.
4. Program yang dipilih mengisi kedua keluaran. Jika tidak ada pilihan yang diterima, pertahankan blok 10B. Untuk satu langkah, coba aturan faktor relatif prima atau batas kiri segitiga, kemudian pakai prediksi 10C.
5. Pencarian baru hanya menerima prefiks. ID menghubungkan keluaran lama, dan pemuat memeriksa integritas log termasuk target. Pengukuran dilakukan dari berkas prediksi yang telah disimpan. Hash aturan utama tercatat di policy.sha256.

## Audit dan batasan

- Pada input 15 dan 25, sebanyak 1.604 dan 1.676 kasus memilih generator Python. Seluruhnya menghasilkan ulang prefiks dan blok prediksi. Dari jumlah tersebut, 1.535 dan 1.645 benar untuk sepuluh suku aktual.
- Parser GS-DSL asli mereproduksi 1.251 dan 1.323 jejak. Sebanyak 498 kasus belum didukung penerjemah dan 208 mengalami masalah batas atau domain. Jumlah ini menghitung kasus per panjang input, sehingga satu ID dapat terhitung dua kali. Kecocokan dua implementasi pada jendela terbatas tidak membuktikan rumus untuk seluruh indeks.
- Jika hanya perubahan yang lolos parser diterapkan ke 10B, hasilnya 3.071 dan 3.479 blok benar (43,82% dan 49,64%). Baseline 10B sendiri sudah hybrid.
- Keluarga digits memberi tambahan bersih 298 dan 327 blok. Mengembalikan baris tersebut ke 10B tanpa pencarian ulang menghasilkan 42,11% dan 47,35%. Uji terpisah mengeluarkan 628 ID dengan 15 suku awal yang cocok dengan pecahan berlanjut akar bilangan bukan kuadrat 2–1.000 pada pergeseran 0–8. Dari 6.380 sisanya, Next-10 mencapai 41,11% dan 47,30%.
- Uji tambahan setelah penilaian mengganti suku pertama tiap blok yang tersedia dengan next1. Vektor yang hilang dihitung salah untuk kedua metrik. Pada input 15 hasilnya 4.782 benar satu suku dan 3.230 benar satu blok (68,24% dan 46,09%). Pada input 25 hasilnya 4.922 dan 3.643 (70,23% dan 51,98%). Vektor ini dapat menggabungkan dua metode. Skor utama tetap memakai kebijakan semula.

## Reproduksi dengan log lama

Letakkan folder Stage10D sejajar dengan benchmark_full.py dalam paket 9F. Jalankan dari folder 9F menggunakan lingkungan Python 9F. Ganti run10000 dengan lokasi folder yang berisi manifest.json dan results.jsonl asli jika perlu. Pengujian menggunakan Python 3.12 dan dependensi 9F. Pertahankan byte asli dataset dan log karena hash diperiksa sebelum pemrosesan.

~~~powershell
python Stage10D/run.py . run10000 --out replay10D
python Stage10D/evaluate.py . run10000 --out replay10D
python Stage10D/verify.py . run10000 --out replay10D
python Stage10D/diagnostic.py . run10000 --out replay10D
python Stage10D/show.py A000219 25 --out replay10D
~~~

Perintah pertama membangun katalog dan memprediksi 14.016 kasus dari keluaran lama. Pada mesin pengujian, langkah ini memerlukan sekitar 10 detik, di luar waktu 9F, 10A–10C dan audit parser. Waktu di laptop dapat berbeda. Dua proses Python dengan seed hash berbeda menghasilkan predictions.jsonl yang identik. Bandingkan dengan hash berikut.

~~~text
72ae566c7e46a87a05d8bad03f5554f48bea3542708f3edbc3dab16152e88a99
~~~

Paket menyertakan pilihan lama di prior, tanpa menyalin dataset, mesin 9F atau log lengkap. Untuk memeriksa diagnostik awal pada 2.720 ID pengembangan saja, jalankan python Stage10D/pilot.py . run10000. Skrip tersebut mengukur kecocokan sebelum filter kebijakan akhir.

## Isi folder evidence

| Berkas | Isi |
|---|---|
| predictions.jsonl | Keluaran utama, tindakan dan parameter program jika terpilih |
| metrics.json | Skor berpasangan, status lama, keluarga dan analisis sensitivitas |
| programs.jsonl | 2.574 sumber yang lolos parser, terhubung melalui id dan input |
| verified.json | Hasil pemeriksaan generator dan parser |
| diagnostic_vectors.jsonl | Vektor gabungan pascaevaluasi, null bila blok kosong |
| diagnostics.json | Skor vektor gabungan serta dua uji pengembalian ke baseline |

SHA256SUMS mencakup seluruh berkas distribusi selain daftar hash itu sendiri. Buka arsip di lokasi baru agar hasil replay terpisah dari evidence.
