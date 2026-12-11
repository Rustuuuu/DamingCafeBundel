import os
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import networkx as nx

from src.data_processor import load_dataset, preprocess_transactions
from src.fp_growth_engine import (
    run_fpgrowth_analysis,
    build_fp_tree_structure,
    fp_tree_to_edges_and_nodes,
    generate_bundling_recommendations,
)
from src.chatbot import answer_question
from src import overview as ov
from src.exporter import export_to_csv, export_to_excel, export_to_pdf
from src.theme import (
    PALETTE, LOGO_CAFE_PATH, LOGO_UTI_PATH, img_tag, inject_css, sec, note, kpi, hero, style_fig,
)

# -----------------------------------------------------------------------------
# Page Config & Custom CSS
# -----------------------------------------------------------------------------
st.set_page_config(
    page_title="CafeBundle - FP-Growth BI Dashboard",
    page_icon="☕",
    layout="wide",
    initial_sidebar_state="expanded",
)

inject_css()


# -----------------------------------------------------------------------------
# Helpers & Cached Data Loading
# -----------------------------------------------------------------------------
DEFAULT_DATA_PATH = "Dataset_Penjualan_CafeBundle.xlsx"


@st.cache_data(show_spinner=False)
def load_and_process(file_source):
    raw_df = load_dataset(file_source)
    df_clean, df_items, basket_matrix = preprocess_transactions(raw_df)
    return raw_df, df_clean, df_items, basket_matrix


def render_kpi_card(label: str, value: str, color_cls: str = "blue", icon: str = "", sub: str = ""):
    kpi(label, value, color_cls, icon, sub)


# -----------------------------------------------------------------------------
# Sidebar: Logo, Navigation, Dataset & Filters
# -----------------------------------------------------------------------------
with st.sidebar:
    st.markdown(
        f"""<div class="side-brand">{img_tag(LOGO_CAFE_PATH, 150)}
        <div class="nm">CafeBundle</div><div class="sub">FP-GROWTH BI DASHBOARD</div></div>""",
        unsafe_allow_html=True,
    )
    st.divider()

    pages = [
        "Overview",
        "Data Transaksi",
        "Eksplorasi Data",
        "Frequent Itemsets",
        "Visualisasi FP-Tree",
        "Association Rules",
        "Analisis Kombinasi Menu",
        "Rekomendasi Bundling",
        "AI Chatbot",
        "Laporan",
    ]
    page_icons = {
        "Overview": "🏠", "Data Transaksi": "🗂️", "Eksplorasi Data": "📊", "Frequent Itemsets": "🧩",
        "Visualisasi FP-Tree": "🌳", "Association Rules": "🔗", "Analisis Kombinasi Menu": "🔀",
        "Rekomendasi Bundling": "🎁", "AI Chatbot": "🤖", "Laporan": "📄",
    }
    selected_page = st.radio(
        "Navigasi Dashboard", pages, index=0, format_func=lambda p: f"{page_icons[p]}  {p}",
        label_visibility="collapsed",
    )

    st.divider()
    st.markdown("### 📁 Sumber Dataset")
    uploaded_file = st.file_uploader(
        "Upload Dataset Excel (.xlsx)",
        type=["xlsx"],
        help="Otomatis membaca Dataset_Penjualan_CafeBundle.xlsx jika tersedia di folder aplikasi.",
    )

# Determine dataset source
data_source = None
if uploaded_file is not None:
    data_source = uploaded_file
elif os.path.exists(DEFAULT_DATA_PATH):
    data_source = DEFAULT_DATA_PATH

if data_source is None:
    st.warning(
        f"File `{DEFAULT_DATA_PATH}` belum ditemukan di direktori kerja. "
        "Silakan letakkan file `Dataset_Penjualan_CafeBundle.xlsx` di folder proyek atau unggah melalui panel **Sumber Dataset** di sidebar."
    )
    st.stop()

with st.spinner("Memuat dan memproses dataset transaksi..."):
    raw_df, df_clean, df_items, basket_all = load_and_process(data_source)

