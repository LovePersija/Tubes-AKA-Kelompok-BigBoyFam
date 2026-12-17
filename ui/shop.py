"""Komponen tampilan bergaya e-commerce (kartu produk, kategori, banner, keranjang etalase)."""
from __future__ import annotations

import html
import re

import pandas as pd
import streamlit as st

IC = {
    "plug": '<path d="M9 2v6M15 2v6M6 8h12v4a6 6 0 0 1-12 0zM12 18v4"/>',
    "head": '<path d="M3 14v-2a9 9 0 0 1 18 0v2"/><rect x="3" y="14" width="5" height="7" rx="2"/><rect x="16" y="14" width="5" height="7" rx="2"/>',
    "pot": '<path d="M4 10h16v6a4 4 0 0 1-4 4H8a4 4 0 0 1-4-4zM2 10h2M20 10h2M9 6c0-2 2-2 2-4M14 6c0-2 2-2 2-4"/>',
    "box": '<path d="M3 7l9-4 9 4v10l-9 4-9-4zM3 7l9 4 9-4M12 11v10"/>',
    "spark": '<path d="M12 3l2 6 6 2-6 2-2 6-2-6-6-2 6-2zM19 3v4M17 5h4"/>',
    "puzzle": '<path d="M4 8h4a2 2 0 1 1 4 0h4v4a2 2 0 1 1 0 4v4H4v-4a2 2 0 1 0 0-4z"/>',
    "dumb": '<path d="M6 7v10M18 7v10M3 9v6M21 9v6M6 12h12"/>',
    "pen": '<path d="M4 20l4-1 11-11-3-3L5 16zM14 6l3 3"/>',
    "laptop": '<rect x="4" y="5" width="16" height="11" rx="1"/><path d="M2 19h20"/>',
    "house": '<path d="M3 11l9-7 9 7v9H3zM9 20v-6h6v6"/>',
    "paw": '<circle cx="6" cy="10" r="2"/><circle cx="10" cy="6" r="2"/><circle cx="14" cy="6" r="2"/><circle cx="18" cy="10" r="2"/><path d="M8 17c0-3 2-5 4-5s4 2 4 5-2 3-4 3-4 0-4-3z"/>',
    "cross": '<path d="M9 3h6v6h6v6h-6v6H9v-6H3V9h6z"/>',
    "bag": '<path d="M5 8h14l-1 13H6zM9 8V6a3 3 0 0 1 6 0v2"/>',
    "shirt": '<path d="M8 3l-5 3 2 5 3-1v11h8V10l3 1 2-5-5-3a4 4 0 0 1-8 0z"/>',
    "pad": '<rect x="2" y="7" width="20" height="11" rx="5"/><path d="M7 11v3M5.5 12.5h3M15 12h.01M18 13h.01"/>',
    "wrench": '<path d="M14 6a4 4 0 0 0 5 5l-9 9a2 2 0 0 1-3-3l9-9a4 4 0 0 0-2-2z"/>',
    "gift": '<rect x="3" y="8" width="18" height="5"/><path d="M5 13v8h14v-8M12 8v13M12 8C10 4 7 4 7 6s3 2 5 2c2 0 5 0 5-2s-3-2-5 2"/>',
}
RULES = [(r"video game|console|playstation|xbox|nintendo|wii|games & acc|legacy", "pad"),
         (r"clothing|shoe|watch|uniform|accessories$|umbrella|maternity", "shirt"),
         (r"industrial|commercial|fastener|abrasive|hydraulic|welding|measur|electrical|building|plumbing|pump|filtration|janitorial|lab &|dental|packaging|fixture|manufactur|vehicle|oils|rv parts|security|safety|door|material", "wrench"),
         (r"party|gift|seasonal|scrapbook|needlework|wall art", "gift"),
         (r"luggage|travel|suitcase|backpack|bag", "bag"), (r"electron|cable|charger|plug|power|battery", "plug"),
         (r"headphone|earbud|audio|speaker|music|instrument", "head"), (r"kitchen|dining|cook|bakeware|coffee", "pot"),
         (r"storage|organiz|furniture|bedding|bath|decor", "box"), (r"beauty|personal|makeup|skin|hair|fragrance|jewel", "spark"),
         (r"toy|game|puzzle|doll|baby|kid|girl|boy", "puzzle"), (r"sport|fitness|outdoor|exercise|cycling|golf|fishing|camping", "dumb"),
         (r"office|school|station|craft|sewing|paint|beading|knitting|printmaking|fabric", "pen"),
         (r"computer|tablet|laptop|camera|phone|video|television|wearable|gps", "laptop"),
         (r"smart home|home|garden|lawn|light|tool|hardware|appliance|heating|cooling|automotive|car|motorcycle", "house"),
         (r"pet|dog|cat|fish|bird|reptile", "paw"), (r"health|household|medical|vitamin|wellness|care", "cross")]
