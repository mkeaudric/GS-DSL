# GS-DSL Stage 10B — Abstention Recovery

Hasil eksperimen pada 7.008 ID OEIS Easy yang sama dengan evaluasi Stage 10A. Model menerima 15 atau 25 suku dan menghasilkan satu vektor 10 suku. Next-1 memeriksa suku pertama vektor itu. Next-10 mensyaratkan semua 10 bilangan bulat tepat. Penyebut selalu 7.008 per panjang input, termasuk kasus tanpa jawaban. Sintaks GS-DSL tetap sama.

## Hasil pada ID yang dipasangkan

| Input | Kebijakan | Dijawab | Next-1 | Next-10 | Coverage |
|---|---|---:|---:|---:|---:|
| 15 | 10A | 4.200 | 45,68% | 32,22% | 59,93% |
| 15 | 10A + aturan dengan program yang lolos replay | 4.635 | 51,33% | 37,46% | 66,14% |
| 15 | 10A + semua aturan struktural | 4.689 | 52,08% | 38,20% | 66,91% |
| 15 | 10B selektif | 4.918 | 54,58% | 38,34% | 70,18% |
| 15 | 10B lengkap | 6.964 | 62,04% | 38,54% | 99,37% |
| 25 | 10A | 3.732 | 46,43% | 38,81% | 53,25% |
| 25 | 10A + aturan dengan program yang lolos replay | 4.087 | 51,41% | 43,36% | 58,32% |
| 25 | 10A + semua aturan struktural | 4.151 | 52,33% | 44,26% | 59,23% |
| 25 | 10B selektif | 4.618 | 57,45% | 44,85% | 65,90% |
| 25 | 10B lengkap | 6.960 | 64,11% | 44,96% | 99,32% |

Semua kebijakan mempertahankan jawaban 10A. Dalam skor utama, 42 timeout dan dua error pada input 15 serta 48 timeout pada input 25 tetap gagal. Dari 8.352 kasus abstain di 9F, 5.992 masuk evaluasi, 2.271 berasal dari data pengembangan dan 89 memiliki awalan yang sama dengan data pengembangan. Dua kelompok terakhir diproses terpisah dan tidak dihitung. Pada data lengkap ada 2.720 ID pengembangan, 272 alias dan 7.008 ID evaluasi. Alias berarti kecocokan 15 suku pertama dengan setidaknya satu ID pengembangan.

## Kualitas jawaban tambahan

| Input | Sumber baru | Jumlah | Benar 1 | Benar 10 |
|---|---|---:|---:|---:|
| 15 | Struktural | 489 | 449 | 419 |
| 15 | Numerik | 2.275 | 698 | 24 |
| 25 | Struktural | 419 | 413 | 382 |
| 25 | Numerik | 2.809 | 826 | 49 |

Dari 5.084 vektor numerik tambahan, hanya 73 tepat seluruhnya. Pada subset itu akurasi Next-10 sebesar 1,44%. Untuk prediksi berantai dengan biaya kesalahan tinggi, lihat kolom kebijakan struktural atau selektif. Mode lengkap memaksimalkan jumlah jawaban di bawah aturan skor yang memperlakukan jawaban salah dan abstain secara sama. Sebagai pembanding sederhana, mengulang suku terakhir untuk seluruh abstain memberi 208/2.764 dan 187/3.228 hit Next-1 serta 2 dan 29 hit Next-10.

## Cara kerja dan batasan

1. Jalankan ulang pemilihan 10A dari kandidat tersimpan. Terapkan 10B hanya pada status abstain. Fungsi predict di recover.py menerima awalan saja. ID, status, truth, dan suku setelah batas tidak menjadi fitur saat inferensi. Kedua panjang input dari ID yang sama tetap pada satu partisi.
2. structure.py menyusun indeks dari rumus dengan parameter terbatas tanpa mengindeks jawaban OEIS. Contohnya pecahan berlanjut dan digit akar kuadrat, kelas residu prima, aturan digit, pembagian, pangkat dan modulo. Cocokkan seluruh awalan atau selisihnya hingga orde tiga, termasuk offset 0–8. Jika ada beberapa kecocokan, pilih kelanjutan paling sering dengan urutan enumerasi sebagai pemecah seri. Jika gagal, coba rekurensi linear berkoefisien bulat melalui eliminasi eksak dan aturan dua lag. Setiap keluarga memiliki batas pencarian, dan kecocokan awalan tidak menjamin kelanjutan unik.
3. export_gs.py menerjemahkan aturan yang didukung ke sintaks GS-DSL. Parser asli menghasilkan ulang seluruh awalan dan ramalan untuk 790 dari 908 jawaban struktural baru. Dari 790 itu, 686 cocok dengan kesepuluh target. Replay hanya menguji pelaksanaan program. Tidak ada klaim bukti formal tentang barisan tak hingga. Program 10A yang sempat berganti kandidat juga tidak otomatis tersedia.
4. Jika aturan struktural gagal, numeric.py membuat pilihan dari nilai terdahulu, selisih, suffix berulang, perubahan kecil, median, dan kandidat prima. HistGradientBoostingClassifier memberi skor pada kandidat satu langkah. Ulangi dengan memasukkan hasil prediksi sendiri sampai sepuluh langkah. Data latih berasal dari 1.887 kasus pengembangan tanpa kecocokan struktural, dengan cutoff n−4, n−2 dan n, total 5.661 contoh. Model memakai 75 iterasi, maksimal 10 daun, laju 0,08, regularisasi L2 sebesar 2 dan seed 90419. Skor pertama ≥ 0,5 dipakai untuk menerima kandidat numerik dalam mode selektif. Skor ini tidak dikalibrasi sebagai peluang sepuluh suku benar.
5. Jumlah tambahan jawaban tepat 10 suku dari mode selektif ke lengkap hanya 14 dan 8 untuk 2.046 dan 2.342 prediksi tambahan. Model numerik terutama menaikkan Next-1.

