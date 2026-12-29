# GS-DSL Stage 10C — Short-horizon prediction

Tujuan tahap ini adalah memprediksi satu bilangan bulat berikutnya dari 15 atau 25 suku. Gunakan sistem 10B untuk permintaan 10 suku. Suku pertama dari kedua keluaran dapat berbeda. Bahasa GS-DSL tidak berubah.

## Hasil

Perbandingan berpasangan memakai 7.008 ID yang sama pada setiap panjang input. Jumlah benar memakai kecocokan eksak. Seluruh kasus tetap dalam penyebut.

| Input | 10B | 10B + katalog saja | 10C lengkap | Perbaikan | Regresi | Kenaikan bersih |
|---|---:|---:|---:|---:|---:|---:|
| 15 | 4.348 (62,04%) | 4.602 (65,67%) | 4.731 (67,51%) | 519 | 136 | 383 |
| 25 | 4.493 (64,11%) | 4.695 (66,99%) | 4.854 (69,26%) | 455 | 94 | 361 |

Untuk mencapai setidaknya 70%, diperlukan 4.906 jawaban tepat. Kekurangannya 175 dan 52. Dari 1360 dan 1305 perubahan, sebanyak 705 dan 756 mengubah satu kesalahan menjadi kesalahan lain. Rincian per keluarga ada di evidence/metrics.json.

- Katalog memberi tambahan bersih 254 dan 202 hit. Komponen setelah katalog menyumbang 129 dan 159 hit lagi. Di antara aturan katalog, pola digit menambah bersih 137 dan 131 hit.
- Dengan 628 ID yang awalan 15 sukunya sesuai pecahan berlanjut akar kuadrat dihapus, akurasi 10B ke 10C masih naik dari 58,46% ke 64,31% dan dari 60,67% ke 66,24%. Ini pemeriksaan sensitivitas pada 6.380 ID.
- 10C juga berjalan pada timeout dan error 9F. Jika semua kasus tersebut tetap dianggap gagal, hit 10C menjadi 4.700 dan 4.818 dari 7.008. Tidak ada pembandingan biaya komputasi setara dengan model eksternal.
- Uji mengganti suku pertama dari vektor 10B dengan jawaban 10C menurunkan Next-10 dari 2.701 ke 2.679 dan dari 3.151 ke 3.150. Jangan mengutip skor 10C dan 10B sebagai hasil satu vektor yang sama.

## Metode

1. Simpan pemisahan 10A. Sebanyak 2.720 ID untuk pengembangan, 272 ID lain dikeluarkan karena berbagi awalan 15 suku dan 7.008 sisanya untuk evaluasi. Riwayat pemakaian dataset dan hubungan antarkeluarga membatasi klaim generalisasi. Model belajar dari label kelompok pengembangan saja.
2. Katalog dibuat secara algoritmis di patterns.py dan base/structure.py. Periksa seluruh awalan asli lalu selisih pertama bila perlu. Aturan meliputi predikat digit basis 2–16, bilangan dengan faktor pembentuk terbatas, jumlah dua pangkat, partisi terbatas, dan keluarga aritmetika lain. Ambil mayoritas mutlak prediksi dari kecocokan pada tingkat yang dipilih. Kecocokan berupa radix_digits tidak mengesampingkan prediksi lama karena pola itu ambigu dalam pemeriksaan pengembangan. Kemenangan mayoritas berlaku atas entri katalog yang dapat saling berkaitan. Ini bukan bukti ketunggalan kelanjutan.
3. Bila katalog tidak digunakan, pertahankan jawaban struktural 10B. Untuk jalur lain, buat kandidat dari keluaran 9F, frekuensi, suffix, lag, pola aritmetika dan selisih. Pohon gradient boosting mengurutkan bilangan bulat menggunakan 148 fitur. Gunakan nilai tertinggi untuk jalur numerik atau masukan tanpa jawaban. Jika sudah ada hasil pemeringkatan program, syarat perubahan adalah selisih skor mentah lebih dari 0,65. Skor bukan probabilitas terkalibrasi. Jika kandidat lama tidak tersedia, pilih kandidat terbaik yang ada.
4. Latih model dengan cutoff dasar 15 dan 25. Di kelompok pengembangan dengan 9F abstain, tambahkan dua cutoff internal (n−2 dan n−4). Keluarkan kasus katalog yang sudah terpilih pada cutoff dasar. Tersedia 7.437 contoh dan 299.348 baris kandidat. Setiap kandidat mendapat label kesamaan dengan satu suku asli. Model memakai 130 iterasi, laju 0,065, maksimal 15 daun, minimum 35 contoh per daun, L2 sebesar 2 dan seed 10103.
5. replay.py membentuk input prediktor hanya dari awalan dan prediksi atau keluarga model lama. Nilai target dibaca untuk memvalidasi arsip dan menghitung skor secara terpisah. Program tidak melakukan pencarian 9F ulang. Dua run dengan dua dan tiga worker menghasilkan prediksi identik per byte. Audit juga menjalankan ulang pemeringkat 10A.

