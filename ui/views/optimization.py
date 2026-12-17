import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from ui import runner, shop
from ui import theme as T
from ui.state import POOL_RULES, candidate_pool, fmt_money, fmt_time, working_df


ALGO_OPTIONS = {"Iteratif": "iterative", "Rekursif": "recursive", "Iteratif & Rekursif": "both"}


def _controls(df):
    T.section("1. Pilih Algoritma & Input Size")
    a, b = st.columns([3, 2])
    st.session_state.algo_choice = a.radio(
        "Algoritma", list(ALGO_OPTIONS), horizontal=True,
        index=list(ALGO_OPTIONS).index(st.session_state.algo_choice),
        help="Iteratif = Dynamic Programming Bottom-Up O(n·W). Rekursif = Brute Force O(2ⁿ).")
    st.session_state.pool_size = int(b.number_input(
        "Input size (n) = jumlah produk kandidat", 1, 20_000, int(st.session_state.pool_size), 1,
        help=f"Rekursif hanya dijalankan untuk n ≤ {runner.RECURSIVE_MAX_N} karena waktunya O(2ⁿ)."))
    mode = ALGO_OPTIONS[st.session_state.algo_choice]
    n = st.session_state.pool_size
    if mode != "iterative" and n > runner.RECURSIVE_MAX_N:
        st.warning(f"n = {n} terlalu besar untuk Rekursif (maks. {runner.RECURSIVE_MAX_N}). "
                   "Kecilkan n atau pilih Iteratif.")
    elif mode != "iterative" and n > 22:
        st.info(f"Rekursif dengan n = {n} bisa memerlukan beberapa detik hingga {runner.RECURSIVE_TIMEOUT_S:g} detik (timeout).")

    T.section("2. Parameter Etalase")
    a, b, c, d = st.columns(4)
    st.session_state.capacity = int(a.number_input("Kapasitas gudang (W, unit)", 1, 100_000,
                                                   int(st.session_state.capacity), 5))
    st.session_state.margin_pct = b.slider("Profit margin (%)", 1.0, 100.0, float(st.session_state.margin_pct), 0.5,
                                           help="Estimated Profit = Harga × margin. Asumsi, bukan keuntungan aktual.")
    st.session_state.pool_rule = c.selectbox("Aturan memilih kandidat", POOL_RULES,
                                             index=POOL_RULES.index(st.session_state.pool_rule))
    cats = sorted(df["category"].dropna().unique())
    st.session_state.pool_categories = d.multiselect(
        "Kategori (kosong = semua)", cats, default=[x for x in st.session_state.pool_categories if x in cats])
    cells = n * (st.session_state.capacity + 1)
    if cells > 30_000_000:
        st.warning(f"Tabel DP akan berisi {cells:,} sel (ruang O(n·W)). Pertimbangkan mengurangi n atau W.")
    return mode