# Sidebar Filters
with st.sidebar:
    st.divider()
    st.markdown("### 🎛️ Filter & Parameter")

    # Date range filter
    valid_dates = df_clean["Tanggal"].dropna()
    min_date = valid_dates.min().date()
    max_date = valid_dates.max().date()
    date_range = st.date_input(
        "Periode Transaksi",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date,
    )

    # Category filter
    all_categories = sorted(
        list({cat for cats in df_clean["Kategori List"] for cat in cats})
    )
    selected_cats = st.multiselect(
        "Filter Kategori Menu",
        options=all_categories,
        default=all_categories,
    )

    min_support = st.slider(
        "Minimum Support",
        min_value=0.005,
        max_value=0.200,
        value=0.020,
        step=0.005,
        format="%.3f",
    )
    min_confidence = st.slider(
        "Minimum Confidence",
        min_value=0.10,
        max_value=0.95,
        value=0.30,
        step=0.05,
        format="%.2f",
    )

with st.sidebar:
    st.divider()
    st.markdown(
        f"""<div class="side-uti">{img_tag(LOGO_UTI_PATH, 44)}
        <div><b>Universitas Teknokrat Indonesia</b><br>Projek Data Mining</div></div>""",
        unsafe_allow_html=True,
    )

# Apply filters
if isinstance(date_range, tuple) and len(date_range) == 2:
    start_dt, end_dt = pd.to_datetime(date_range[0]), pd.to_datetime(date_range[1])
else:
    start_dt, end_dt = pd.to_datetime(min_date), pd.to_datetime(max_date)

mask_date = (df_clean["Tanggal"] >= start_dt) & (df_clean["Tanggal"] <= end_dt)
if selected_cats:
    mask_cat = df_clean["Kategori List"].apply(
        lambda cats: any(c in selected_cats for c in cats)
    )
else:
    mask_cat = pd.Series(True, index=df_clean.index)

df_filtered = df_clean[mask_date & mask_cat].copy()
filtered_tx_ids = set(df_filtered["Nomor"])
df_items_filtered = df_items[df_items["Nomor"].isin(filtered_tx_ids)].copy()
basket_filtered = basket_all.loc[basket_all.index.isin(filtered_tx_ids)].copy()

# Run FP-Growth
freq_itemsets, rules_df = run_fpgrowth_analysis(
    basket_filtered, min_support=min_support, min_confidence=min_confidence
)
bundle_df = generate_bundling_recommendations(rules_df, df_items_filtered, top_n=15)

# Header: logo cafe + logo kampus (chip mengikuti data terfilter)
_cat_map = ov.menu_category_map(df_clean, df_items)
_n_cat = len({c for cats in df_filtered["Kategori List"] for c in cats})
_d0, _d1 = df_filtered["Tanggal"].min(), df_filtered["Tanggal"].max()
_fmt = lambda d: d.strftime("%d %b %Y") if pd.notna(d) else "-"
hero(
    "CafeBundle: Penerapan Algoritma FP-Growth untuk Menemukan Pola Kombinasi Pembelian Menu "
    "sebagai Rekomendasi Bundling pada Cafe Pantai Raden Intan",
    "Dashboard Business Intelligence &amp; Data Mining · Cafe Pantai Raden Intan · Universitas Teknokrat Indonesia",
    "Business Intelligence · Data Mining",
    chips=[
        f"{len(df_filtered):,} transaksi".replace(",", "."),
        f"{df_items_filtered['Menu'].nunique()} menu unik",
        f"{_n_cat} kategori",
        f"{_fmt(_d0)} – {_fmt(_d1)}",
    ],
)

# -----------------------------------------------------------------------------
# Chatbot (dipakai oleh widget mengambang dan halaman AI Chatbot)
# -----------------------------------------------------------------------------
WELCOME_MSG = (
    "Halo! Saya **AI Assistant CafeBundle**. Silakan tanyakan apa saja mengenai "
    "hasil analisis FP-Growth Cafe Pantai Raden Intan."
)
QUICK_QUESTIONS = {
    "🎁 Bundling terbaik": "Apa rekomendasi bundling terbaik?",
    "🔗 Rules lift tertinggi": "Tampilkan association rules dengan lift tertinggi",
    "☕ Menu terlaris": "Apa saja menu terlaris?",
    "📊 Ringkasan omzet": "Bagaimana ringkasan dataset dan omzet?",
}

if "chat_history" not in st.session_state:
    st.session_state.chat_history = [{"role": "assistant", "content": WELCOME_MSG}]

