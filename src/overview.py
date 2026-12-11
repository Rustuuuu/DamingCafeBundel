"""Komponen halaman Overview: ringkasan lengkap data, grafik, ringkasan FP-Growth, dan metodologi."""
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.theme import PALETTE, COLORWAY, style_fig


# ----------------------------------------------------------------------------
# Turunan data
# ----------------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def estimate_menu_prices(df_items: pd.DataFrame) -> dict:
    """Perkirakan harga satuan tiap menu dari total harga transaksi (non-negative least squares)."""
    from scipy.optimize import nnls

    if df_items.empty:
        return {}
    qty = df_items.groupby(["Nomor", "Menu"])["Qty"].sum().unstack(fill_value=0)
    total = df_items.groupby("Nomor")["Total Harga Transaksi"].first().reindex(qty.index)
    sol, _ = nnls(qty.values.astype(float), total.values.astype(float))
    return {m: float(np.round(p / 500.0) * 500.0) for m, p in zip(qty.columns, sol)}


@st.cache_data(show_spinner=False)
def menu_category_map(df_clean: pd.DataFrame, df_items: pd.DataFrame) -> dict:
    """Petakan menu -> kategori dengan eliminasi dari transaksi yang kategorinya sudah pasti."""
    tx_menus = df_items.groupby("Nomor")["Menu"].apply(set).to_dict()
    tx_cats = {n: set(c) for n, c in zip(df_clean["Nomor"], df_clean["Kategori List"])}
    mapping: dict = {}
    changed = True
    while changed:
        changed = False
        for n, menus in tx_menus.items():
            cats = tx_cats.get(n, set())
            if not cats:
                continue
            unresolved = [m for m in menus if m not in mapping]
            if not unresolved:
                continue
            known = {mapping[m] for m in menus if m in mapping}
            remaining = cats - known
            if len(unresolved) == 1 and len(remaining) == 1:
                mapping[unresolved[0]] = next(iter(remaining))
                changed = True
            elif len(cats) == 1:
                for m in unresolved:
                    mapping[m] = next(iter(cats))
                changed = True
    return mapping


def package_label(items, cat_map) -> str:
    cats = {cat_map.get(i, "") for i in items}
    text = " ".join(cats).lower()
    if any(k in text for k in ["makanan", "berat", "nasi"]):
        return "Paket Kenyang"
    if any(k in text for k in ["coffee", "kopi"]) and any(k in text for k in ["snack", "camilan"]):
        return "Paket Teman Santai"
    if any(k in text for k in ["coffee", "kopi"]):
        return "Paket Ngopi"
    return "Paket Hemat"


def bundle_candidates(bundle_all: pd.DataFrame, df_items: pd.DataFrame, n_tx: int) -> pd.DataFrame:
    """Gabungkan antecedent+consequent menjadi satu paket unik, urut skor."""
    if bundle_all is None or bundle_all.empty:
        return pd.DataFrame()
    rows, seen = [], set()
    for _, r in bundle_all.sort_values("bundle_score", ascending=False).iterrows():
        items = frozenset(r["antecedents"]) | frozenset(r["consequents"])
        if items in seen:
            continue
        seen.add(items)
        rows.append({**r.to_dict(), "items": sorted(items), "n_tx": int(round(r["support"] * n_tx))})
    return pd.DataFrame(rows)


def priority_label(score: float, max_score: float) -> str:
    ratio = score / max_score if max_score else 0
    if ratio >= 0.75:
        return "PRIORITAS TINGGI"
    if ratio >= 0.5:
        return "PRIORITAS SEDANG"
    return "PRIORITAS RENDAH"


def rp(x: float) -> str:
    return "Rp" + f"{x:,.0f}".replace(",", ".")


