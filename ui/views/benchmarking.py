import io
import time

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from stockwise_core.benchmark import (COMPLETED, DEFAULT_SIZES, BenchmarkConfig, comparison_table, config_dict,
                                      environment_info, run_benchmark)
from ui import theme as T
from ui.state import fmt_time, working_df

LABEL = {"iterative": "Iteratif (DP)", "recursive": "Rekursif (Brute Force)"}
COLORS = {LABEL["iterative"]: T.CYAN, LABEL["recursive"]: T.NAVY_3}


def _charts(df: pd.DataFrame):
    d = df.copy()
    d["Algoritma"] = d["algorithm"].map(LABEL)
    done = d[d["status"] == COMPLETED].copy()
    done["avg_ms"] = done["avg_time_s"] * 1e3
    done["n_str"] = done["n"].map(lambda x: f"{x:,}")

    a, b = st.columns(2)
    fig = px.line(done, x="n", y="avg_ms", color="Algoritma", markers=True, color_discrete_map=COLORS,
                  error_y=done["std_time_s"] * 1e3, title="Line Chart: Rata-rata Running Time",
                  labels={"n": "Jumlah produk (n)", "avg_ms": "Waktu rata-rata (ms)"})
    fig.update_xaxes(type="log")
    a.plotly_chart(T.style_fig(fig), width="stretch")

    order = [f"{x:,}" for x in sorted(done["n"].unique())]
    fig = px.bar(done, x="n_str", y="avg_ms", color="Algoritma", barmode="group", color_discrete_map=COLORS,
                 category_orders={"n_str": order}, title="Bar Chart: Running Time per Ukuran Input",
                 labels={"n_str": "Jumlah produk (n)", "avg_ms": "Waktu rata-rata (ms)"})
    b.plotly_chart(T.style_fig(fig), width="stretch")

    a, b = st.columns(2)
    fig = px.line(done, x="n", y="avg_time_s", color="Algoritma", markers=True, color_discrete_map=COLORS,
                  log_x=True, log_y=True, title="Logarithmic Runtime Chart (log–log)",
                  labels={"n": "n (log)", "avg_time_s": "Waktu (detik, log)"})
    to = d[d["status"] == "TIMEOUT"]
    if len(to):
        timeout_s = st.session_state.bench_meta["config"]["recursive_timeout"]
        fig.add_trace(go.Scatter(x=to["n"], y=[timeout_s] * len(to), mode="markers", name="TIMEOUT (≥ batas)",
                                 marker=dict(symbol="x", size=14, color=T.AMBER)))
    a.plotly_chart(T.style_fig(fig), width="stretch")

    ops = d[d["operations"].notna()].copy()
    fig = go.Figure()
    for algo, name in LABEL.items():
        m = ops[ops["algorithm"] == algo]
        fig.add_trace(go.Scatter(x=m["n"], y=m["operations"], mode="lines+markers", name=f"{name} – terukur",
                                 line=dict(color=COLORS[name], width=3)))
        th = d[(d["algorithm"] == algo) & (d["theoretical_ops"] < 1e30)]
        fig.add_trace(go.Scatter(x=th["n"], y=th["theoretical_ops"], mode="lines", name=f"{name} – teoretis",
                                 line=dict(color=COLORS[name], dash="dot")))
    fig.update_layout(title="Operation Count Comparison (log–log)", xaxis_type="log", yaxis_type="log",
                      xaxis_title="n", yaxis_title="Operasi")
    b.plotly_chart(T.style_fig(fig), width="stretch")
    st.caption("Operasi terukur: Iteratif = jumlah sel tabel DP yang diisi; Rekursif = jumlah pemanggilan fungsi "
               "(dihitung saat eksekusi). Garis putus-putus = batas teoretis n·(W+1) dan 2ⁿ⁺¹−1, hanya sebagai acuan.")