# Konteks terbaru (mengikuti filter & parameter di sidebar) untuk dipakai callback chat
st.session_state["_chat_ctx"] = {
    "df_clean": df_filtered,
    "df_items": df_items_filtered,
    "freq_itemsets": freq_itemsets,
    "rules_df": rules_df,
    "bundle_df": bundle_df,
    "min_support": min_support,
    "min_confidence": min_confidence,
}


def ask_chatbot(question: str) -> None:
    question = (question or "").strip()
    if not question:
        return
    st.session_state.chat_history.append({"role": "user", "content": question})
    answer = answer_question(question, st.session_state["_chat_ctx"])
    st.session_state.chat_history.append({"role": "assistant", "content": answer})


def submit_float_chat() -> None:
    ask_chatbot(st.session_state.get("float_chat_q", ""))


def clear_chat() -> None:
    st.session_state.chat_history = [{"role": "assistant", "content": WELCOME_MSG}]


def render_floating_chatbot() -> None:
    """Tombol chat tetap di pojok kanan bawah pada semua halaman."""
    with st.container(key="chat_fab"):
        with st.popover("💬 Tanya AI CafeBundle"):
            st.markdown(
                """<div class="chat-head"><div style="font-size:1.7rem">🤖</div>
                <div><b>AI Assistant CafeBundle</b><span>Jawaban berdasarkan hasil analisis data aktual</span></div></div>""",
                unsafe_allow_html=True,
            )
            box = st.container(height=320)
            with box:
                for msg in st.session_state.chat_history:
                    with st.chat_message(msg["role"], avatar="🤖" if msg["role"] == "assistant" else "🧑"):
                        st.markdown(msg["content"])
            qcols = st.columns(2)
            for i, (label, q) in enumerate(QUICK_QUESTIONS.items()):
                qcols[i % 2].button(label, key=f"quick_{i}", on_click=ask_chatbot, args=(q,), width="stretch")
            with st.form("float_chat_form", clear_on_submit=True, border=False):
                f1, f2 = st.columns([4, 1.4])
                f1.text_input(
                    "Pertanyaan", key="float_chat_q", label_visibility="collapsed",
                    placeholder="Tulis pertanyaan Anda...",
                )
                f2.form_submit_button("Kirim ➤", on_click=submit_float_chat, width="stretch")
            st.button("🗑️ Bersihkan percakapan", key="clear_chat", on_click=clear_chat, width="stretch")


if selected_page != "AI Chatbot":
    render_floating_chatbot()