PAL = [("#E0F7FC", "#0077B6"), ("#E8EEF8", "#1E4B7A"), ("#E6FAF3", "#0E8A5F"), ("#FFF4E5", "#B45309"),
       ("#F3ECFF", "#6941C6"), ("#FDECEF", "#B42318")]

CSS = """
<style>
.sw-top{background:#0B1F3A;color:#fff;border-radius:14px;padding:12px 18px;display:flex;align-items:center;gap:16px;margin-bottom:16px}
.sw-top .lg{font-weight:800;font-size:20px;letter-spacing:.1em;white-space:nowrap}.sw-top .lg span{color:#00B4D8}
.sw-top .sb{flex:1;background:#fff;color:#5B6B82;border-radius:10px;padding:9px 14px;font-size:14px}
.sw-top .ct{position:relative;border:1px solid rgba(255,255,255,.25);border-radius:10px;padding:8px 14px;font-weight:700;white-space:nowrap}
.sw-top .ct i{position:absolute;top:-8px;right:-8px;background:#00B4D8;font-style:normal;font-size:11px;border-radius:99px;min-width:20px;height:20px;display:grid;place-items:center;padding:0 5px}
.sw-banner{background:linear-gradient(110deg,#0B1F3A 0%,#1E4B7A 60%,#00B4D8 130%);color:#fff;border-radius:18px;padding:26px 28px;display:grid;grid-template-columns:1.3fr 1fr;gap:20px;align-items:center;margin-bottom:8px}
.sw-banner h1{color:#fff;font-size:34px;line-height:1.1;margin:0;padding:0}.sw-banner p{color:#d6e6f5;margin:8px 0 0}
.sw-shelf{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;background:rgba(255,255,255,.08);border-radius:14px;padding:12px;border:1px solid rgba(255,255,255,.15)}
.sw-shelf span{aspect-ratio:1;border-radius:10px;display:grid;place-items:center;background:rgba(255,255,255,.1);color:rgba(255,255,255,.35)}
.sw-shelf svg{width:55%;height:55%}
.sw-cats{display:flex;gap:10px;overflow-x:auto;padding-bottom:6px}
.sw-cat{flex:none;width:122px;background:#fff;border:1px solid #E3EAF3;border-radius:14px;padding:12px 8px;text-align:center;font-size:12.5px;font-weight:600;color:#0B1F3A}
.sw-cat .th{width:48px;height:48px;margin:0 auto 8px;border-radius:12px;display:grid;place-items:center}.sw-cat .th svg{width:26px;height:26px}
.sw-cat small{display:block;color:#5B6B82;font-weight:500}
.sw-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(190px,1fr));gap:14px}
.sw-pc{background:#fff;border:1px solid #E3EAF3;border-radius:14px;overflow:hidden;display:flex;flex-direction:column}
.sw-pc.sel{border-color:#00B4D8;box-shadow:0 0 0 2px #00B4D8}
.sw-pc .img{aspect-ratio:4/3;display:grid;place-items:center;position:relative}.sw-pc .img svg{width:40%;height:40%}
.sw-pc .tg{position:absolute;top:8px;left:8px}.sw-pc .in{position:absolute;top:8px;right:8px}
.sw-pc .bd{padding:10px 12px 12px;display:flex;flex-direction:column;gap:3px;flex:1;color:#0B1F3A}
.sw-pc .cat{color:#5B6B82;font-size:12px}
.sw-pc .t{font-size:14px;font-weight:600;line-height:1.3;min-height:2.6em}
.sw-pc .p{font-size:18px;font-weight:800}.sw-pc .lp{color:#5B6B82;text-decoration:line-through;font-size:12.5px;margin-left:6px}.sw-pc .ds{color:#E5484D;font-size:12.5px;font-weight:700;margin-left:4px}
.sw-pc .r{font-size:12.5px;color:#5B6B82}.sw-pc .r b{color:#F5A524}
.sw-pc .ft{display:flex;justify-content:space-between;margin-top:auto;padding-top:8px;border-top:1px dashed #E3EAF3;font-size:12.5px}
.sw-pc .pf{color:#12B76A;font-weight:700}
.sw-tag{display:inline-block;padding:2px 9px;border-radius:99px;font-size:11.5px;font-weight:700}
.sw-tag.best{background:#FEF0C7;color:#93370D}.sw-tag.cy{background:#D7F5FC;color:#035E73}
.sw-cart{background:#fff;border:1px solid #E3EAF3;border-radius:16px;overflow:hidden;color:#0B1F3A}
.sw-cart .hd{background:#0B1F3A;color:#fff;padding:14px 16px;display:flex;justify-content:space-between;align-items:center}
.sw-cart .its{max-height:420px;overflow:auto}
.sw-ci{display:flex;gap:10px;padding:10px 14px;border-bottom:1px solid #E3EAF3;align-items:center}
.sw-ci .th{width:44px;height:44px;border-radius:10px;display:grid;place-items:center;flex:none}.sw-ci .th svg{width:24px;height:24px}
.sw-ci .nm{font-size:13.5px;font-weight:600;line-height:1.3}.sw-ci small{color:#5B6B82}.sw-ci .pr{margin-left:auto;text-align:right;white-space:nowrap;font-size:13px}
.sw-sum{padding:14px 16px;display:grid;gap:6px;font-size:14px}.sw-sum>div{display:flex;justify-content:space-between}
.sw-sum .tot{font-size:18px;font-weight:800;border-top:1px solid #E3EAF3;padding-top:8px}
.sw-capbar{height:12px;background:#E3EAF3;border-radius:99px;overflow:hidden}.sw-capbar i{display:block;height:100%;background:linear-gradient(90deg,#00B4D8,#1E4B7A)}
.sw-empty{padding:28px 18px;text-align:center;color:#5B6B82}
@media(max-width:900px){.sw-banner{grid-template-columns:1fr}.sw-shelf{display:none}.sw-top .sb{display:none}.sw-grid{grid-template-columns:repeat(2,minmax(0,1fr))}}
</style>
"""

