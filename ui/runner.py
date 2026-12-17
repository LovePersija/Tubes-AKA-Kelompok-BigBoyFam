"""Menjalankan algoritma pada input IDENTIK dan menyimpan hasilnya ke session state."""
from __future__ import annotations

import time

import pandas as pd
import streamlit as st

from stockwise_core import knapsack_dp, knapsack_recursive, verify_result
from stockwise_core.benchmark import instance_fingerprint
from stockwise_core.knapsack import AlgorithmTimeout

RECURSIVE_TIMEOUT_S = 20.0
RECURSIVE_MAX_N = 30          # di atas ini rekursif O(2^n) tidak dijalankan (tidak dipaksakan)
LABELS = {"iterative": "Iteratif", "recursive": "Rekursif", "both": "Iteratif & Rekursif"}


def build_instance(items: pd.DataFrame, capacity: int):
    weights = [int(x) for x in items["display_weight"]]
    values = [int(x) for x in items["est_profit_cents"]]
    return weights, values, int(capacity), instance_fingerprint(weights, values, capacity)


def run(mode: str, items: pd.DataFrame, capacity: int) -> dict | None:
    """mode: 'iterative' | 'recursive' | 'both'. Input (n produk, kapasitas W) identik untuk semua algoritma."""
    items = items.reset_index(drop=True)
    if mode in ("recursive", "both") and len(items) > RECURSIVE_MAX_N:
        st.error(f"Input size n = {len(items)} terlalu besar untuk algoritma rekursif O(2ⁿ) "
                 f"(maksimal {RECURSIVE_MAX_N}). Kecilkan n atau pilih Iteratif.")
        return None
    weights, values, W, fp = build_instance(items, capacity)
    out = {"mode": mode, "items": items, "fingerprint": fp, "capacity": W,
           "margin_pct": st.session_state.margin_pct, "iterative": None, "recursive": None, "errors": {}}
    if mode in ("iterative", "both"):
        out["iterative"] = knapsack_dp(list(weights), list(values), W)
    if mode in ("recursive", "both"):
        try:
            out["recursive"] = knapsack_recursive(list(weights), list(values), W,
                                                  deadline=time.perf_counter() + RECURSIVE_TIMEOUT_S)
        except AlgorithmTimeout as exc:
            out["errors"]["recursive"] = f"TIMEOUT: {exc}"
    out["violations"] = {k: verify_result(out[k], weights, values)
                         for k in ("iterative", "recursive") if out[k] is not None}
    primary = out["iterative"] or out["recursive"]
    if primary is None:
        st.error(f"Algoritma rekursif melewati batas waktu {RECURSIVE_TIMEOUT_S:g}s (TIMEOUT). Kecilkan input size n.")
        return None
    out["primary"] = primary
    out["label"] = LABELS[mode]
    st.session_state.last_run = out
    return out


def runtime_table(run: dict) -> pd.DataFrame:
    """Tabel perbandingan running time untuk satu eksekusi."""
    from ui.state import fmt_money, fmt_time
    rows = []
    for key, name, method, tc, sc in (("iterative", "Iteratif", "DP Bottom-Up", "O(n·W)", "O(n·W)"),
                                      ("recursive", "Rekursif", "Brute Force", "O(2ⁿ)", "O(n)")):
        res = run[key]
        chosen = run["mode"] in (key, "both")
        if not chosen:
            continue
        rows.append({
            "Algoritma": name, "Metode": method, "Input size (n)": len(run["items"]), "Kapasitas (W)": run["capacity"],
            "Status": "COMPLETED" if res else "TIMEOUT",
            "Running time": fmt_time(res.elapsed) if res else f"> {RECURSIVE_TIMEOUT_S:g} s",
            "Operasi": f"{res.operations:,}" if res else "–",
            "Profit maksimum": fmt_money(res.max_value / 100) if res else "–",
            "Kompleksitas waktu": tc, "Kompleksitas ruang": sc,
        })
    return pd.DataFrame(rows)