def _results(run):
    items, W = run["items"], run["capacity"]
    r = run["primary"]
    T.section(f"Hasil Optimasi • {run['label']}")
    for k, msg in run["errors"].items():
        st.warning(f"{k}: {msg}")
    st.markdown("**Tabel running time**")
    st.dataframe(runner.runtime_table(run), width="stretch", hide_index=True)
    if run["mode"] == "both" and run["iterative"] and run["recursive"]:
        it, rc = run["iterative"], run["recursive"]
        fig = go.Figure(go.Bar(x=["Iteratif", "Rekursif"], y=[it.elapsed * 1e3, rc.elapsed * 1e3],
                               marker_color=[T.CYAN, T.NAVY_3], text=[fmt_time(it.elapsed), fmt_time(rc.elapsed)]))
        fig.update_layout(title=f"Running time pada n = {len(items)} (ms)", yaxis_title="ms")
        st.plotly_chart(T.style_fig(fig, 300), width="stretch")

    c = st.columns(5)
    T.kpi(c[0], "Produk Terpilih", f"{len(r.selected)}", f"dari {r.n_items} kandidat")
    T.kpi(c[1], "Total Estimasi Profit", fmt_money(r.max_value / 100), f"margin {run['margin_pct']:g}%", "green")
    T.kpi(c[2], "Total Berat", f"{r.total_weight:,} unit", "", "navy")
    T.kpi(c[3], "Kapasitas Tersisa", f"{r.remaining_capacity:,} unit", f"dari {W:,} unit", "navy")
    T.kpi(c[4], "Utilisasi Kapasitas", f"{r.utilization * 100:.1f}%", "", "green")

    if run["mode"] == "both" and run["iterative"] and run["recursive"]:
        it, rc = run["iterative"], run["recursive"]
        same = it.max_value == rc.max_value
        st.markdown(
            f"<div class='sw-card' style='margin-top:1rem'>"
            f"{T.badge('PROFIT OPTIMAL SAMA' if same else 'PROFIT BERBEDA', 'ok' if same else 'fail')} &nbsp; "
            f"Iteratif: <b>{fmt_money(it.max_value / 100)}</b> dalam {fmt_time(it.elapsed)} ({it.operations:,} sel DP) • "
            f"Rekursif: <b>{fmt_money(rc.max_value / 100)}</b> dalam {fmt_time(rc.elapsed)} ({rc.operations:,} pemanggilan) • "
            f"Hash input identik: <code>{run['fingerprint']}</code></div>", unsafe_allow_html=True)
        if set(it.selected) != set(rc.selected) and same:
            st.caption("Himpunan produk boleh berbeda bila ada beberapa kombinasi dengan profit maksimum yang sama.")
    viol = {k: v for k, v in run["violations"].items() if v}
    if viol:
        st.error(f"Pelanggaran validasi: {viol}")
    else:
        st.caption("✅ Validasi: kapasitas tidak terlampaui, setiap produk dipilih maksimal sekali, "
                   "total profit konsisten dengan produk terpilih.")

    sel = items.iloc[r.selected].copy()
    show = items.assign(status=["Terpilih" if i in set(r.selected) else "Tidak dipilih" for i in range(len(items))])

    left, right = st.columns([3, 2])
    fig = px.bar(sel.sort_values("est_profit"), x="est_profit", y="title", orientation="h", color="category",
                 title="Estimasi Profit Produk Terpilih", labels={"est_profit": "Estimasi profit (USD)", "title": ""})
    fig.update_layout(showlegend=False)
    left.plotly_chart(T.style_fig(fig, max(360, 22 * len(sel) + 120)), width="stretch")
    fig = go.Figure(go.Indicator(
        mode="gauge+number", value=r.utilization * 100, number={"suffix": "%"},
        title={"text": "Utilisasi Kapasitas"},
        gauge={"axis": {"range": [0, 100]}, "bar": {"color": T.CYAN},
               "steps": [{"range": [0, 100], "color": "#E9F1F8"}]}))
    right.plotly_chart(T.style_fig(fig, 300), width="stretch")
    by_cat = sel.groupby("category")["display_weight"].sum().reset_index()
    fig = px.pie(by_cat, values="display_weight", names="category", hole=.55, title="Pemakaian Kapasitas per Kategori")
    right.plotly_chart(T.style_fig(fig, 320), width="stretch")

    fig = px.scatter(show, x="display_weight", y="est_profit", color="status", hover_name="title",
                     color_discrete_map={"Terpilih": T.CYAN, "Tidak dipilih": "#B8C4D3"},
                     title="Seluruh Kandidat: Berat vs Estimasi Profit",
                     labels={"display_weight": "Berat display (unit)", "est_profit": "Estimasi profit (USD)"})
    fig.update_traces(marker=dict(size=10, line=dict(width=1, color="white")))
    st.plotly_chart(T.style_fig(fig, 380), width="stretch")

    with st.expander("Tabel produk terpilih"):
        st.dataframe(sel[["asin", "title", "category", "price", "display_weight", "est_profit"]],
                 width="stretch", hide_index=True,
                 column_config={"price": st.column_config.NumberColumn("Harga", format="$%.2f"),
                                "est_profit": st.column_config.NumberColumn("Est. profit", format="$%.2f"),
                                "display_weight": st.column_config.NumberColumn("Berat")})
    st.download_button("Unduh produk terpilih (CSV)", sel.to_csv(index=False).encode(),
                       "stockwise_selected_products.csv", "text/csv")


def render():
    T.header("Optimasi Etalase · Optimization",
             "Pilih algoritma dan input size, lalu isi etalase dengan kombinasi produk paling untung.")
    df = working_df()
    mode = _controls(df)
    pool = candidate_pool(df)
    if len(pool) == 0:
        st.warning("Tidak ada kandidat. Ubah filter kategori.")
        return

    left, right = st.columns([3, 2], gap="large")
    with left:
        T.section(f"3. Kandidat Produk (n = {len(pool)}) • berat dapat diedit")
        edited = st.data_editor(
            pool[["asin", "title", "category", "price", "display_weight", "est_profit"]],
            width="stretch", hide_index=True, height=330, key="opt_editor",
            disabled=["asin", "title", "category", "price", "est_profit"],
            column_config={"price": st.column_config.NumberColumn("Harga", format="$%.2f"),
                           "est_profit": st.column_config.NumberColumn("Est. profit", format="$%.2f"),
                           "display_weight": st.column_config.NumberColumn("Berat display", min_value=1, step=1, format="%d")})
        changed = edited["display_weight"].astype("int64") != pool["display_weight"].astype("int64")
        if changed.any():
            for asin, w in zip(edited.loc[changed, "asin"], edited.loc[changed, "display_weight"]):
                st.session_state.weight_overrides[asin] = max(1, int(w))
            st.rerun()
        blocked = mode != "iterative" and len(pool) > runner.RECURSIVE_MAX_N
        if st.button(f"▶ Jalankan {st.session_state.algo_choice} (n = {len(pool)})", type="primary",
                     width="stretch", disabled=blocked):
            with st.spinner("Menjalankan algoritma..."):
                runner.run(mode, pool, st.session_state.capacity)
    with right:
        T.section("Etalase Display")
        shop.cart(st.session_state.last_run, st.session_state.capacity, st.session_state.margin_pct)

    run = st.session_state.last_run
    if run:
        _results(run)
        T.section("Produk di Etalase")
        shop.product_grid(run["items"].iloc[run["primary"].selected], shop.shelf_asins(run))
    else:
        st.info("Tekan tombol Jalankan untuk mengisi etalase secara otomatis.")
