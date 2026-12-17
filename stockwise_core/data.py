"""
Pemuatan, normalisasi, dan pembersihan Amazon Products Dataset 2023.

Skema yang didukung (Kaggle "Amazon Products Dataset 2023 (1.4M Products)"):
    asin, title, imgUrl, productURL, stars, reviews, price, listPrice,
    category_id, isBestSeller, boughtInLastMonth
dan file pendamping amazon_categories.csv: id, category_name.

Loader juga menerima nama kolom alternatif (product_name, actual_price, category, ...)
agar varian dataset Amazon lain tetap bisa dipakai.
"""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import numpy as np
import pandas as pd

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
FULL_PRODUCTS = DATA_DIR / "amazon_products.csv"            # opsional: letakkan dataset penuh di sini
SAMPLE_PRODUCTS = DATA_DIR / "amazon_products_sample.csv"    # sampel ASLI berstrata (20 produk/kategori)
CATEGORIES = DATA_DIR / "amazon_categories.csv"
FULL_SAMPLE_ROWS = 50_000                                     # baris acak yang diambil bila dataset penuh dipakai

ALIASES = {
    "asin": ["asin", "product_id", "id", "sku"],
    "title": ["title", "product_name", "name"],
    "price": ["price", "discounted_price", "final_price", "actual_price", "selling_price"],
    "list_price": ["listPrice", "list_price", "actual_price"],
    "stars": ["stars", "rating", "ratings"],
    "reviews": ["reviews", "rating_count", "no_of_ratings", "review_count"],
    "category_id": ["category_id"],
    "category": ["category_name", "category", "main_category", "categoryName"],
    "is_best_seller": ["isBestSeller", "is_best_seller"],
    "bought_last_month": ["boughtInLastMonth", "bought_in_last_month"],
    "display_weight": ["display_weight", "displayWeight", "weight", "weight_units"],
}

WEIGHT_METHODS = {
    "hash": "Estimasi deterministik dari ASIN (1–10 unit)",
    "price_tier": "Berdasarkan tingkat harga (1/2/4/6/8 unit)",
    "uniform": "Seragam (semua produk berat sama)",
}


def _to_number(series: pd.Series) -> pd.Series:
    if pd.api.types.is_numeric_dtype(series):
        return pd.to_numeric(series, errors="coerce")
    cleaned = series.astype(str).map(lambda s: re.sub(r"[^0-9.\-]", "", s.replace(",", "")))
    return pd.to_numeric(cleaned.replace("", np.nan), errors="coerce")


def read_csv(source, nrows: Optional[int] = None) -> pd.DataFrame:
    return pd.read_csv(source, nrows=nrows, low_memory=False)


def normalize(raw: pd.DataFrame, categories: Optional[pd.DataFrame] = None) -> pd.DataFrame:
    """Petakan kolom dataset ke skema standar StockWise (tanpa menghapus baris)."""
    cols = {}
    for std, options in ALIASES.items():
        for opt in options:
            if opt in raw.columns and opt not in cols.values():
                cols[std] = opt
                break
    if "price" not in cols:
        raise ValueError("Dataset harus memiliki kolom harga (mis. 'price').")
    df = pd.DataFrame(index=raw.index)
    df["asin"] = raw[cols["asin"]].astype(str) if "asin" in cols else [f"ROW{i:07d}" for i in range(len(raw))]
    df["title"] = raw[cols["title"]].astype("string") if "title" in cols else pd.Series("(tanpa judul)", index=raw.index, dtype="string")
    df["price"] = _to_number(raw[cols["price"]])
    df["list_price"] = _to_number(raw[cols["list_price"]]) if "list_price" in cols else np.nan
    df["list_price"] = df["list_price"].where(df["list_price"] > 0)   # listPrice 0 = tidak ada harga coret
    df["stars"] = _to_number(raw[cols["stars"]]) if "stars" in cols else np.nan
    df["reviews"] = _to_number(raw[cols["reviews"]]) if "reviews" in cols else np.nan
    df["bought_last_month"] = _to_number(raw[cols["bought_last_month"]]) if "bought_last_month" in cols else np.nan
    if "is_best_seller" in cols:
        df["is_best_seller"] = raw[cols["is_best_seller"]].astype(str).str.lower().isin(["true", "1", "yes"])
    else:
        df["is_best_seller"] = False

    if "category" in cols:
        df["category"] = raw[cols["category"]].astype("string")
    elif "category_id" in cols:
        cid = pd.to_numeric(raw[cols["category_id"]], errors="coerce")
        df["category_id"] = cid
        mapping = {}
        if categories is not None and {"id", "category_name"} <= set(categories.columns):
            mapping = dict(zip(pd.to_numeric(categories["id"], errors="coerce"), categories["category_name"]))
        df["category"] = cid.map(lambda x: mapping.get(x, f"Category {int(x)}" if pd.notna(x) else pd.NA)).astype("string")
    else:
        df["category"] = pd.Series("Uncategorized", index=raw.index, dtype="string")

    df["display_weight"] = _to_number(raw[cols["display_weight"]]) if "display_weight" in cols else np.nan
    df.attrs["has_weight_column"] = "display_weight" in cols
    df.attrs["column_mapping"] = cols
    return df


