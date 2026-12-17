from pathlib import Path

import plotly.express as px
import streamlit as st

from stockwise_core import data as D
from ui import shop
from ui import theme as T
from ui.state import load_dataframe, working_df


def _load_section():
    T.section("Sumber Dataset")
    st.markdown(
        "Unggah **Amazon Products Dataset 2023** (`amazon_products.csv`) dan, opsional, "
        "`amazon_categories.csv` agar `category_id` dipetakan ke nama kategori. "
        "Secara default aplikasi memakai **sampel asli** dataset ini (20 produk acak per kategori, 248 kategori). "
        "Letakkan `amazon_products.csv` di folder `data/` agar dataset penuh dipakai otomatis.")
    c1, c2 = st.columns(2)
    prod = c1.file_uploader("amazon_products.csv", type=["csv"], key="up_products")
    cats = c2.file_uploader("amazon_categories.csv (opsional)", type=["csv"], key="up_categories")
    with st.expander("Atau muat dari path lokal (lebih cepat untuk file ~350 MB)"):
        p1 = st.text_input("Path amazon_products.csv", placeholder="C:/data/amazon_products.csv")
        p2 = st.text_input("Path amazon_categories.csv (opsional)")
    nrows = st.number_input("Sampel acak N baris (0 = semua)", 0, 2_000_000, 50_000, 10_000,
                            help="Dataset asli ±1,4 juta baris dan diurutkan per kategori, jadi diambil sampel ACAK "
                                 "(seed tetap), bukan N baris pertama.")
    b1, b2 = st.columns([1, 1])
    if b1.button("Muat dataset", type="primary", width="stretch"):
        try:
            limit = int(nrows) or None
            if prod is not None:
                full, name = D.read_csv(prod), prod.name
            elif p1:
                full, name = D.read_csv(Path(p1).expanduser()), Path(p1).name
            else:
                st.warning("Pilih file atau isi path terlebih dahulu.")
                return
            raw = D.sample_rows(full, limit)
            if cats is not None:
                cat_df = D.read_csv(cats)
            elif p2:
                cat_df = D.read_csv(Path(p2).expanduser())
            else:
                cat_df = D.read_csv(D.CATEGORIES) if D.CATEGORIES.exists() else None
            label = name if len(raw) == len(full) else f"{name} (sampel acak {len(raw):,} dari {len(full):,} baris)"
            load_dataframe(D.normalize(raw, cat_df), label)
            st.success(f"Dataset **{label}** dimuat.")
        except Exception as exc:  # tampilkan error yang ramah
            st.error(f"Gagal memuat dataset: {exc}")
    if b2.button("Gunakan data bawaan", width="stretch"):
        df, name = D.load_default()
        load_dataframe(df, name)
        st.success("Data bawaan dimuat.")
    st.caption(f"Dataset aktif: **{st.session_state.source_name}**")


def _quality_section():
    T.section("Kualitas Data & Data Cleaning")
    raw = st.session_state.raw_df
    rep = D.quality_report(raw)
    c = st.columns(4)
    T.kpi(c[0], "Baris Mentah", f"{rep.rows:,}")
    T.kpi(c[1], "Duplikat ASIN", f"{rep.duplicate_asin:,}", f"{rep.duplicate_rows:,} baris identik", "navy")
    T.kpi(c[2], "Harga Tidak Valid", f"{rep.invalid_price:,}", "kosong atau ≤ 0", "navy")
    T.kpi(c[3], "Total Missing", f"{int(rep.missing['Missing'].sum()):,}", "sel kosong di semua kolom")
    st.write("")
    left, right = st.columns([1, 1])
    miss = rep.missing[rep.missing["Missing"] > 0]
    if len(miss):
        fig = px.bar(miss, x="Kolom", y="Missing", text="Persentase", title="Missing Value per Kolom")
        fig.update_traces(marker_color=T.CYAN, texttemplate="%{text}%")
        left.plotly_chart(T.style_fig(fig, 320), width="stretch")
    else:
        left.success("Tidak ada missing value.")
    dups = raw[raw["asin"].duplicated(keep=False)].sort_values("asin")
    right.markdown("**Contoh baris duplikat (berdasarkan ASIN)**")
    right.dataframe(dups[["asin", "title", "price", "category"]].head(50), width="stretch",
                    hide_index=True, height=280)

    with st.form("clean_form"):
        st.markdown("**Opsi cleaning**")
        a, b, c3 = st.columns(3)
        dd = a.checkbox("Hapus duplikat ASIN", True)
        dp = b.checkbox("Hapus harga kosong / ≤ 0", True)
        fm = c3.checkbox("Isi missing (judul, kategori, rating, ulasan)", True)
        if st.form_submit_button("Terapkan cleaning", type="primary"):
            cleaned, log = D.clean(raw, dd, dp, fm)
            st.session_state.clean_df, st.session_state.clean_log = cleaned, log
            st.session_state.last_run = None
    log = st.session_state.clean_log or {}
    st.info(" • ".join(f"{k.replace('_', ' ')}: {v:,}" for k, v in log.items()))


