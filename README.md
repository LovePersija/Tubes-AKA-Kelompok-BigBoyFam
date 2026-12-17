# STOCKWISE – Smart Display Optimizer

Tugas Besar **Analisis Kompleksitas Algoritma** • Studi kasus **E-Commerce & Retail**

StockWise menentukan kombinasi produk terbaik untuk mengisi **kapasitas gudang display yang terbatas** agar
**estimasi keuntungan maksimum**, berdasarkan *Amazon Products Dataset 2023*. Masalah ini dimodelkan sebagai
**0/1 Knapsack** dan diselesaikan dengan dua algoritma Python:

| Parameter | Iteratif | Rekursif |
|---|---|---|
| Metode | Dynamic Programming Bottom-Up | Brute Force (tanpa memoization) |
| Waktu | O(n·W) | O(2ⁿ) |
| Ruang | O(n·W) | O(n) |
| File | `stockwise_core/knapsack.py` → `knapsack_dp` | `stockwise_core/knapsack.py` → `knapsack_recursive` |

> **Estimated Profit = Product Price × Profit Margin (dapat diatur).** Ini estimasi berbasis asumsi margin,
> bukan keuntungan aktual; harga jual tidak diklaim sebagai keuntungan.

---

## Pemenuhan requirement aplikasi

| No | Requirement | Di mana |
|---|---|---|
| 1 | Antar muka utama | Halaman **Beranda** (dashboard toko) + navigasi sidebar ke semua fitur |
| 2 | User dapat memilih iteratif, rekursif | Pilihan **Algoritma: Iteratif / Rekursif / Iteratif & Rekursif** di halaman *Optimasi Etalase* dan *Uji Running Time* |
| 3 | User dapat menentukan input size | Kolom **Input size (n)** di *Optimasi Etalase*; di *Uji Running Time* pilih ukuran standar dan/atau ketik ukuran sendiri (mis. `5, 15, 2000`) |
| 4 | Tabel perbandingan running time iteratif vs rekursif | **Tabel Perbandingan Running Time** (satu baris per n: waktu Iteratif, waktu Rekursif, rasio) di *Uji Running Time*; tabel running time juga muncul setelah setiap optimasi |
| 5 | Visualisasi grafik running time | Line chart, bar chart, grafik log, dan jumlah operasi (Plotly) + unduhan PNG (Matplotlib) di *Uji Running Time* |

## 1. Cara menjalankan

Butuh **Python 3.10+** (diuji pada Python 3.13, Streamlit 1.68).

```bash
# 1) Masuk ke folder project
cd stockwise

# 2) (disarankan) buat virtual environment
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS / Linux:
source .venv/bin/activate

# 3) Install dependensi
pip install -r requirements.txt

# 4) Jalankan aplikasi
streamlit run app.py
```

Browser akan terbuka di `http://localhost:8501`.

### Menjalankan pengujian (validasi)
```bash
pytest -q
```

### Benchmark dari terminal (opsional, untuk laporan)
```bash
python benchmark_cli.py                                   # pakai sample bawaan
python benchmark_cli.py --csv amazon_products.csv --categories amazon_categories.csv --nrows 200000
```
Hasil disimpan di `results/benchmark_results.csv`.

---

## 2. Dataset

Data bawaan adalah **data asli Amazon Products Dataset 2023**:

- `data/amazon_products_sample.csv`: sampel berstrata **4.960 produk asli** (20 produk acak per kategori, 248 kategori),
  dibuat dari `amazon_products.csv` (1.426.337 baris) dengan `scripts/make_sample_from_full.py` (seed tetap).
- `data/amazon_categories.csv`: pemetaan `category_id` → nama kategori (248 kategori).

**Memakai dataset penuh:** salin `amazon_products.csv` (±376 MB) ke folder `data/`. Aplikasi otomatis memakainya dan
mengambil **sampel acak 50.000 baris** (seed tetap) agar tetap responsif; atur jumlahnya di halaman Katalog
(0 = semua baris). Bisa juga diunggah atau diisi path-nya di halaman Katalog → "Sumber data & kesehatan data".
Karena file asli diurutkan per kategori, yang diambil adalah sampel **acak**, bukan N baris pertama.

Catatan data asli: `listPrice` = 0 berarti tidak ada harga coret (diperlakukan kosong), ±2,3% produk ber-`price` 0
(dibuang saat cleaning), dan sebagian besar `reviews` bernilai 0.

**Berat display.** Dataset Amazon tidak memiliki kolom berat display. Jika kolom `display_weight`/`weight` tidak ada,
aplikasi memberi berat **estimasi** (deterministik dari ASIN 1–10 unit, berdasarkan tingkat harga, atau seragam),
dan setiap berat **dapat diubah manual** pada tabel (halaman Product Management atau Optimization).

---

## 3. Halaman aplikasi

Tampilan bergaya **seller center e-commerce**: header toko dengan badge Etalase, banner, tile kategori, kartu produk
(harga, diskon, rating, ulasan, Best Seller), dan panel **Etalase Display** mirip keranjang belanja. Gambar produk
diganti ikon kategori agar aplikasi berjalan offline (gambar `imgUrl` dari Amazon tidak dimuat).

1. **Dashboard Overview** – Total Products, Total Categories, Warehouse Capacity, Selected Products,
   Maximum Estimated Profit, Capacity Utilization + grafik profil dataset.
2. **Product Management** – upload CSV, preview, search, filter kategori, sorting harga, data cleaning,
   deteksi missing value & duplikat, input berat produk, pengaturan margin, unduh data bersih.
3. **Optimasi Etalase** – pilih algoritma (Iteratif / Rekursif / keduanya), tentukan input size n, kapasitas, margin, berat; tombol **Jalankan**; tabel running time;
   menampilkan produk terpilih, total keuntungan, total berat, kapasitas tersisa, utilisasi + grafik.
