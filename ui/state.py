"""Session state bersama untuk semua halaman."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from stockwise_core import data as D

DEFAULTS = {
    "source_name": None,
    "raw_df": None,             # data ternormalisasi (sebelum cleaning)
    "clean_df": None,           # data setelah cleaning
    "clean_log": None,
    "weight_method": "hash",
    "uniform_weight": 3,
    "weight_overrides": {},     # asin -> berat yang diinput manual
    "margin_pct": 25.0,
    "capacity": 100,
    "pool_categories": [],
    "pool_size": 20,
    "algo_choice": "Iteratif & Rekursif",
    "pool_rule": "Estimasi profit tertinggi",
    "recursive_limit": 20,
    "last_run": None,           # dict hasil optimasi terakhir
    "bench_df": None,
    "bench_meta": None,
    "validation_df": None,
}

POOL_RULES = ["Estimasi profit tertinggi", "Rasio profit/berat tertinggi", "Urutan dataset"]


def init_state():
    for k, v in DEFAULTS.items():
        if k not in st.session_state:
            st.session_state[k] = v.copy() if isinstance(v, (dict, list)) else v
    if st.session_state.raw_df is None:
        df, name = _cached_default()
        load_dataframe(df.copy(), name)


@st.cache_data(show_spinner="Memuat Amazon Products Dataset 2023...")
def _cached_default():
    return D.load_default()


def load_dataframe(normalized: pd.DataFrame, name: str):
    st.session_state.raw_df = normalized
    st.session_state.source_name = name
    cleaned, log = D.clean(normalized)
    st.session_state.clean_df = cleaned
    st.session_state.clean_log = log
    st.session_state.weight_overrides = {}
    st.session_state.last_run = None
    st.session_state.pool_categories = []


def working_df() -> pd.DataFrame:
    """Data bersih + berat display + estimasi profit sesuai pengaturan saat ini."""
    df = D.apply_weights(st.session_state.clean_df, st.session_state.weight_method,
                         st.session_state.uniform_weight)
    ov = st.session_state.weight_overrides
    if ov:
        mask = df["asin"].isin(ov.keys())
        df.loc[mask, "display_weight"] = df.loc[mask, "asin"].map(ov).astype("int64")
        df.loc[mask, "weight_source"] = "input manual"
    return D.add_profit(df, st.session_state.margin_pct)


def candidate_pool(df: pd.DataFrame | None = None) -> pd.DataFrame:
    """Kandidat produk yang dimasukkan ke knapsack (sama untuk kedua algoritma)."""
    df = working_df() if df is None else df
    cats = st.session_state.pool_categories
    if cats:
        df = df[df["category"].isin(cats)]
    rule = st.session_state.pool_rule
    if rule == POOL_RULES[0]:
        df = df.sort_values(["est_profit_cents", "asin"], ascending=[False, True])
    elif rule == POOL_RULES[1]:
        df = df.assign(_r=df["est_profit_cents"] / df["display_weight"]).sort_values(
            ["_r", "asin"], ascending=[False, True]).drop(columns="_r")
    return df.head(int(st.session_state.pool_size)).reset_index(drop=True)


def fmt_money(x) -> str:
    return "–" if x is None or pd.isna(x) else f"${x:,.2f}"


def fmt_time(s) -> str:
    if s is None or pd.isna(s):
        return "–"
    if s < 1e-3:
        return f"{s * 1e6:,.1f} µs"
    if s < 1:
        return f"{s * 1e3:,.2f} ms"
    return f"{s:,.3f} s"
