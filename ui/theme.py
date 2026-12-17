"""Tema visual StockWise: Navy Blue, White, Cyan."""
import html

import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

NAVY = "#0B1F3A"
NAVY_2 = "#13315C"
NAVY_3 = "#1E4B7A"
CYAN = "#00B4D8"
CYAN_LIGHT = "#90E0EF"
WHITE = "#FFFFFF"
BG_SOFT = "#F3F7FB"
MUTED = "#5B6B82"
GREEN = "#12B76A"
AMBER = "#F79009"
RED = "#E5484D"

ALGO_COLORS = {"iterative": CYAN, "recursive": NAVY_3,
               "Iteratif": CYAN, "Rekursif": NAVY_3}
STATUS_COLORS = {"COMPLETED": GREEN, "TIMEOUT": AMBER, "SKIPPED": "#98A2B3"}

CSS = f"""
<style>
.block-container {{ padding-top: 1.6rem; padding-bottom: 3rem; max-width: 1400px; }}
[data-testid="stSidebar"] {{ background: linear-gradient(180deg, {NAVY} 0%, {NAVY_2} 100%); }}
[data-testid="stSidebar"] * {{ color: {WHITE} !important; }}
[data-testid="stSidebar"] [role="radiogroup"] label {{
    padding: .55rem .75rem; border-radius: 10px; margin-bottom: 4px; width: 100%;
    transition: background .15s ease; }}
[data-testid="stSidebar"] [role="radiogroup"] label:hover {{ background: rgba(0,180,216,.18); }}
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {{
    background: rgba(0,180,216,.28); border-left: 3px solid {CYAN}; }}
.sw-brand {{ padding: .4rem 0 1.1rem 0; border-bottom: 1px solid rgba(255,255,255,.12); margin-bottom: 1rem; }}
.sw-brand .logo {{ font-size: 1.55rem; font-weight: 800; letter-spacing: .14em; }}
.sw-brand .logo span {{ color: {CYAN} !important; }}
.sw-brand .sub {{ font-size: .8rem; opacity: .75; letter-spacing: .05em; }}
.sw-header {{ background: linear-gradient(120deg, {NAVY} 0%, {NAVY_3} 70%, {CYAN} 140%);
    color: {WHITE}; border-radius: 16px; padding: 1.3rem 1.6rem; margin-bottom: 1.3rem; }}
.sw-header h1 {{ color: {WHITE}; font-size: 1.65rem; margin: 0; padding: 0; }}
.sw-header p {{ color: #D6E6F5; margin: .3rem 0 0 0; font-size: .95rem; }}
.sw-kpi {{ background: {WHITE}; border: 1px solid #E3EAF3; border-radius: 14px;
    padding: 1rem 1.1rem; box-shadow: 0 2px 10px rgba(11,31,58,.06);
    border-top: 4px solid {CYAN}; height: 100%; }}
.sw-kpi .label {{ color: {MUTED}; font-size: .78rem; text-transform: uppercase; letter-spacing: .06em; font-weight: 600; }}
.sw-kpi .value {{ color: {NAVY}; font-size: 1.6rem; font-weight: 800; margin-top: .25rem; line-height: 1.2; word-break: break-word; }}
.sw-kpi .hint {{ color: {MUTED}; font-size: .78rem; margin-top: .2rem; }}
.sw-kpi.navy {{ border-top-color: {NAVY_3}; }}
.sw-kpi.green {{ border-top-color: {GREEN}; }}
.sw-badge {{ display: inline-block; padding: .2rem .6rem; border-radius: 999px; font-size: .78rem; font-weight: 700; }}
.sw-badge.ok {{ background: #D1FADF; color: #05603A; }}
.sw-badge.warn {{ background: #FEF0C7; color: #93370D; }}
.sw-badge.fail {{ background: #FEE4E2; color: #912018; }}
.sw-card {{ background: {BG_SOFT}; border: 1px solid #E3EAF3; border-radius: 14px; padding: 1rem 1.2rem; }}
.sw-section {{ color: {NAVY}; font-weight: 800; font-size: 1.15rem; margin: 1.2rem 0 .5rem 0;
    border-left: 4px solid {CYAN}; padding-left: .6rem; }}
div.stButton > button[kind="primary"] {{ background: {NAVY}; border-color: {NAVY}; }}
div.stButton > button[kind="primary"]:hover {{ background: {CYAN}; border-color: {CYAN}; }}
@media (max-width: 900px) {{ .sw-kpi .value {{ font-size: 1.25rem; }} .sw-header h1 {{ font-size: 1.3rem; }} }}
</style>
"""


def inject_css():
    st.markdown(CSS, unsafe_allow_html=True)
    tmpl = go.layout.Template(pio.templates["plotly_white"])
    tmpl.layout.colorway = [CYAN, NAVY_3, "#48CAE4", NAVY, CYAN_LIGHT, "#0077B6", "#023E8A", "#ADE8F4"]
    tmpl.layout.font = dict(family="Inter, Segoe UI, sans-serif", color=NAVY)
    tmpl.layout.title.font = dict(size=15, color=NAVY)
    pio.templates["stockwise"] = tmpl
    pio.templates.default = "stockwise"


def header(title: str, subtitle: str = ""):
    st.markdown(f'<div class="sw-header"><h1>{html.escape(title)}</h1>'
                f'<p>{html.escape(subtitle)}</p></div>', unsafe_allow_html=True)


def section(title: str):
    st.markdown(f'<div class="sw-section">{html.escape(title)}</div>', unsafe_allow_html=True)


def kpi(col, label: str, value: str, hint: str = "", variant: str = ""):
    col.markdown(
        f'<div class="sw-kpi {variant}"><div class="label">{html.escape(label)}</div>'
        f'<div class="value">{html.escape(value)}</div>'
        f'<div class="hint">{html.escape(hint)}</div></div>',
        unsafe_allow_html=True,
    )


def badge(text: str, kind: str = "ok") -> str:
    return f'<span class="sw-badge {kind}">{html.escape(text)}</span>'


def style_fig(fig, height=380):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=50, b=10),
                      legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1))
    return fig