# -----------------------------------------------------------------------------
# Page Views
# -----------------------------------------------------------------------------
if selected_page == "Overview":
    st.markdown(ov.OVERVIEW_CSS, unsafe_allow_html=True)
    n_tx_f = len(df_filtered)
    total_rev = df_filtered["Total Harga Num"].sum()
    total_items = int(df_items_filtered["Qty"].sum())
    n_cat_f = len({c for cats in df_filtered["Kategori List"] for c in cats})
    avg_unique = df_filtered["Jumlah Menu Unik"].mean() if n_tx_f else 0
    avg_rev = total_rev / n_tx_f if n_tx_f else 0
    num = lambda x: f"{x:,.0f}".replace(",", ".")

    k = st.columns(3)
    with k[0]:
        render_kpi_card("Total Transaksi", num(n_tx_f), "blue", "🧾", "ID transaksi = Nomor")
    with k[1]:
        render_kpi_card("Menu Unik", f"{df_items_filtered['Menu'].nunique()}", "teal", "☕", f"{n_cat_f} kategori menu")
    with k[2]:
        render_kpi_card("Total Omzet", ov.rp(total_rev), "purple", "💰", f"Rata-rata {ov.rp(avg_rev)}/transaksi")
    k = st.columns(3)
    with k[0]:
        render_kpi_card("Item Terjual", num(total_items), "orange", "🛍️", f"{avg_unique:.2f} menu berbeda/transaksi")
    with k[1]:
        render_kpi_card("Frequent Itemsets", f"{len(freq_itemsets):,}", "blue", "🧩", f"min support {min_support:.2%}")
    with k[2]:
        render_kpi_card("Association Rules", f"{len(rules_df):,}", "teal", "🔗", f"conf ≥ {min_confidence:.0%}, lift ≥ 1.0")

    sec("Tren &amp; Komposisi Penjualan")
    c1, c2 = st.columns([3, 2])
    with c1:
        st.plotly_chart(ov.chart_tx_per_day(df_filtered), width="stretch")
    with c2:
        st.plotly_chart(ov.chart_category_donut(df_items_filtered, _cat_map), width="stretch")
    c3, c4 = st.columns([3, 2])
    with c3:
        st.plotly_chart(ov.chart_top_menu(df_items_filtered), width="stretch")
    with c4:
        st.plotly_chart(ov.chart_basket_size(df_filtered), width="stretch")

    sec("Ringkasan Hasil FP-Growth <small style='font-weight:400;opacity:.85'>— mengikuti parameter pada sidebar</small>")
    if rules_df.empty:
        note("Belum ada association rules pada parameter saat ini. Turunkan Minimum Support atau Minimum Confidence di sidebar.")
    else:
        best = rules_df.iloc[0]
        cands = ov.bundle_candidates(
            generate_bundling_recommendations(rules_df, df_items_filtered, top_n=len(rules_df)),
            df_items_filtered, n_tx_f,
        )
        max_score = cands["bundle_score"].max() if not cands.empty else 0
        n_high = int((cands["bundle_score"] / max_score >= 0.75).sum()) if max_score else 0
        best_n = int(round(best["support"] * n_tx_f))
        st.markdown(
            f"""<div class="insight">Aturan dengan <b>lift tertinggi</b>: <b>{best['antecedents_str'].replace(', ', ' + ')}</b> →
            <b>{best['consequents_str'].replace(', ', ' + ')}</b> — lift <b>{best['lift']:.2f}</b>, confidence
            <b>{best['confidence']:.1%}</b>, muncul pada <b>{best_n}</b> transaksi.<br>
            Terdapat <b>{n_high}</b> rekomendasi bundling berprioritas tinggi dari <b>{len(cands)}</b> kandidat.</div>""",
            unsafe_allow_html=True,
        )
        prices = ov.estimate_menu_prices(df_items)
        bc = st.columns(3)
        for i, (_, row) in enumerate(cands.head(3).iterrows()):
            with bc[i]:
                st.markdown(ov.bundle_card_html(i + 1, row, _cat_map, prices, max_score), unsafe_allow_html=True)

    sec("Alur Metodologi")
    st.markdown(ov.methodology_html(len(df_clean)), unsafe_allow_html=True)

elif selected_page == "Data Transaksi":
    sec("Data Transaksi & Transaction-Item Matrix")
    tab1, tab2, tab3 = st.tabs(
        ["Data Transaksi Bersih", "Data Item Terurai (Parsed)", "Transaction-Item Matrix"]
    )
    with tab1:
        note(f"Menampilkan <b>{len(df_filtered):,}</b> transaksi.")
        display_cols = [
            "Nomor",
            "Tanggal",
            "Nama Pembeli",
            "Kategori",
            "Nama Menu & Jumlah",
            "Total Harga",
            "Jumlah Item",
        ]
        st.dataframe(df_filtered[display_cols], width="stretch", height=450)
    with tab2:
        note(f"Total <b>{len(df_items_filtered):,}</b> baris item transaksi.")
        st.dataframe(df_items_filtered, width="stretch", height=450)
    with tab3:
        note(
            f"Matriks keranjang belanja berukuran <b>{basket_filtered.shape[0]:,} transaksi × {basket_filtered.shape[1]} menu unik</b>."
        )
        st.dataframe(basket_filtered.head(100).astype(int), width="stretch", height=450)

elif selected_page == "Eksplorasi Data":
    sec("Eksplorasi Data Penjualan & Kategori")
    c1, c2 = st.columns(2)
    with c1:
        cat_counts = (
            df_filtered["Kategori List"]
            .explode()
            .value_counts()
            .reset_index()
        )
        cat_counts.columns = ["Kategori", "Frekuensi"]
        fig_cat = px.pie(
            cat_counts,
            names="Kategori",
            values="Frekuensi",
            hole=0.45,
            title="Proporsi Transaksi per Kategori Menu",
            color_discrete_sequence=[
                PALETTE["blue"],
                PALETTE["turquoise"],
                PALETTE["purple"],
                PALETTE["orange"],
                PALETTE["teal"],
                "#3B82F6",
                "#A855F7",
                "#FB923C",
            ],
        )
        style_fig(fig_cat, 380)
        st.plotly_chart(fig_cat, width="stretch")

    with c2:
        fig_dist = px.histogram(
            df_filtered,
            x="Total Harga Num",
            nbins=30,
            title="Distribusi Nilai Transaksi (Rp)",
            color_discrete_sequence=[PALETTE["purple"]],
            labels={"Total Harga Num": "Total Harga (Rp)"},
        )
        style_fig(fig_dist, 380, legend=False)
        st.plotly_chart(fig_dist, width="stretch")

    sec("Volume Penjualan Harian (Jumlah Item)")
    daily_qty = (
        df_items_filtered.groupby("Tanggal", as_index=False)["Qty"]
        .sum()
        .sort_values("Tanggal")
    )
    fig_dq = px.bar(
        daily_qty,
        x="Tanggal",
        y="Qty",
        color_discrete_sequence=[PALETTE["orange"]],
    )
    style_fig(fig_dq, 320, legend=False)
    st.plotly_chart(fig_dq, width="stretch")

