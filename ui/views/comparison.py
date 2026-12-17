import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from stockwise_core.validation import benchmark_integrity_check, run_validation, summarize
from ui import runner
from ui import theme as T
from ui.state import candidate_pool, fmt_money, fmt_time

THEORY = pd.DataFrame({
    "Parameter": ["Metode", "Pendekatan", "Waktu", "Ruang", "Memoization", "Skalabilitas", "Optimal?"],
    "Iteratif": ["Bottom-Up DP", "Mengisi tabel dp[i][w] dari kecil ke besar", "O(n·W)", "O(n·W)",
                 "Ya (tabel)", "Ribuan–ratusan ribu produk", "Ya, eksak"],
    "Rekursif": ["Brute Force", "Mencoba semua 2ⁿ kombinasi ambil/tidak", "O(2ⁿ)", "O(n)",
                 "Tidak", "± ≤ 25 produk", "Ya, eksak"],
})


def render():
    T.header("Algorithm Comparison", "Iteratif (DP Bottom-Up) vs Rekursif (Brute Force) pada input yang identik.")
    T.section("Perbandingan Teoretis")
    st.dataframe(THEORY, width="stretch", hide_index=True)

    T.section("Perbandingan Empiris (input identik)")
    run = st.session_state.last_run
    c1, c2 = st.columns([3, 1])
    n_cmp = min(int(st.session_state.pool_size), runner.RECURSIVE_MAX_N)
    c1.caption("Memakai hasil terakhir dengan pilihan **Iteratif & Rekursif** dari halaman Optimasi Etalase, "
               f"atau jalankan di sini dengan n = {n_cmp}.")
    if c2.button("⇄ Jalankan Iteratif & Rekursif", type="primary", width="stretch"):
        with st.spinner("Menjalankan kedua algoritma..."):
            run = runner.run("both", candidate_pool().head(n_cmp), st.session_state.capacity)
    if run and run["mode"] == "both" and run["iterative"] and run["recursive"]:
        it, rc = run["iterative"], run["recursive"]
        same = it.max_value == rc.max_value
        st.markdown(T.badge("✔ Keuntungan optimal keduanya SAMA" if same else "✘ Keuntungan optimal BERBEDA",
                            "ok" if same else "fail"), unsafe_allow_html=True)
        table = pd.DataFrame({
            "Parameter": ["Metode", "Kompleksitas waktu", "Kompleksitas ruang", "Jumlah produk (n)", "Kapasitas (W)",
                          "Hash input", "Maximum estimated profit", "Produk terpilih", "Total berat",
                          "Utilisasi", "Operasi", "Waktu eksekusi"],
            "Iteratif": ["Bottom-Up DP", "O(n·W)", "O(n·W)", it.n_items, it.capacity, run["fingerprint"],
                         fmt_money(it.max_value / 100), len(it.selected), it.total_weight,
                         f"{it.utilization * 100:.1f}%", f"{it.operations:,} sel DP", fmt_time(it.elapsed)],
            "Rekursif": ["Brute Force", "O(2ⁿ)", "O(n)", rc.n_items, rc.capacity, run["fingerprint"],
                         fmt_money(rc.max_value / 100), len(rc.selected), rc.total_weight,
                         f"{rc.utilization * 100:.1f}%", f"{rc.operations:,} pemanggilan", fmt_time(rc.elapsed)],
        }).astype(str)
        st.dataframe(table, width="stretch", hide_index=True)
        left, right = st.columns(2)
        fig = go.Figure(go.Bar(x=["Iteratif", "Rekursif"], y=[it.elapsed * 1e3, rc.elapsed * 1e3],
                               marker_color=[T.CYAN, T.NAVY_3], text=[fmt_time(it.elapsed), fmt_time(rc.elapsed)]))
        fig.update_layout(title="Waktu Eksekusi (ms)", yaxis_title="ms")
        left.plotly_chart(T.style_fig(fig, 340), width="stretch")
        fig = go.Figure(go.Bar(x=["Iteratif", "Rekursif"], y=[it.operations, rc.operations],
                               marker_color=[T.CYAN, T.NAVY_3], text=[f"{it.operations:,}", f"{rc.operations:,}"]))
        fig.update_layout(title="Jumlah Operasi (skala log)", yaxis_type="log")
        right.plotly_chart(T.style_fig(fig, 340), width="stretch")
    else:
        st.info("Belum ada hasil perbandingan kedua algoritma.")

    T.section("Validasi Otomatis")
    st.caption("Ratusan instance acak diselesaikan oleh kedua algoritma dan dibandingkan dengan oracle independen "
               "(enumerasi itertools). Juga diperiksa bahwa benchmark tidak memuat angka buatan.")
    a, b = st.columns([1, 3])
    cases = a.number_input("Jumlah kasus uji", 50, 2000, 300, 50)
    if a.button("Jalankan validasi", type="primary"):
        with st.spinner("Memvalidasi..."):
            st.session_state.validation_df = run_validation(int(cases))
            st.session_state.integrity = benchmark_integrity_check()
    vdf = st.session_state.validation_df
    if vdf is not None:
        summ = summarize(vdf)
        integ = st.session_state.get("integrity", {})
        extra = pd.DataFrame([
            {"Pengujian": "Benchmark: waktu hanya dari eksekusi COMPLETED yang nyata", "Lulus": int(integ.get("completed_have_positive_times", 0)), "Total": 1},
            {"Pengujian": "Benchmark: SKIPPED tidak memiliki waktu/operasi (tidak ada angka buatan)", "Lulus": int(integ.get("skipped_have_no_times", 0)), "Total": 1},
            {"Pengujian": "Benchmark: hash input kedua algoritma identik di setiap n", "Lulus": int(integ.get("identical_inputs", 0)), "Total": 1},
            {"Pengujian": "Benchmark: profit optimal sama saat keduanya COMPLETED", "Lulus": int(integ.get("results_match", 0)), "Total": 1},
        ])
        extra["Status"] = extra.apply(lambda r: "PASS" if r["Lulus"] == r["Total"] else "FAIL", axis=1)
        allres = pd.concat([summ, extra], ignore_index=True)
        ok = (allres["Status"] == "PASS").all()
        b.markdown(T.badge("SEMUA PENGUJIAN LULUS" if ok else "ADA PENGUJIAN GAGAL", "ok" if ok else "fail"),
                   unsafe_allow_html=True)
        b.dataframe(allres, width="stretch", hide_index=True)
        with st.expander("Detail kasus uji"):
            st.dataframe(vdf, width="stretch", hide_index=True, height=300)
