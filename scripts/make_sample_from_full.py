"""
Membuat data bawaan data/amazon_products_sample.csv dari dataset ASLI
Amazon Products Dataset 2023 (amazon_products.csv, ±1,4 juta baris).

Sampel berstrata: maksimal 20 produk acak per category_id (248 kategori -> 4.960 baris),
seed tetap agar dapat direproduksi. Semua kolom asli dipertahankan.

Jalankan:  python scripts/make_sample_from_full.py path/ke/amazon_products.csv
"""
import sys
from pathlib import Path

import pandas as pd

src = sys.argv[1] if len(sys.argv) > 1 else "data/amazon_products.csv"
per_cat = int(sys.argv[2]) if len(sys.argv) > 2 else 20
df = pd.read_csv(src)
sample = (df.sample(frac=1, random_state=2023).groupby("category_id").head(per_cat)
          .sample(frac=1, random_state=7))
out = Path(__file__).resolve().parent.parent / "data" / "amazon_products_sample.csv"
sample.to_csv(out, index=False)
print(f"{len(sample):,} baris dari {sample['category_id'].nunique()} kategori -> {out}")
