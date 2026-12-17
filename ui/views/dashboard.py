import plotly.express as px
import streamlit as st

from ui import shop
from ui import theme as T
from ui.state import fmt_money, working_df


def render():
    df = working_df()
    run = st.session_state.last_run
    cap = st.session_state.capacity
    r = run["primary"] if run else None

    if r:
        items = run["items"].iloc[r.selected]["category"].tolist()
        text = (f"Etalase terisi {len(r.selected)} produk, {r.total_weight}/{r.capacity} unit, estimasi profit "
                f"{fmt_money(r.max_value / 100)}. Ubah kapasitas atau margin lalu optimasi ulang.")
        shop.banner("Isi etalase dengan kombinasi produk paling untung", text, items, r.utilization)
    else:
        shop.banner("Isi etalase dengan kombinasi produk paling untung",
                    "Gudang display punya ruang terbatas. StockWise memilih produk yang dipajang agar estimasi profit "
                    "maksimum tanpa melebihi kapasitas, memakai 0/1 Knapsack. Buka menu Optimasi Etalase untuk mulai.",
                    [], 0)

    T.section("Ringkasan toko")
    c = st.columns(3)
    T.kpi(c[0], "Total Products", f"{len(df):,}", "setelah data cleaning")
    T.kpi(c[1], "Total Categories", f"{df['category'].nunique():,}", "kategori unik", "navy")
    T.kpi(c[2], "Warehouse Capacity", f"{cap:,} unit", "kapasitas gudang display")
    st.write("")
    c = st.columns(3)
    if r:
        T.kpi(c[0], "Selected Products", f"{len(r.selected):,}", f"dipajang dari {r.n_items} kandidat • {run['label']}", "green")
        T.kpi(c[1], "Maximum Estimated Profit", fmt_money(r.max_value / 100), f"harga × margin {run['margin_pct']:g}%", "green")
        T.kpi(c[2], "Capacity Utilization", f"{r.utilization * 100:.1f}%", f"{r.total_weight} / {r.capacity} unit terpakai", "green")
    else:
        T.kpi(c[0], "Selected Products", "–", "etalase masih kosong")
        T.kpi(c[1], "Maximum Estimated Profit", "–", "belum ada hasil optimasi")
        T.kpi(c[2], "Capacity Utilization", "–", "jalankan Optimasi Etalase")
    st.caption(f"Sumber data: **{st.session_state.source_name}** • Estimated Profit = Harga × "
               f"{st.session_state.margin_pct:g}% (asumsi margin, bukan keuntungan aktual).")

    T.section("Belanja per kategori")
    shop.category_tiles(df["category"].value_counts())

    T.section("Produk paling menguntungkan")
    shop.product_grid(df.sort_values("est_profit_cents", ascending=False).head(12), shop.shelf_asins(run))

    T.section("Profil dataset")
    left, right = st.columns(2)
    top = (df.groupby("category")["est_profit"].sum().sort_values(ascending=False).head(15)
           .sort_values().reset_index())
    fig = px.bar(top, x="est_profit", y="category", orientation="h",
                 title="15 Kategori dengan Total Estimasi Profit Tertinggi",
                 labels={"est_profit": "Total estimasi profit (USD)", "category": ""})
    fig.update_traces(marker_color=T.CYAN)
    left.plotly_chart(T.style_fig(fig, 440), width="stretch")
    p95 = float(df["price"].quantile(0.95))
    fig = px.histogram(df[df["price"] <= p95], x="price", nbins=40,
                       title=f"Distribusi Harga (95% produk ≤ ${p95:,.0f})", labels={"price": "Harga (USD)"})
    fig.update_traces(marker_color=T.NAVY_3)
    right.plotly_chart(T.style_fig(fig, 440), width="stretch")