def _report_png(df: pd.DataFrame) -> bytes:
    """Grafik statis (Matplotlib) untuk laporan: running time log-log + jumlah operasi."""
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5), dpi=150)
    for algo, name in LABEL.items():
        d = df[(df["algorithm"] == algo) & (df["status"] == COMPLETED)]
        color = COLORS[name]
        axes[0].plot(d["n"], d["avg_time_s"], marker="o", color=color, lw=2, label=name)
        o = df[(df["algorithm"] == algo) & df["operations"].notna()]
        axes[1].plot(o["n"], o["operations"], marker="o", color=color, lw=2, label=name)
    for ax, title, ylab in ((axes[0], "Rata-rata running time", "detik"), (axes[1], "Jumlah operasi", "operasi")):
        ax.set_xscale("log"); ax.set_yscale("log"); ax.set_title(title, color=T.NAVY)
        ax.set_xlabel("n (jumlah produk)"); ax.set_ylabel(ylab); ax.grid(alpha=.3); ax.legend()
    fig.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png")
    plt.close(fig)
    return buf.getvalue()


def render():
    T.header("Performance Benchmarking · Uji Running Time",
             "Pilih algoritma dan input size, lalu ukur running time nyata (time.perf_counter) dengan repetisi dan timeout.")
    df_products = working_df()
    T.section("1. Pilih Algoritma")
    algo_choice = st.radio("Algoritma yang diuji", ["Iteratif & Rekursif", "Iteratif", "Rekursif"], horizontal=True,
                           key="bench_algo")
    algorithms = {"Iteratif": ("iterative",), "Rekursif": ("recursive",),
                  "Iteratif & Rekursif": ("iterative", "recursive")}[algo_choice]
    T.section("2. Tentukan Input Size (n)")
    a, b = st.columns([3, 2])
    preset = a.multiselect("Ukuran standar", DEFAULT_SIZES, DEFAULT_SIZES)
    custom = b.text_input("Ukuran sendiri (pisahkan dengan koma)", placeholder="mis. 5, 15, 25, 2000")
    extra, bad = [], []
    for tok in custom.replace(";", ",").split(","):
        tok = tok.strip().replace(".", "")
        if not tok:
            continue
        (extra if tok.isdigit() and 1 <= int(tok) <= 1_000_000 else bad).append(tok)
    if bad:
        st.warning(f"Diabaikan (bukan bilangan bulat 1–1.000.000): {', '.join(bad)}")
    sizes = sorted(set(preset) | {int(x) for x in extra})
    st.caption("Input size yang akan diuji: " + (", ".join(f"{n:,}" for n in sizes) if sizes else "belum ada"))
    T.section("3. Pengaturan Pengujian")
    a, b, c, d = st.columns(4)
    capacity = a.number_input("Kapasitas W (tetap)", 1, 10_000, 100, 10)
    reps = b.number_input("Repetisi per ukuran", 1, 20, 3)
    rto = c.number_input("Timeout rekursif (detik)", 0.5, 300.0, 5.0, 0.5)
    seed = d.number_input("Seed sampling", 0, 10_000, 42)
    a, b, c = st.columns(3)
    rmax = a.number_input("Batas n rekursif (di atasnya SKIPPED)", 1, 40, 30)
    maxcells = b.number_input("Batas sel tabel DP (memori)", 100_000, 200_000_000, 15_000_000, 1_000_000)
    ito = c.number_input("Timeout iteratif (detik)", 1.0, 1200.0, 120.0, 10.0)
    st.caption(f"Instance tiap n diambil dari {len(df_products):,} produk pada dataset aktif "
               "(dengan pengembalian bila n > jumlah produk). Kedua algoritma menerima instance yang sama "
               "(dibuktikan dengan kolom hash). Profit dalam sen, berat dari pengaturan Product Management.")

    if st.button("🚀 Jalankan Benchmark", type="primary", disabled=not sizes):
        cfg = BenchmarkConfig(capacity=int(capacity), repetitions=int(reps), recursive_timeout=float(rto),
                              recursive_max_n=int(rmax), iterative_timeout=float(ito),
                              iterative_max_cells=int(maxcells), seed=int(seed))
        bar = st.progress(0.0, "Menyiapkan...")
        t0 = time.perf_counter()
        df = run_benchmark(df_products["display_weight"].tolist(), df_products["est_profit_cents"].tolist(),
                           sizes, cfg, progress=lambda p, msg: bar.progress(min(p, 1.0), f"Menjalankan {msg}"),
                           algorithms=algorithms)
        bar.empty()
        st.session_state.bench_df = df
        st.session_state.bench_meta = {"config": config_dict(cfg), "env": environment_info(),
                                       "total_s": time.perf_counter() - t0,
                                       "dataset": st.session_state.source_name}

    df = st.session_state.bench_df
    if df is None:
        st.info("Tekan **Jalankan Benchmark**. Semua angka berasal dari eksekusi nyata pada mesin Anda.")
        return
    meta = st.session_state.bench_meta
    T.section("Tabel Perbandingan Running Time: Iteratif vs Rekursif")
    st.dataframe(comparison_table(df), width="stretch", hide_index=True)
    st.caption("Running time = rata-rata dari beberapa repetisi. TIMEOUT = dihentikan karena melewati batas waktu; "
               "SKIPPED = tidak dijalankan karena input terlalu besar untuk algoritma tersebut.")
    T.section("Detail Hasil Benchmark")
    counts = df["status"].value_counts()
    c = st.columns(4)
    T.kpi(c[0], "COMPLETED", f"{counts.get('COMPLETED', 0)}", "eksekusi selesai", "green")
    T.kpi(c[1], "TIMEOUT", f"{counts.get('TIMEOUT', 0)}", f"rekursif > {meta['config']['recursive_timeout']:g}s")
    T.kpi(c[2], "SKIPPED", f"{counts.get('SKIPPED', 0)}", "tidak dijalankan (tidak dipaksakan)", "navy")
    match = df["optimal_match"].dropna()
    T.kpi(c[3], "Profit Sama", f"{int(match.sum())}/{len(match)}", "n dengan kedua algoritma selesai", "green")

    table = df.copy()
    table["Algoritma"] = table["algorithm"].map(LABEL)
    table["Rata-rata"] = table["avg_time_s"].map(fmt_time)
    table["Std"] = table["std_time_s"].map(fmt_time)
    table["Operasi"] = table["operations"].map(lambda x: "–" if pd.isna(x) else f"{int(x):,}")
    table["Profit (USD)"] = table["max_value"].map(lambda x: "–" if pd.isna(x) else f"{x / 100:,.2f}")
    table["Cocok"] = table["optimal_match"].map(lambda x: "–" if x is None or pd.isna(x) else ("✔" if x else "✘"))

    def color_status(v):
        return f"color: {T.STATUS_COLORS.get(v, T.NAVY)}; font-weight: 700"

    view = table[["n", "Algoritma", "status", "repetitions_done", "Rata-rata", "Std", "Operasi",
                  "Profit (USD)", "Cocok", "input_hash", "note"]].rename(
        columns={"status": "Status", "repetitions_done": "Repetisi", "input_hash": "Hash input", "note": "Catatan"})
    st.dataframe(view.style.map(color_status, subset=["Status"]), width="stretch", hide_index=True, height=460)
    d1, d2 = st.columns(2)
    d1.download_button("Unduh hasil benchmark (CSV)", df.to_csv(index=False).encode(), "stockwise_benchmark.csv",
                       "text/csv", width="stretch")
    d2.download_button("Unduh grafik untuk laporan (PNG, Matplotlib)", _report_png(df), "stockwise_benchmark.png",
                       "image/png", width="stretch")
    st.caption(f"Lingkungan: Python {meta['env']['python']} ({meta['env']['implementation']}) • "
               f"{meta['env']['system']} • {meta['env']['machine']} • timer {meta['env']['timer']} • "
               f"total durasi {meta['total_s']:.1f}s • dataset: {meta['dataset']}")

    T.section("Grafik Running Time")
    _charts(df)