e = html.escape


def _hash(s: str) -> int:
    h = 0
    for c in str(s):
        h = (h * 31 + ord(c)) & 0xFFFFFFFF
    return h


def look(category) -> tuple[str, str]:
    cat = "" if category is None or (isinstance(category, float) and pd.isna(category)) else str(category)
    key = next((k for pat, k in RULES if re.search(pat, cat, re.I)), "bag")
    bg, fg = PAL[_hash(cat) % len(PAL)]
    svg = (f'<svg viewBox="0 0 24 24" fill="none" stroke="{fg}" stroke-width="1.6" '
           f'stroke-linecap="round" stroke-linejoin="round">{IC[key]}</svg>')
    return svg, bg


def inject():
    st.markdown(CSS, unsafe_allow_html=True)


def topbar(cart_count: int):
    st.markdown(
        f'<div class="sw-top"><div class="lg">STOCK<span>WISE</span></div>'
        f'<div class="sb">Seller Center • Smart Display Optimizer</div>'
        f'<div class="ct">Etalase<i>{cart_count}</i></div></div>', unsafe_allow_html=True)


def banner(title: str, text: str, shelf_items: list, fill_ratio: float):
    fill = round(max(0.0, min(fill_ratio, 1.0)) * 8)
    slots = []
    empty = f'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6">{IC["bag"]}</svg>'
    for k in range(8):
        if k < fill and shelf_items:
            svg, bg = look(shelf_items[k % len(shelf_items)])
            slots.append(f'<span style="background:{bg}">{svg}</span>')
        else:
            slots.append(f"<span>{empty}</span>")
    st.markdown(f'<div class="sw-banner"><div><h1>{e(title)}</h1><p>{e(text)}</p></div>'
                f'<div class="sw-shelf">{"".join(slots)}</div></div>', unsafe_allow_html=True)


def category_tiles(counts: pd.Series):
    tiles = []
    for cat, n in counts.items():
        svg, bg = look(cat)
        tiles.append(f'<div class="sw-cat"><div class="th" style="background:{bg}">{svg}</div>{e(str(cat))}<small>{n} produk</small></div>')
    st.markdown(f'<div class="sw-cats">{"".join(tiles)}</div>', unsafe_allow_html=True)


def _num(x, default=0.0):
    return default if x is None or pd.isna(x) else float(x)