### Konsentrasi keluarga barisan

Dari 874 tambahan hit Next-10, 499 berasal dari pecahan berlanjut akar kuadrat (299 dan 200). Satu ID dapat berkontribusi pada dua panjang input. Analisis sensitivitas pascaevaluasi menghapus semua ID yang 15 suku pertamanya cocok dengan pecahan berlanjut akar bilangan bukan kuadrat 2–1.000, offset 0–8. Ini menghapus 628 ID dari kedua sistem, terlepas dari hasil prediksinya. Detektor ini hanya menangkap keluarga tersebut dalam rentang yang diuji.

| 6.380 ID tersisa | Next-1 10A → 10B | Next-10 10A → 10B |
|---|---|---|
| 15 | 45,17% → 58,46% | 30,67% → 32,93% |
| 25 | 44,39% → 60,67% | 36,10% → 39,72% |

Lihat evidence/audit.json untuk angka mentah. Field full_minus_cf di report.json menjawab pertanyaan berbeda, yakni berapa skor dengan penyebut 7.008 jika pemulihan dari keluarga ini dikembalikan ke abstain tanpa mencoba pemulihan lain.

Data historis pernah digunakan pada pengembangan sebelumnya. Pembagian ini mengurangi kebocoran awalan identik tetapi keluarga berkerabat dapat melintasi partisi. Untuk pembanding literatur, [d’Ascoli et al., ICML 2022, Tabel 7](https://proceedings.mlr.press/v162/d-ascoli22a/d-ascoli22a.pdf#page=8) memakai 10.000 ID dan toleransi relatif 1e−10. Kedua Transformer tidak dieksekusi ulang. Angka 10B adalah skor sistem gabungan dan tidak mendukung klaim bahwa GS-DSL simbolik murni mengalahkan sistem lain pada data independen.

## Reproduksi

Ekstrak Stage10B sejajar dengan benchmark_full.py di dalam folder GSDSL_Stage9F. Gunakan paket 9F asli beserta OEIS_easy.txt dan direktori run10000 berisi hasil pengguna. Tahap ini tidak menjalankan benchmark_full.py. Perintah berikut dijalankan dari GSDSL_Stage9F.

Verifikasi cepat atas hasil bawaan, termasuk 790 program dan hit yang dihitung dari sumber data asli.

```powershell
python Stage10B/audit.py . run10000
```

Untuk menghitung ulang dari model tersimpan dengan satu worker, lalu memeriksa skor dan hasil pemisahan data, gunakan perintah berikut. Opsi --all juga menghasilkan berkas tambahan di luar evaluasi yang dibutuhkan oleh audit.

```powershell
python Stage10B/recover.py . run10000 --workers 1 --all --out replay10B
python Stage10B/evaluate.py . run10000 --out replay10B
python Stage10B/audit.py . run10000 --out replay10B
```

Gunakan Python 3.12 atau 3.13 dengan lingkungan asli 9F. Pelatihan ulang hanya diperlukan jika ingin memeriksa cara pembuatan model. Eksperimen dilakukan pada Linux dengan Python 3.12.16, NumPy 2.3.5 dan scikit-learn 1.8.0. Perintah Windows belum diuji langsung. Saat refit, train.py memeriksa kecocokan skor pohon hasil ekspor dengan model scikit-learn. File refit.json tidak menggantikan numeric_model.json secara otomatis.

```powershell
python -m pip install numpy==2.3.5 scikit-learn==1.8.0
python Stage10B/train.py . run10000 --out refit.json
```

Di lingkungan pengujian, inferensi 8.352 kasus pada tiga worker membutuhkan 41,08 detik di luar pelatihan dan penghitungan skor. Prediksi 5.992 kasus evaluasi identik per byte pada tiga dan empat worker. Setiap worker memiliki indeks sendiri, sehingga satu worker lebih hemat RAM. Waktu lokal dapat berbeda.

### Berkas

- evidence/recovered.jsonl menyimpan 5.992 prediksi evaluasi dengan jenis aturan atau skor awal. evidence/development_only.jsonl memisahkan 2.360 kasus lain.
- evidence/programs.jsonl menyimpan 790 sumber program yang diperiksa. sqrt43.gs adalah contoh A010134 pada input 15.
- evidence/report.json menyimpan rincian kebijakan dan keluarga. evidence/audit.json memeriksa ulang hit lewat daftar perubahan asli 10A dan menyimpan analisis sensitivitas.
- rank.py, model.json, metrics10a.json dan switches10a.jsonl berasal dari 10A. Daftar perubahan hanya memuat ID, panjang input, dan pilihan baru untuk audit. numeric_model.json adalah model 10B.
- Paket memerlukan dataset dan log 9F asli. Sumber barisan berasal dari OEIS Foundation Inc., The On-Line Encyclopedia of Integer Sequences, https://oeis.org/. Periksa atribusi dan ketentuan distribusi sebelum publikasi.