def _weight_section():
    T.section("Berat Display & Estimasi Profit")
    has_w = st.session_state.raw_df.attrs.get("has_weight_column", False)
    if has_w:
        st.success("Dataset memiliki kolom berat display; nilai kosong diisi dengan metode di bawah.")
    else:
        st.warning("Dataset tidak memiliki kolom **Display Weight**. Pilih metode estimasi berat di bawah, "
                   "lalu ubah berat produk tertentu secara manual di tabel (halaman ini atau Optimization).")
    a, b, c = st.columns(3)
    methods = list(D.WEIGHT_METHODS)
    st.session_state.weight_method = a.selectbox(
        "Metode berat default", methods, index=methods.index(st.session_state.weight_method),
        format_func=D.WEIGHT_METHODS.get)
    st.session_state.uniform_weight = b.number_input("Berat seragam (unit)", 1, 1000,
                                                     int(st.session_state.uniform_weight),
                                                     disabled=st.session_state.weight_method != "uniform")
    st.session_state.margin_pct = c.slider("Profit margin (%)", 1.0, 100.0, float(st.session_state.margin_pct), 0.5)
    st.caption("**Estimated Profit = Product Price × Profit Margin.** Ini estimasi berdasarkan asumsi margin, "
               "bukan keuntungan aktual. Harga jual tidak sama dengan keuntungan.")


def _explore_section():
    T.section("Katalog Produk")
    df = working_df()
    a, b, c, d = st.columns([3, 2, 2, 1])
    q = a.text_input("Cari produk", placeholder="Cari judul, ASIN, atau kategori")
    cats = b.multiselect("Kategori", sorted(df["category"].dropna().unique()))
    order = c.selectbox("Urutkan", ["Paling relevan", "Harga termurah", "Harga termahal",
                                    "Estimasi profit tertinggi", "Rating tertinggi"])
    best = d.checkbox("Best Seller", help="Hanya produk berlabel Best Seller")
    view = df
    if q:
        mask = (view["title"].str.contains(q, case=False, na=False, regex=False)
                | view["asin"].str.contains(q, case=False, regex=False)
                | view["category"].str.contains(q, case=False, na=False, regex=False))
        view = view[mask]
    if cats:
        view = view[view["category"].isin(cats)]
    if best:
        view = view[view["is_best_seller"]]
    sort_map = {"Harga termurah": ("price", True), "Harga termahal": ("price", False),
                "Estimasi profit tertinggi": ("est_profit_cents", False), "Rating tertinggi": ("stars", False)}
    if order in sort_map:
        col, asc = sort_map[order]
        view = view.sort_values(col, ascending=asc)

    per = 24
    pages = max(1, -(-len(view) // per))
    p1, p2 = st.columns([4, 1])
    page = p2.number_input("Halaman", 1, pages, 1, key="cat_page") if pages > 1 else 1
    p1.caption(f"{len(view):,} produk • halaman {page} dari {pages}")
    shop.product_grid(view.iloc[(page - 1) * per: page * per], shop.shelf_asins(st.session_state.last_run))

    with st.expander("✏️ Edit berat display produk (tabel)"):
        st.caption("Dataset tidak punya kolom berat display. Ubah berat di kolom **display_weight**; "
                   "nilai ini dipakai oleh kedua algoritma.")
        cols = ["asin", "title", "category", "price", "display_weight", "weight_source", "est_profit"]
        shown = view[cols].head(1000)
        edited = st.data_editor(
            shown, width="stretch", hide_index=True, height=360, key="prod_editor",
            disabled=[c for c in cols if c != "display_weight"],
            column_config={
                "price": st.column_config.NumberColumn("Harga", format="$%.2f"),
                "est_profit": st.column_config.NumberColumn("Est. profit", format="$%.2f"),
                "display_weight": st.column_config.NumberColumn("Berat display", min_value=1, step=1, format="%d"),
            })
        changed = edited["display_weight"].astype("int64") != shown["display_weight"].astype("int64")
        if changed.any():
            for asin, w in zip(edited.loc[changed, "asin"], edited.loc[changed, "display_weight"]):
                st.session_state.weight_overrides[asin] = max(1, int(w))
            st.session_state.last_run = None
            st.rerun()
        if st.session_state.weight_overrides:
            c1, c2 = st.columns([3, 1])
            c1.caption(f"{len(st.session_state.weight_overrides)} produk memakai berat input manual.")
            if c2.button("Reset berat manual"):
                st.session_state.weight_overrides = {}
                st.rerun()
    st.download_button("Unduh data bersih (CSV)", df.to_csv(index=False).encode(), "stockwise_clean_products.csv",
                       "text/csv")


def render():
    T.header("Katalog Produk · Product Management", "Unggah dataset, bersihkan data, atur berat display & margin, lalu jelajahi katalog.")
    with st.expander("📦 Sumber data & kesehatan data", expanded=False):
        _load_section()
        _quality_section()
    _weight_section()
    _explore_section()