def card(r, in_shelf: bool) -> str:
    svg, bg = look(r.get("category"))
    price, lp = _num(r.get("price")), _num(r.get("list_price"), float("nan"))
    disc = round((1 - price / lp) * 100) if lp == lp and lp > price > 0 else 0
    stars = _num(r.get("stars"))
    reviews = int(_num(r.get("reviews")))
    bought = int(_num(r.get("bought_last_month")))
    best = '<span class="sw-tag best tg">Best Seller</span>' if bool(r.get("is_best_seller")) else ""
    inn = '<span class="sw-tag cy in">Di etalase</span>' if in_shelf else ""
    price_html = f'<span class="p">${price:,.2f}</span>' + (f'<span class="lp">${lp:,.2f}</span><span class="ds">-{disc}%</span>' if disc else "")
    rating = f"<b>★</b> {stars:.1f}" if stars else "Belum ada rating"
    sold = f" · {bought:,}+ terjual/bln" if bought else ""
    return (f'<div class="sw-pc {"sel" if in_shelf else ""}"><div class="img" style="background:{bg}">{svg}{best}{inn}</div>'
            f'<div class="bd"><span class="cat">{e(str(r.get("category")))}</span><div class="t">{e(str(r.get("title")))}</div>'
            f'<div>{price_html}</div><div class="r">{rating} · {reviews:,} ulasan{sold}</div>'
            f'<div class="ft"><span>Profit <span class="pf">${_num(r.get("est_profit")):,.2f}</span></span>'
            f'<span>Berat <b>{int(r.get("display_weight"))}</b> unit</span></div></div></div>')


def product_grid(df: pd.DataFrame, shelf: set):
    if df.empty:
        st.markdown('<div class="sw-empty">Produk tidak ditemukan. Coba kata kunci atau filter lain.</div>', unsafe_allow_html=True)
        return
    cards = "".join(card(r, r["asin"] in shelf) for r in df.to_dict("records"))
    st.markdown(f'<div class="sw-grid">{cards}</div>', unsafe_allow_html=True)


def cart(run: dict | None, capacity: int, margin_pct: float):
    if not run:
        st.markdown(f'<div class="sw-cart"><div class="hd"><b>Etalase display</b><span>0 / {capacity} unit</span></div>'
                    '<div class="sw-empty">Etalase masih kosong.<br>Pilih algoritma dan input size, lalu tekan '
                    '<b>Jalankan</b> untuk mengisinya otomatis.</div></div>', unsafe_allow_html=True)
        return
    r, items = run["primary"], run["items"]
    sel = items.iloc[r.selected].sort_values("est_profit_cents", ascending=False)
    rows = []
    for x in sel.to_dict("records"):
        svg, bg = look(x["category"])
        rows.append(f'<div class="sw-ci"><div class="th" style="background:{bg}">{svg}</div><div><div class="nm">{e(str(x["title"]))}</div>'
                    f'<small>{e(str(x["category"]))} · {int(x["display_weight"])} unit</small></div>'
                    f'<div class="pr"><b>${x["est_profit"]:,.2f}</b><br><small>${x["price"]:,.2f}</small></div></div>')
    pct = r.utilization * 100
    st.markdown(
        f'<div class="sw-cart"><div class="hd"><b>Etalase display</b><span class="sw-tag cy">{e(run["label"])}</span></div>'
        f'<div class="its">{"".join(rows) or "<div class=sw-empty>Tidak ada produk yang muat.</div>"}</div>'
        f'<div class="sw-sum"><div><span>Produk terpilih</span><b>{len(r.selected)} dari {r.n_items}</b></div>'
        f'<div><span>Total berat</span><b>{r.total_weight} unit</b></div>'
        f'<div><span>Kapasitas tersisa</span><b>{r.remaining_capacity} unit</b></div>'
        f'<div class="sw-capbar"><i style="width:{min(pct, 100):.1f}%"></i></div>'
        f'<div><span>Utilisasi kapasitas</span><b>{pct:.1f}%</b></div>'
        f'<div class="tot"><span>Total estimasi profit</span><span style="color:#12B76A">${r.max_value / 100:,.2f}</span></div>'
        f'<small style="color:#5B6B82">Margin {run["margin_pct"]:g}% × harga. Bukan keuntungan aktual.</small></div></div>',
        unsafe_allow_html=True)


def shelf_asins(run: dict | None) -> set:
    if not run:
        return set()
    return set(run["items"].iloc[run["primary"].selected]["asin"])