# ----------------------------------------------------------------------------
# Grafik
# ----------------------------------------------------------------------------
def chart_tx_per_day(df_filtered: pd.DataFrame):
    daily = df_filtered.groupby("Tanggal").size().rename("Transaksi harian").reset_index().sort_values("Tanggal")
    daily["Rata-rata 7 hari"] = daily["Transaksi harian"].rolling(7, min_periods=1).mean()
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=daily["Tanggal"], y=daily["Transaksi harian"], name="Transaksi harian",
                             mode="lines", line=dict(color=PALETTE["bright_blue"], width=2),
                             fill="tozeroy", fillcolor="rgba(37,99,235,.15)"))
    fig.add_trace(go.Scatter(x=daily["Tanggal"], y=daily["Rata-rata 7 hari"], name="Rata-rata 7 hari",
                             mode="lines", line=dict(color=PALETTE["orange"], width=3)))
    fig.update_layout(title="Jumlah transaksi per hari")
    return style_fig(fig, 380)


def chart_category_donut(df_items: pd.DataFrame, cat_map: dict):
    d = df_items.copy()
    d["Kategori"] = d["Menu"].map(cat_map).fillna("Lainnya")
    agg = d.groupby("Kategori", as_index=False)["Qty"].sum().sort_values("Qty", ascending=False)
    fig = px.pie(agg, names="Kategori", values="Qty", hole=0.5, color_discrete_sequence=COLORWAY + ["#A78BFA", "#4F46E5"])
    fig.update_traces(textinfo="percent", sort=False)
    fig.update_layout(title="Komposisi kuantitas per kategori", legend=dict(orientation="h", y=-0.05))
    return style_fig(fig, 380)


def chart_top_menu(df_items: pd.DataFrame, top_n: int = 10):
    top = (df_items.groupby("Menu")["Nomor"].nunique().sort_values(ascending=False).head(top_n)
           .rename("Transaksi").reset_index().sort_values("Transaksi"))
    fig = px.bar(top, x="Transaksi", y="Menu", orientation="h", color="Transaksi",
                 color_continuous_scale=[PALETTE["turquoise"], PALETTE["bright_blue"], PALETTE["purple"], PALETTE["orange"]])
    fig.update_layout(title=f"{top_n} menu paling sering dibeli", coloraxis_showscale=False)
    return style_fig(fig, 400, legend=False)


def chart_basket_size(df_filtered: pd.DataFrame):
    size = df_filtered["Jumlah Menu Unik"].value_counts().sort_index().rename_axis("Menu berbeda per transaksi").reset_index(name="Transaksi")
    fig = px.bar(size, x="Menu berbeda per transaksi", y="Transaksi", text="Transaksi",
                 color_discrete_sequence=[PALETTE["teal"]])
    fig.update_traces(textposition="outside")
    fig.update_xaxes(type="category")
    fig.update_layout(title="Ukuran keranjang belanja")
    return style_fig(fig, 400, legend=False)


# ----------------------------------------------------------------------------
# HTML
# ----------------------------------------------------------------------------
METHOD_STEPS = [
    ("Data Understanding &amp; Preprocessing", "Validasi {n} transaksi, tipe data, duplikat, nilai kosong."),
    ("Parsing Menu &amp; Kuantitas", "Kolom 'Nama Menu &amp; Jumlah' dipecah menjadi menu + qty."),
    ("Transaction-Item Matrix", "Nomor = ID transaksi, setiap menu = item (boolean)."),
    ("FP-Growth", "Frequent itemsets berdasarkan minimum support."),
    ("Association Rules", "Support, confidence, lift, conviction."),
    ("Rekomendasi Bundling", "Skor &amp; strategi promosi dari aturan terbaik."),
]


def methodology_html(n_tx: int) -> str:
    cells = "".join(
        f'<div class="step"><div class="num">{i}</div><div><b>{t}</b><p>{d.format(n=f"{n_tx:,}".replace(",", "."))}</p></div></div>'
        for i, (t, d) in enumerate(METHOD_STEPS, 1)
    )
    return f'<div class="steps">{cells}</div>'