elif selected_page == "Frequent Itemsets":
    sec(f"Frequent Itemsets (Min Support = {min_support:.3f})")
    if freq_itemsets.empty:
        st.warning("Tidak ada frequent itemsets yang memenuhi threshold. Turunkan Minimum Support.")
    else:
        len_filter = st.multiselect(
            "Filter Panjang Itemset",
            options=sorted(freq_itemsets["length"].unique()),
            default=sorted(freq_itemsets["length"].unique()),
        )
        fi_view = freq_itemsets[freq_itemsets["length"].isin(len_filter)].copy()
        st.dataframe(
            fi_view[["itemsets_str", "length", "support"]].rename(
                columns={"itemsets_str": "Itemset Menu", "length": "Panjang", "support": "Support"}
            ),
            width="stretch",
            height=380,
        )
        fig_fi = px.bar(
            fi_view.head(20).sort_values("support", ascending=True),
            x="support",
            y="itemsets_str",
            orientation="h",
            color="length",
            title="Top 20 Frequent Itemsets",
            color_continuous_scale=[PALETTE["turquoise"], PALETTE["purple"], PALETTE["orange"]],
        )
        style_fig(fig_fi, 480)
        st.plotly_chart(fig_fi, width="stretch")

elif selected_page == "Visualisasi FP-Tree":
    sec("Visualisasi Struktur FP-Tree")
    max_depth = st.slider("Kedalaman Maksimal Pohon", 2, 5, 3)
    min_node_cnt = st.slider("Minimum Frekuensi Node", 5, 200, 30, step=5)
    root_node, freq_items = build_fp_tree_structure(basket_filtered, min_support=min_support)
    nodes, edges = fp_tree_to_edges_and_nodes(
        root_node, max_depth=max_depth, min_node_count=min_node_cnt
    )
    if len(nodes) <= 1:
        st.info("Tidak cukup node untuk ditampilkan. Coba turunkan Minimum Frekuensi Node atau Minimum Support.")
    else:
        G = nx.DiGraph()
        for n in nodes:
            G.add_node(n["id"], label=f"{n['label']}\n({n['count']})", count=n["count"], depth=n["depth"])
        for e in edges:
            G.add_edge(e["source"], e["target"], weight=e["weight"])

        pos = nx.spring_layout(G, seed=42, k=1.2)
        edge_x, edge_y = [], []
        for src, dst in G.edges():
            x0, y0 = pos[src]
            x1, y1 = pos[dst]
            edge_x.extend([x0, x1, None])
            edge_y.extend([y0, y1, None])

        edge_trace = go.Scatter(
            x=edge_x, y=edge_y, line=dict(width=1.3, color="#94A3B8"), hoverinfo="none", mode="lines"
        )
        node_x, node_y, node_text, node_color, node_size = [], [], [], [], []
        depth_colors = [PALETTE["blue"], PALETTE["turquoise"], PALETTE["purple"], PALETTE["orange"], PALETTE["teal"], "#EC4899"]
        for nid, data in G.nodes(data=True):
            x, y = pos[nid]
            node_x.append(x)
            node_y.append(y)
            node_text.append(data["label"])
            node_color.append(depth_colors[data["depth"] % len(depth_colors)])
            node_size.append(max(16, min(48, 12 + np.sqrt(data["count"]) * 1.2)))

        node_trace = go.Scatter(
            x=node_x,
            y=node_y,
            mode="markers+text",
            text=node_text,
            textposition="top center",
            hoverinfo="text",
            marker=dict(size=node_size, color=node_color, line=dict(width=2, color="white")),
        )
        fig_tree = go.Figure(
            data=[edge_trace, node_trace],
            layout=go.Layout(
                title=f"FP-Tree ({len(nodes)} Node, {len(edges)} Cabang)",
                showlegend=False,
                hovermode="closest",
                margin=dict(b=20, l=20, r=20, t=50),
                xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
                yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
                height=580,
            ),
        )
        style_fig(fig_tree, 580, legend=False)
        st.plotly_chart(fig_tree, width="stretch")

