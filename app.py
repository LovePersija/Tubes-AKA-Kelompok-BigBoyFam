"""
STOCKWISE – Smart Display Optimizer
Tugas Besar Analisis Kompleksitas Algoritma • Domain: E-Commerce & Retail

Jalankan:  streamlit run app.py
"""
import streamlit as st

st.set_page_config(page_title="StockWise – Smart Display Optimizer", page_icon="📦", layout="wide",
                   initial_sidebar_state="expanded")

from ui import shop, theme  # noqa: E402
from ui.state import init_state  # noqa: E402
from ui.views import benchmarking, comparison, dashboard, optimization, products  # noqa: E402

PAGES = {
    "🏠  Beranda · Dashboard Overview": dashboard,
    "🛍️  Katalog · Product Management": products,
    "🧺  Optimasi Etalase": optimization,
    "⚖️  Algorithm Comparison": comparison,
    "⏱️  Uji Running Time · Benchmarking": benchmarking,
}


def main():
    theme.inject_css()
    shop.inject()
    init_state()
    with st.sidebar:
        st.markdown('<div class="sw-brand"><div class="logo">STOCK<span>WISE</span></div>'
                    '<div class="sub">Smart Display Optimizer</div></div>', unsafe_allow_html=True)
        page = st.radio("Navigasi", list(PAGES), label_visibility="collapsed", key="nav")
        st.markdown("---")
        st.caption(f"Dataset: {st.session_state.source_name}")
        st.caption(f"Kapasitas: {st.session_state.capacity} unit • Margin: {st.session_state.margin_pct:g}%")
        st.caption("Seller Center • Tugas Besar Analisis Kompleksitas Algoritma — E-Commerce & Retail")
    shop.topbar(len(shop.shelf_asins(st.session_state.last_run)))
    PAGES[page].render()


main()