def bundle_card_html(rank: int, row, cat_map: dict, prices: dict, max_score: float) -> str:
    items = row["items"]
    name = " + ".join(items)
    base = sum(prices.get(i, 0) for i in items)
    disc = base * 0.9
    price_html = ""
    if base > 0:
        price_html = (f'<div class="price"><s>{rp(base)}</s> → <b>{rp(round(disc / 500) * 500)}</b> '
                      f'<span>(hemat 10%)</span></div>')
    text = f"Jadikan paket tetap di menu &amp; materi promosi utama; tawarkan di kasir saat pelanggan memesan {' + '.join(items[:2])}."
    return f"""<div class="bcard">
      <div class="prio">#{rank} · {priority_label(row['bundle_score'], max_score)}</div>
      <h4>{name}</h4>
      <span class="pkg">{package_label(items, cat_map)}</span>
      <div class="stats">
        <div><b>{row['n_tx']}</b><span>TRANSAKSI</span></div>
        <div><b>{row['confidence']:.0%}</b><span>CONFIDENCE</span></div>
        <div><b>{row['lift']:.1f}</b><span>LIFT</span></div>
      </div>
      {price_html}
      <p>{text}</p></div>"""


OVERVIEW_CSS = """
<style>
.chips{ display:flex; flex-wrap:wrap; gap:.5rem; margin-top:.8rem; }
.chips span{ background:rgba(255,255,255,.18); border:1px solid rgba(255,255,255,.4); color:#fff; padding:.25rem .8rem; border-radius:999px; font-size:.78rem; font-weight:600; }
.kpi-sub{ font-size:.76rem; opacity:.92; margin-top:.15rem; }
.insight{ background:var(--glass); border-left:8px solid var(--purple); border-radius:var(--radius); padding:1rem 1.3rem; margin-bottom:1rem;
  box-shadow:0 12px 26px rgba(8,20,60,.25); color:var(--ink); line-height:1.6; }
.bcard{ background:var(--glass); border-radius:var(--radius); padding:1.1rem 1.2rem; border-top:8px solid var(--orange); height:100%;
  box-shadow:0 12px 26px rgba(8,20,60,.25); color:var(--ink); }
.bcard .prio{ font-size:.72rem; font-weight:800; letter-spacing:.08em; color:#EA580C; }
.bcard h4{ color:var(--navy); font-weight:700; font-size:1.05rem; margin:.4rem 0 .6rem 0; line-height:1.35; }
.bcard .pkg{ display:inline-block; background:linear-gradient(135deg,#F97316,#FB923C); color:#fff; font-weight:700; font-size:.78rem; padding:.2rem .8rem; border-radius:999px; }
.bcard .stats{ display:grid; grid-template-columns:repeat(3,1fr); gap:.5rem; margin:.8rem 0; }
.bcard .stats div{ background:#EEF2FF; border-radius:12px; padding:.55rem .3rem; text-align:center; }
.bcard .stats b{ display:block; font-size:1.15rem; color:var(--navy); }
.bcard .stats span{ font-size:.64rem; letter-spacing:.08em; color:var(--muted); }
.bcard .price{ margin:.2rem 0 .5rem 0; font-size:.88rem; color:var(--muted); }
.bcard .price b{ color:#EA580C; font-size:1.1rem; }
.bcard p{ font-size:.82rem; color:var(--muted); margin:0; }
.steps{ display:grid; grid-template-columns:repeat(3,1fr); gap:.9rem; }
.step{ display:flex; gap:.8rem; background:var(--glass); border-radius:var(--radius); padding:.9rem 1rem; box-shadow:0 10px 22px rgba(8,20,60,.22); color:var(--ink); }
.step .num{ flex:0 0 auto; width:2.2rem; height:2.2rem; border-radius:50%; background:linear-gradient(135deg,#7C3AED,#2563EB); color:#fff; font-weight:800; display:flex; align-items:center; justify-content:center; }
.step b{ color:var(--navy); font-size:.92rem; } .step p{ margin:.15rem 0 0 0; font-size:.8rem; color:var(--muted); }
@media (max-width:900px){ .steps{ grid-template-columns:1fr; } }
</style>
"""
