# GS-DSL Stage 10A • Pemeringkatan ulang kandidat 9F

## Perbandingan deskriptif

Angka dalam persen, dengan penyebut 10.000 per panjang input. Next-10 mengharuskan kesepuluh suku sesuai. GS-DSL menghitung abstain, timeout, dan error sebagai gagal.

| Model | 15 → 1 | 15 → 10 | 25 → 1 | 25 → 10 |
|---|---:|---:|---:|---:|
| TM-OEIS Symbolic | 33.4 | 19.2 | 34.5 | 21.3 |
| TM-OEIS Numeric | 53.1 | 27.4 | 54.9 | 29.5 |
| GS-DSL 9F | 46.14 | 32.11 | 46.82 | 38.73 |
| Batas kandidat tersimpan 9F per metrik | 52.91 | 36.74 | 48.68 | 40.99 |

Sumber baseline — d’Ascoli et al., ICML 2022, [Tabel 7](https://proceedings.mlr.press/v162/d-ascoli22a/d-ascoli22a.pdf#page=8). Kedua Transformer memakai toleransi relatif 1e-10. Pengecekan 9F dengan toleransi tersebut dan kecocokan eksak saat target nol memberi hasil identik dengan skor eksak 9F. Aturan nol asli dan kesamaan setiap data dengan versi penulis belum dipastikan. Kedua Transformer tidak dieksekusi ulang. Dataset historis pernah digunakan selama pengembangan GS-DSL. Selisih ini bersifat deskriptif dan tidak membuktikan keunggulan pada data baru.

Batas kandidat menghitung kasus saat sedikitnya satu kandidat benar untuk metrik bersangkutan. Menentukan kandidat itu dengan melihat jawaban asli tidak dapat digunakan dalam prediksi nyata. Khusus Next-1, pemeringkatan saja tidak akan melampaui angka Numeric dengan kumpulan kandidat ini.

## Eksperimen 10A

1. Periksa hash dataset, runner dan berkas engine terhadap manifest. Periksa ID, target, dan skor mentah. Gunakan hanya prediksi dan kandidat yang sudah ada. Tidak ada pencarian GS-DSL baru.
2. Gunakan 2.720 ID pengembangan yang tercatat sebagai sumber latih. Buang 272 ID lain dengan 15 suku pertama identik terhadap data latih. Gunakan 7.008 ID sisanya pada kedua panjang input. Pemisahan ini lebih ketat untuk input 25 dibanding filter asli 9F yang menyisakan 7.231 ID. Riwayat pengembangan tetap membatasi independensi pengujian.
3. Latih satu GradientBoostingClassifier untuk memprediksi apakah kandidat tepat sepuluh suku. Gunakan 1.072 kasus latih yang punya beberapa pilihan serta memuat jawaban benar, total 12.150 kandidat. Pilihan ini hanya berlaku saat pelatihan. Tetapkan 100 pohon, kedalaman 3, minimum 15 contoh per daun, learning rate 0.07, seed 90419. Setiap kandidat berbobot sama.
4. Saat inferensi, rank.py hanya membaca suku yang teramati, prediksi pilihan 9F, dan daftar kandidat. Fitur mencakup kesepakatan kandidat, pola pengulangan, selisih hingga orde 4, besaran nilai dan konsistensi modular. Pilih skor tertinggi dengan prioritas pilihan lama jika seri. Biarkan kasus tanpa jawaban tetap kosong. Tidak ada ID, target, tanda benar/salah atau informasi dari panjang input lain sebagai fitur.
5. Nilai semua 7.008 kasus per panjang input, termasuk yang tidak menghasilkan jawaban. Ukur perubahan terhadap 9F untuk ID yang sama.

| Input | Metrik | 9F | 10A | Salah jadi benar | Benar jadi salah | Selisih poin persentase |
|---|---|---:|---:|---:|---:|---:|
| 15 | Next-1 | 3158 | 3201 | 48 | 5 | +0.614 |
| 15 | Next-10 | 2232 | 2258 | 28 | 2 | +0.371 |
| 25 | Next-1 | 3227 | 3254 | 27 | 0 | +0.385 |
| 25 | Next-10 | 2699 | 2720 | 21 | 0 | +0.300 |

Total 114 pilihan berubah. Contoh A000124 dengan 15 suku, prediksi awal 120, 135, 151 diganti menjadi 121, 137, 154 dan seluruh sepuluh suku menjadi benar. Berkas switches.jsonl mencatat semua perubahan beserta target untuk audit. Jangan menggunakannya sebagai masukan prediksi.

Kandidat alternatif 9F tersimpan sebagai vektor angka unik yang diurutkan secara leksikografis. Program asal dan skor tiap alternatif tidak ikut tersimpan. 10A menilai prediksi numerik. Jangan mengaitkan prediksi baru dengan program atau sertifikat lama. Untuk memulihkan rumus, cari ulang kasus yang berubah dan verifikasi program yang cocok. Untuk menambah coverage, uji metode baru pada kasus tanpa prediksi dengan anggaran tetap. Gunakan data baru untuk menguji generalisasi setelah metode dibekukan.

## Reproduksi di Windows atau Linux

Ekstrak folder Stage10A di dalam folder GSDSL_Stage9F, sejajar dengan benchmark_full.py. Perintah di bawah dijalankan dari GSDSL_Stage9F. Sesuaikan run10000 jika nama folder hasil berbeda. Folder itu memuat manifest.json, results.jsonl dan summary.json. Simpan OEIS_easy.txt di folder GSDSL_Stage9F.

```powershell
python Stage10A/experiment.py . run10000 --out replay10A
```

Mode ini cukup dengan pustaka standar Python. Model sudah dilatih. Hasil ditulis ke folder baru tanpa mengubah hasil asli. Uji di Linux Python 3.12.16 memerlukan sekitar 9.4 detik untuk membaca, memvalidasi dan menilai ulang. Durasi komputer lain bisa berbeda. metrics.json dan switches.jsonl dari replay identik per byte di lingkungan pengujian dengan keluaran saat pelatihan. Format baris Windows dapat berbeda.

Pelatihan ulang opsional di lingkungan Python terpisah menggunakan NumPy 2.3.5 dan scikit-learn 1.8.0.

```powershell
python -m pip install numpy==2.3.5 scikit-learn==1.8.0
python Stage10A/experiment.py . run10000 --refit --out refit10A
```

Mode refit memeriksa apakah pilihan model hasil ekspor mencapai skor maksimum model asli pada setiap kasus evaluasi yang punya beberapa pilihan. model.json menyimpan pohon untuk pemeringkatan saja. Skor mentah tidak mewakili probabilitas terkalibrasi. Gunakan ulang paket dan hasil 9F asli untuk mereproduksi eksperimen ini.