## Reproduksi

Ekstrak Stage10C ke direktori GSDSL_Stage9F, di samping benchmark_full.py. Jalankan dari GSDSL_Stage9F. Ganti run10000 sesuai lokasi manifest.json dan results.jsonl asli. Dataset OEIS_easy.txt, daftar exposure dan hasil 9F asli diperlukan. File prior memuat masukan 10B untuk evaluasi ini sehingga direktori Stage10B terpisah tidak diperlukan.

Untuk memeriksa skor yang disimpan, jalankan

```powershell
python Stage10C/evaluate.py . run10000 Stage10C/prior --out Stage10C/evidence
python Stage10C/audit.py . run10000 Stage10C/prior --out Stage10C/evidence
```

Untuk membuat ulang prediksi dalam direktori terpisah, jalankan

```powershell
python Stage10C/replay.py . run10000 Stage10C/prior --out replay10C --workers 1
python Stage10C/evaluate.py . run10000 Stage10C/prior --out replay10C
python Stage10C/audit.py . run10000 Stage10C/prior --out replay10C
```

Satu worker lebih hemat RAM. Uji dilakukan di Linux dengan Python 3.12.16. Perintah Windows belum diuji langsung. Hanya pelatihan ulang yang membutuhkan NumPy 2.3.5 dan scikit-learn 1.8.0.

```powershell
python Stage10C/train.py . run10000 Stage10C/prior --out refit10C
```

Model refit tidak mengganti specialist.json bawaan. Gunakan salinan direktori untuk mencoba model lain. Template dan parameter tetap berasal dari pengembangan eksperimen. Skor 10C adalah pengujian prediksi hibrida, tanpa klaim sertifikat program untuk jawaban baru.

## Isi

- evidence/predictions.jsonl memuat 14.016 prediksi, tindakan pemilih dan metadata aturan jika tersedia. Tidak memuat jawaban target.
- evidence/metrics.json menyimpan hit, regresi dan analisis sensitivitas. evidence/audit.json memeriksa kembali perbandingan 9F–10C.
- base dan prior memuat bagian yang diperlukan dari tahap terdahulu. Berkas data OEIS lengkap dan mesin 9F tetap di paket asli.
- paper/GSDSL_Preprint_10C.tex adalah salinan revisi preprint 9F. Perubahan mencakup abstrak, bagian 7.4 dan batasan. Hasil Lean dan studi modul graf lama dipertahankan dari draf sebelumnya. Kompilasi dua kali dengan pdfLaTeX. Naskah masih draf, tanpa publikasi atau penelaahan sejawat.
- Sumber data berasal dari OEIS Foundation Inc., The On-Line Encyclopedia of Integer Sequences, https://oeis.org/. Tinjau aturan distribusi dan atribusi sebelum publikasi.
