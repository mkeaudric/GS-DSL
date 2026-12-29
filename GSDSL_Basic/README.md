# GS-DSL Basic

Naskah utama berbahasa Inggris ada di `GSDSL_Basic.tex`. PDF 54 halaman tersedia terpisah. Edisi ini mencakup pengembangan Basic sampai 10E. Hyper GS-DSL berada di luar cakupannya.

## Mulai dari satu graf

Buka terminal di direktori yang memuat berkas ini. Contoh berikut menggunakan Python 3.12.

```shell
python runtime/gsdsl_stage7c2.py --run examples/register.gs --terms 12
python check_examples.py --catalog
python experiments/crosscheck.py
python archive/Stage10E/independent.py
```

Perintah pertama menghasilkan `[1, 1, 2, 3, 5, 8, 13, 21, 34, 55, 89, 144]`. Bandingkan dengan `fibonacci.gs`, `fib_delay.gs`, dan `jump.gs` di folder yang sama. Bab 4 menunjukkan mengapa empat cara penyimpanan informasi itu memberikan barisan yang sama. Pada `pascal.gs`, ubah hanya baris terakhir menjadi `observe T: 1` untuk memperoleh pangkat dua. Gunakan salinan agar contoh acuan tetap utuh.

| Yang diperiksa | Bahan dan batas pemeriksaan |
|---|---|
| 28 program, masing-masing 32 suku | `check_examples.py` membandingkan keluaran dengan rumus atau prosedur referensi serta `evidence/traces.json`. Dua perubahan bobot juga diuji. Opsi `--catalog` menghitung ulang jumlah jalur normal sampai kedalaman empat. |
| 210 jejak dan 307 kueri | `experiments/crosscheck.py` membandingkan hasil Python dengan keluaran Lean tersimpan di `experiments/results/lean.txt`. Jalankan tanpa opsi Python `-O`. |
| 781 prediksi sintesis 10E | `archive/Stage10E/independent.py` menghitung ulang kelanjutan menurut parameter yang tersimpan. Kecocokan ini memeriksa implementasi, bukan kebenaran semua prediksi terhadap OEIS. |
| Graf hingga | `python gsdsl_stage4.py` memerlukan SymPy, diuji dengan versi 1.14.0. Contoh internalnya mencakup matriks lain di luar pasangan `split.gs` dan `quotient.gs`. |
| Bukti formal | `formal/` memuat sumber dan log verifikasi terdahulu. Dengan Bash dan Lean 4.19.0 yang sesuai, jalankan `bash formal/check.sh`. Kompilasi Lean baru tidak dilakukan dalam revisi ini. |

## Menyunting makalah

Gunakan distribusi TeX Live lengkap atau MiKTeX dengan paket TikZ, AMS, microtype, caption, booktabs, placeins, needspace, fancyhdr, verbatim, geometry, listings, dan hyperref. Jalankan dari direktori ini tiga kali untuk menyelesaikan penomoran, penanda halaman PDF, dan referensi silang.

```shell
pdflatex -interaction=nonstopmode -halt-on-error GSDSL_Basic.tex
pdflatex -interaction=nonstopmode -halt-on-error GSDSL_Basic.tex
pdflatex -interaction=nonstopmode -halt-on-error GSDSL_Basic.tex
```

- `atlas.tex` memuat pemetaan graf ke barisan dan contoh berbagai representasi.
- `algebra.tex` membahas ekuivalensi, reduksi, perubahan sisi dan operasi atas graf serta deret.
- `induction.tex` membahas pembangkitan kandidat, pencarian, validasi dan pemeringkatan.
- `appendices.tex` memuat riwayat pengembangan yang terdokumentasi, rincian hasil dan indeks contoh.
- `discovery_cases.tex` merupakan Lampiran D setelah referensi (halaman 42–54): A059366, A052179, dan A049060. Folder `case_studies/` memuat enam program GS-DSL, skrip pencarian dan pemeriksaan independen, rekaman JSON, dan instruksi reproduksi per studi. Data historis dan b-file OEIS diperoleh secara terpisah. Ketiga studi dipilih dari hasil historis, bukan pengujian independen; penerjemahan manual dan batas klaim kebaruan dijelaskan di lampiran.
- `figures/` berisi 15 diagram vektor monokrom dalam format TikZ. Setiap diagram dapat disunting langsung melalui sumber LaTeX masing-masing. Kompilasi naskah juga menghasilkan gambar, tanpa program penggambar tambahan. Contoh Pascal tetap dibahas di Bab 4.

## Membaca hasil lama dan menambah hasil baru

Bagian 11 dan Lampiran B membedakan eksperimen graf, portofolio lama 9F, serta hasil berpasangan 10A sampai 10E untuk 7.008 ID. Folder `archive/` menyimpan bahan historis 10A, 10B, 10C dan 10E. Tahap 10D berada di dalam 10E. File LaTeX di sana merupakan naskah terdahulu. Versi utama ada di direktori yang memuat panduan ini.

Untuk memeriksa hitungan 10E lama tanpa mencari ulang program, gunakan salinan biner asli `OEIS_easy.txt` dari paket 9F. Ganti jalur pada perintah ini sesuai letak berkas.

```shell
python check_archive.py "../Stage9F/OEIS_easy.txt"
```

Hasil acuan berada di `evidence/archive_audit.json`. Skrip memeriksa SHA-256 data dan prediksi, menghitung ulang keberhasilan pada 7.008 ID, serta mengelompokkan prefiks identik untuk menghitung batas akibat ambiguitas. Dataset asli dan log portofolio lengkap merupakan masukan terpisah. Skrip historis di bawah `archive/` dan `experiments/reproduce.py` mengikuti protokol masing-masing dan dapat memerlukan dependensi atau data tambahan.

**Uji final pada 10.000 ID masih menunggu.** Bab 13 berisi rancangan eksperimen. Dua panjang masukan berarti 20.000 kueri per metode. Hasil lama 9F, keluaran demo 10E, dan skor publikasi Transformer tidak dapat menggantikan hasil uji ini. Setelah hasil tersedia, gunakan penanda `Insert an audited all-identifier results section` di naskah utama dan perbarui abstrak, pernyataan cakupan eksperimen, Bab 13 serta kesimpulan. Simpan hasil lama dengan labelnya.

`SHA256SUMS` mencatat isi berkas sumber saat distribusi. Untuk memeriksa paket asli di Linux, jalankan `sha256sum --check --quiet SHA256SUMS` sebelum menyunting.