elif selected_page == "Association Rules":
    sec(f"Association Rules (Min Confidence = {min_confidence:.2f})")
    if rules_df.empty:
        st.warning("Tidak ada Association Rules yang terbentuk. Turunkan Minimum Support atau Minimum Confidence.")
    else:
        disp = rules_df[
            ["antecedents_str", "consequents_str", "support", "confidence", "lift", "conviction_clean"]
        ].rename(
            columns={
                "antecedents_str": "Antecedent (Jika Membeli)",
                "consequents_str": "Consequent (Maka Membeli)",
                "support": "Support",
                "confidence": "Confidence",
                "lift": "Lift",
                "conviction_clean": "Conviction",
            }
        )
        st.dataframe(
            disp.style.format(
                {"Support": "{:.4f}", "Confidence": "{:.2%}", "Lift": "{:.2f}", "Conviction": "{:.2f}"}
            ),
            width="stretch",
            height=420,
        )
        fig_sc = px.scatter(
            rules_df,
            x="support",
            y="confidence",
            size="lift",
            color="lift",
            hover_name="rule_str",
            title="Support vs Confidence (Ukuran & Warna = Lift)",
            color_continuous_scale=[PALETTE["turquoise"], PALETTE["purple"], PALETTE["orange"]],
        )
        style_fig(fig_sc, 420)
        st.plotly_chart(fig_sc, width="stretch")

elif selected_page == "Analisis Kombinasi Menu":
    sec("Network Graph Kombinasi Menu")
    if rules_df.empty:
        st.warning("Tidak ada aturan asosiasi untuk membentuk network graph.")
    else:
        top_k = st.slider("Jumlah Rules Teratas pada Graph", 5, min(50, max(5, len(rules_df))), min(20, len(rules_df)))
        sub_rules = rules_df.head(top_k)
        G = nx.DiGraph()
        for _, r in sub_rules.iterrows():
            G.add_edge(
                r["antecedents_str"],
                r["consequents_str"],
                lift=r["lift"],
                confidence=r["confidence"],
            )
        pos = nx.spring_layout(G, seed=42, k=1.4)
        edge_x, edge_y = [], []
        for u, v in G.edges():
            x0, y0 = pos[u]
            x1, y1 = pos[v]
            edge_x.extend([x0, x1, None])
            edge_y.extend([y0, y1, None])
        edge_trace = go.Scatter(
            x=edge_x, y=edge_y, line=dict(width=1.8, color=PALETTE["turquoise"]), mode="lines", hoverinfo="none"
        )
        node_x, node_y, labels = [], [], []
        for n in G.nodes():
            x, y = pos[n]
            node_x.append(x)
            node_y.append(y)
            labels.append(n)
        node_trace = go.Scatter(
            x=node_x,
            y=node_y,
            mode="markers+text",
            text=labels,
            textposition="top center",
            marker=dict(size=22, color=PALETTE["purple"], line=dict(width=2, color="white")),
        )
        fig_net = go.Figure(
            data=[edge_trace, node_trace],
            layout=go.Layout(
                title="Peta Keterkaitan Kombinasi Menu (Association Network)",
                showlegend=False,
                xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
                yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
                height=560,
            ),
        )
        style_fig(fig_net, 560, legend=False)
        st.plotly_chart(fig_net, width="stretch")