4. **Algorithm Comparison** – tabel teoretis & empiris (input identik, hash SHA-256), bukti profit optimal sama,
   dan **suite validasi otomatis** yang bisa dijalankan saat presentasi.
5. **Uji Running Time · Benchmarking** – pilih algoritma, input size standar atau ketik sendiri; ukuran 1, 10, 20, 30, 40, 50, 100, 200, 500, 1000, 10000, 100000;
   `time.perf_counter()`, repetisi, rata-rata & standar deviasi, timeout rekursif, status
   **COMPLETED / TIMEOUT / SKIPPED**; line chart, bar chart, log runtime chart, operation count comparison (Plotly);
   unduh CSV dan grafik PNG (Matplotlib) untuk laporan.

---

## 4. Kejujuran benchmark

- Setiap angka waktu berasal dari eksekusi algoritma sungguhan yang diukur dengan `time.perf_counter()`.
- **TIMEOUT**: eksekusi rekursif dihentikan saat melewati batas waktu; waktu rata-rata dikosongkan,
  jumlah operasi yang sempat berjalan dicatat.
- **SKIPPED**: algoritma tidak dijalankan (n melebihi batas aman rekursif, ukuran lebih kecil sudah TIMEOUT,
  atau tabel DP melebihi batas memori). Waktu & operasi dikosongkan — **tidak ada angka buatan**.
- Untuk setiap n, kedua algoritma menerima instance yang sama (kolom `input_hash`).
- Instance diambil dari dataset aktif; bila n > jumlah produk (mis. 100.000 pada sample), diambil
  **dengan pengembalian** (kolom `sampled_with_replacement`).
- Garis "teoretis" pada grafik operasi hanya acuan rumus n·(W+1) dan 2ⁿ⁺¹−1, ditandai putus-putus.

Contoh hasil di mesin pengembang (W = 100, 3 repetisi, timeout 5 s, data sampel sebelumnya): rekursif n = 20 ≈ 0,26 s (2,1 juta pemanggilan),
n = 30 → TIMEOUT, n ≥ 40 → SKIPPED; iteratif n = 100.000 ≈ 0,8 s (10,1 juta sel). Angka di mesin Anda akan berbeda.

---

## 5. Validasi (pytest & halaman Algorithm Comparison)

| Pengujian | Lokasi |
|---|---|
| Kedua algoritma menghasilkan keuntungan maksimum yang sama (dan sama dengan oracle `itertools`) | `tests/test_knapsack.py` |
| Kapasitas tidak pernah terlampaui | `tests/test_knapsack.py` |
| Setiap produk hanya dipilih sekali | `tests/test_knapsack.py` |
| Tidak ada hasil benchmark palsu (SKIPPED/TIMEOUT tanpa waktu, COMPLETED punya waktu nyata) | `tests/test_benchmark.py` |
| Input kedua algoritma identik dan tidak dimodifikasi (hash SHA-256) | `tests/test_knapsack.py`, `tests/test_benchmark.py` |
| Jumlah operasi sesuai kompleksitas (2ⁿ⁺¹−1 pemanggilan; n·(W+1) sel) | `tests/test_knapsack.py` |
| Loader, cleaning, estimasi berat & profit | `tests/test_data.py` |

---

## 6. Struktur project

```
stockwise/
├── app.py                      # entry point Streamlit + sidebar navigation
├── benchmark_cli.py            # benchmark tanpa UI
├── requirements.txt
├── .streamlit/config.toml      # tema navy/white/cyan, batas upload 1 GB
├── stockwise_core/
│   ├── knapsack.py             # ALGORITMA: knapsack_dp (iteratif) & knapsack_recursive (rekursif)
│   ├── benchmark.py            # benchmark nyata, timeout, status, fingerprint input
│   ├── data.py                 # load, normalisasi kolom, cleaning, berat, estimasi profit
│   └── validation.py           # suite validasi + oracle itertools
├── ui/
│   ├── theme.py, state.py, runner.py, shop.py (komponen e-commerce)
│   └── views/                  # 5 halaman
├── data/                       # sampel asli Amazon 2023 + kategori (taruh dataset penuh di sini)
├── scripts/make_sample_from_full.py
└── tests/                      # pytest
```

## 7. Catatan teknis

- Profit disimpan dalam **sen (integer)** agar hasil kedua algoritma bisa dibandingkan secara eksak.
- Berat display harus bilangan bulat ≥ 1 (syarat DP berbasis kapasitas).
- Di halaman Optimasi Etalase, Rekursif hanya bisa dijalankan untuk n ≤ 30 (timeout 20 s); pilihan
  **Iteratif & Rekursif** memberi input yang sama persis ke kedua algoritma.
- Bila ada beberapa kombinasi dengan profit maksimum yang sama, kedua algoritma bisa memilih produk berbeda,
  tetapi total profitnya selalu sama.

## 8. Prototype Claude Artifact

`prototype/stockwise_prototype.html` adalah prototype satu-halaman (versi Claude Artifact), memuat data dari `prototype/data/` (buka lewat server lokal, mis. `python -m http.server` di folder `prototype`, karena browser memblokir fetch file lokal). Fungsi algoritma
di dalamnya adalah **file `stockwise_core/knapsack.py` yang sama**, dijalankan sebagai Python asli di browser
lewat Pyodide (WebAssembly), bukan ditulis ulang dalam JavaScript. Buka di browser dengan koneksi internet
(memuat Pyodide & Plotly dari CDN). Waktu eksekusi di Pyodide lebih lambat dari Python lokal; untuk laporan,
pakai benchmark dari aplikasi Streamlit atau `benchmark_cli.py`.