@dataclass
class QualityReport:
    rows: int
    missing: pd.DataFrame
    duplicate_asin: int
    duplicate_rows: int
    invalid_price: int


def quality_report(df: pd.DataFrame) -> QualityReport:
    miss = df.isna().sum()
    missing = pd.DataFrame({
        "Kolom": miss.index,
        "Missing": miss.values,
        "Persentase": (miss.values / max(len(df), 1) * 100).round(2),
    })
    return QualityReport(
        rows=len(df),
        missing=missing,
        duplicate_asin=int(df["asin"].duplicated().sum()),
        duplicate_rows=int(df.duplicated().sum()),
        invalid_price=int((df["price"].isna() | (df["price"] <= 0)).sum()),
    )


def clean(df: pd.DataFrame, drop_duplicates=True, drop_invalid_price=True, fill_missing=True) -> tuple[pd.DataFrame, dict]:
    log = {"awal": len(df)}
    out = df.copy()
    if drop_duplicates:
        before = len(out)
        out = out.drop_duplicates(subset="asin", keep="first")
        log["duplikat_dihapus"] = before - len(out)
    if drop_invalid_price:
        before = len(out)
        out = out[out["price"].notna() & (out["price"] > 0)]
        log["harga_tidak_valid_dihapus"] = before - len(out)
    if fill_missing:
        out["title"] = out["title"].fillna("(tanpa judul)").str.strip()
        out["category"] = out["category"].fillna("Uncategorized")
        for c in ("stars", "reviews", "bought_last_month"):
            out[c] = out[c].fillna(0)
    log["akhir"] = len(out)
    return out.reset_index(drop=True), log


def estimate_weights(df: pd.DataFrame, method: str = "hash", uniform_value: int = 3) -> pd.Series:
    """Berat display (unit rak, integer >= 1) bila dataset tidak menyediakan kolom berat.
    Ini adalah ESTIMASI yang dapat diubah pengguna, bukan data asli."""
    if method == "uniform":
        return pd.Series(int(uniform_value), index=df.index, dtype="int64")
    if method == "price_tier":
        bins = [-np.inf, 25, 100, 500, 1500, np.inf]
        return pd.cut(df["price"], bins=bins, labels=[1, 2, 4, 6, 8]).astype("int64")
    return df["asin"].map(lambda a: int(hashlib.md5(str(a).encode()).hexdigest(), 16) % 10 + 1).astype("int64")


def apply_weights(df: pd.DataFrame, method: str = "hash", uniform_value: int = 3) -> pd.DataFrame:
    out = df.copy()
    est = estimate_weights(out, method, uniform_value)
    existing = out["display_weight"]
    out["weight_source"] = np.where(existing.notna() & (existing > 0), "dataset", "estimasi")
    out["display_weight"] = existing.where(existing.notna() & (existing > 0), est)
    out["display_weight"] = out["display_weight"].round().clip(lower=1).astype("int64")
    return out


def add_profit(df: pd.DataFrame, margin_pct: float) -> pd.DataFrame:
    """Estimated Profit = Product Price x Profit Margin (asumsi yang dapat diatur).
    Disimpan juga dalam sen (integer) untuk input algoritma."""
    out = df.copy()
    out["est_profit"] = (out["price"] * margin_pct / 100.0).round(2)
    out["est_profit_cents"] = (out["price"] * 100 * margin_pct / 100.0).round().astype("int64")
    return out


def sample_rows(raw: pd.DataFrame, n: Optional[int], seed: int = 2023) -> pd.DataFrame:
    """Sampel acak n baris (deterministik). n None/0 = semua baris."""
    if not n or n >= len(raw):
        return raw
    return raw.sample(n=n, random_state=seed).reset_index(drop=True)


def load_default() -> tuple[pd.DataFrame, str]:
    """Data bawaan: dataset penuh di data/amazon_products.csv bila ada (sampel acak 50.000 baris),
    selain itu sampel asli berstrata data/amazon_products_sample.csv."""
    cats = read_csv(CATEGORIES) if CATEGORIES.exists() else None
    if FULL_PRODUCTS.exists():
        raw = sample_rows(read_csv(FULL_PRODUCTS), FULL_SAMPLE_ROWS)
        return normalize(raw, cats), f"Amazon Products Dataset 2023 (sampel acak {len(raw):,} baris dari dataset penuh)"
    raw = read_csv(SAMPLE_PRODUCTS)
    return normalize(raw, cats), (f"Amazon Products Dataset 2023 — sampel asli {len(raw):,} produk "
                                  f"(20 per kategori, {raw['category_id'].nunique()} kategori)")


def load_sample() -> pd.DataFrame:
    return load_default()[0]