elif selected_page == "Rekomendasi Bundling":
    sec("Rekomendasi Paket Bundling & Strategi Promosi")
    if bundle_df.empty:
        st.warning("Belum ada rekomendasi bundling. Turunkan Minimum Support atau Minimum Confidence.")
    else:
        for idx, row in bundle_df.iterrows():
            st.markdown(
                f"""
                <div class="bundle-card">
                    <span class="badge-orange">Rekomendasi #{idx+1}</span>
                    <span class="badge-teal">Lift: {row['lift']:.2f}</span>
                    <h4>{row['Nama Paket']}</h4>
                    <p class="meta">
                        Support: <b>{row['support']:.4f}</b> ({row['support']*100:.2f}%) &nbsp;|&nbsp;
                        Confidence: <b>{row['confidence']:.2%}</b> &nbsp;|&nbsp;
                        Conviction: <b>{row['conviction_clean']:.2f}</b> &nbsp;|&nbsp;
                        Qty Terjual (Antecedent): <b>{int(row['Total Qty Terjual (Antecedent)']):,}</b>
                    </p>
                    <p class="tip">
                        Strategi Promosi: {row['Strategi Promosi']}
                    </p>
                </div>
                """,
                unsafe_allow_html=True,
            )

elif selected_page == "AI Chatbot":
    sec("AI Chatbot Analisis CafeBundle")
    note("Ajukan pertanyaan seputar dataset, menu terlaris, frequent itemsets, association rules (support, confidence, lift, conviction), dan rekomendasi bundling.")
    qcols = st.columns(len(QUICK_QUESTIONS))
    for i, (label, q) in enumerate(QUICK_QUESTIONS.items()):
        qcols[i].button(label, key=f"page_quick_{i}", on_click=ask_chatbot, args=(q,), width="stretch")

    with st.container(key="page_chat"):
        for msg in st.session_state.chat_history:
            with st.chat_message(msg["role"], avatar="🤖" if msg["role"] == "assistant" else "🧑"):
                st.markdown(msg["content"])

    user_q = st.chat_input("Tulis pertanyaan Anda di sini...")
    if user_q:
        ask_chatbot(user_q)
        st.rerun()

elif selected_page == "Laporan":
    sec("Ekspor Laporan Hasil Analisis")
    note("Unduh hasil analisis FP-Growth, Association Rules, dan Rekomendasi Bundling dalam format Excel, PDF, atau CSV.")

    summary_dict = {
        "Periode": f"{start_dt.strftime('%d/%m/%Y')} s.d. {end_dt.strftime('%d/%m/%Y')}",
        "Total Transaksi": f"{len(df_filtered):,}",
        "Menu Unik": f"{df_items_filtered['Menu'].nunique()}",
        "Total Omzet": f"Rp{df_filtered['Total Harga Num'].sum():,.0f}",
        "Minimum Support": f"{min_support:.3f}",
        "Minimum Confidence": f"{min_confidence:.2f}",
        "Frequent Itemsets": f"{len(freq_itemsets)}",
        "Association Rules": f"{len(rules_df)}",
    }

    c1, c2, c3 = st.columns(3)
    with c1:
        excel_bytes = export_to_excel(
            {
                "Frequent Itemsets": freq_itemsets[["itemsets_str", "length", "support"]]
                if not freq_itemsets.empty
                else pd.DataFrame(),
                "Association Rules": rules_df[
                    ["antecedents_str", "consequents_str", "support", "confidence", "lift", "conviction_clean"]
                ]
                if not rules_df.empty
                else pd.DataFrame(),
                "Rekomendasi Bundling": bundle_df[
                    ["Nama Paket", "support", "confidence", "lift", "Strategi Promosi"]
                ]
                if not bundle_df.empty
                else pd.DataFrame(),
            }
        )
        st.download_button(
            "Download Laporan Excel (.xlsx)",
            data=excel_bytes,
            file_name="Laporan_CafeBundle_FPGrowth.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            width="stretch",
        )
    with c2:
        pdf_bytes = export_to_pdf(summary_dict, freq_itemsets, rules_df, bundle_df)
        st.download_button(
            "Download Laporan PDF (.pdf)",
            data=pdf_bytes,
            file_name="Laporan_CafeBundle_FPGrowth.pdf",
            mime="application/pdf",
            width="stretch",
        )
    with c3:
        csv_target = (
            rules_df[["antecedents_str", "consequents_str", "support", "confidence", "lift", "conviction_clean"]]
            if not rules_df.empty
            else pd.DataFrame({"Info": ["Tidak ada rules"]})
        )
        st.download_button(
            "Download Rules CSV (.csv)",
            data=export_to_csv(csv_target),
            file_name="Association_Rules_CafeBundle.csv",
            mime="text/csv",
            width="stretch",
        )
