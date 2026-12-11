"""Tema visual CafeBundle: warna penuh, gambar latar pantai, komponen kartu & chatbot mengambang."""
import base64
import os
from functools import lru_cache

import streamlit as st

ASSETS_DIR = "assets"
BG_PATH = os.path.join(ASSETS_DIR, "bg_pantai.jpg")
LOGO_CAFE_PATH = os.path.join(ASSETS_DIR, "logo_cafe.png")
LOGO_UTI_PATH = os.path.join(ASSETS_DIR, "logo_uti.png")

PALETTE = {
    "navy": "#0F2A5C",
    "blue": "#1E3A8A",
    "bright_blue": "#2563EB",
    "turquoise": "#06B6D4",
    "teal": "#0D9488",
    "purple": "#7C3AED",
    "pink": "#EC4899",
    "orange": "#F97316",
    "yellow": "#FBBF24",
}
COLORWAY = [
    PALETTE["orange"], PALETTE["turquoise"], PALETTE["purple"], PALETTE["bright_blue"],
    PALETTE["teal"], PALETTE["pink"], PALETTE["yellow"], PALETTE["blue"],
]


@lru_cache(maxsize=None)
def img_b64(path: str) -> str:
    """Baca gambar lokal sebagai base64 (kosong jika file tidak ada)."""
    if not os.path.exists(path):
        return ""
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode()


def img_tag(path: str, width: int, cls: str = "") -> str:
    data = img_b64(path)
    if not data:
        return ""
    mime = "image/png" if path.endswith(".png") else "image/jpeg"
    return f'<img class="{cls}" src="data:{mime};base64,{data}" width="{width}" alt="logo">'


def inject_css() -> None:
    bg = img_b64(BG_PATH)
    bg_css = f"url('data:image/jpeg;base64,{bg}')" if bg else "linear-gradient(160deg,#1E3A8A,#0D9488,#F97316)"
    css = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600;700;800&display=swap');
:root{
  --navy:#0F2A5C; --blue:#1E3A8A; --teal:#0D9488; --turq:#06B6D4; --purple:#7C3AED;
  --orange:#F97316; --yellow:#FBBF24; --ink:#0F172A; --muted:#475569;
  --glass:rgba(255,255,255,.93); --radius:18px;
}
html, body, [class*="css"], .stApp { font-family:'Poppins','Segoe UI',system-ui,sans-serif; }

/* ---------- Latar belakang gambar penuh ---------- */
.stApp{
  background-image:linear-gradient(180deg,rgba(11,27,77,.35) 0%,rgba(11,27,77,.15) 40%,rgba(8,47,73,.45) 100%), __BG__;
  background-size:cover; background-position:center bottom; background-attachment:fixed;
}
header[data-testid="stHeader"]{ background:transparent; }
.block-container{ padding-top:1.2rem; padding-bottom:6rem; max-width:1400px; }

/* ---------- Teks di atas latar ---------- */
[data-testid="stMain"] h1,[data-testid="stMain"] h2,[data-testid="stMain"] h3{ color:#fff; }
[data-testid="stMain"] [data-testid="stWidgetLabel"] p,
[data-testid="stMain"] [data-testid="stWidgetLabel"] label{ color:#fff !important; font-weight:600; text-shadow:0 1px 4px rgba(0,0,0,.45); }
[data-testid="stTabs"] button[role="tab"] p{ color:#fff; font-weight:600; text-shadow:0 1px 4px rgba(0,0,0,.45); }
[data-testid="stTabs"] button[aria-selected="true"] p{ color:#FDE68A; }
[data-testid="stTabs"] [data-baseweb="tab-highlight"]{ background:#FBBF24; }

/* ---------- Hero ---------- */
.hero{
  position:relative; overflow:hidden; border-radius:24px; padding:1.5rem 1.8rem; margin-bottom:1.3rem;
  display:flex; align-items:center; gap:1.4rem; color:#fff;
  background:linear-gradient(120deg,rgba(15,42,92,.92) 0%,rgba(13,148,136,.82) 55%,rgba(249,115,22,.80) 100%);
  border:1px solid rgba(255,255,255,.35); box-shadow:0 18px 40px rgba(8,20,60,.35);
  backdrop-filter:blur(6px);
}
.hero .logo-cafe{ filter:drop-shadow(0 6px 14px rgba(0,0,0,.35)); flex:0 0 auto; }
.hero .logo-uti{ background:#fff; border-radius:50%; padding:6px; flex:0 0 auto; box-shadow:0 6px 16px rgba(0,0,0,.3); }
.hero .txt{ flex:1 1 auto; min-width:0; }
.hero .kicker{ display:inline-block; font-size:.74rem; font-weight:700; letter-spacing:.12em; text-transform:uppercase;
  background:rgba(251,191,36,.95); color:#0F2A5C; padding:.2rem .75rem; border-radius:999px; }
.hero h1{ color:#fff !important; font-size:2.1rem; font-weight:800; margin:.45rem 0 .2rem 0; line-height:1.15; padding:0; }
.hero p{ color:#E0F2FE; font-size:.9rem; margin:0; line-height:1.5; }
@media (max-width:900px){ .hero{flex-direction:column; text-align:center;} .hero h1{font-size:1.6rem;} }

/* ---------- Judul seksi ---------- */
.sec-title{
  display:inline-flex; align-items:center; gap:.6rem; margin:1.1rem 0 .9rem 0; padding:.55rem 1.1rem;
  border-radius:999px; font-weight:700; font-size:1.08rem; color:#fff;
  background:linear-gradient(90deg,rgba(15,42,92,.88),rgba(13,148,136,.88));
  border:1px solid rgba(255,255,255,.35); box-shadow:0 8px 22px rgba(8,20,60,.28); backdrop-filter:blur(6px);
}
.sec-title .dot{ width:.7rem; height:.7rem; border-radius:50%; background:var(--yellow); box-shadow:0 0 0 4px rgba(251,191,36,.3); }
.note{
  display:block; margin:0 0 1rem 0; padding:.65rem 1rem; border-radius:14px; color:#fff; font-size:.9rem;
  background:rgba(15,42,92,.62); border:1px solid rgba(255,255,255,.25); backdrop-filter:blur(6px);
}

/* ---------- Kartu KPI berwarna penuh ---------- */
.kpi-card{
  position:relative; overflow:hidden; border-radius:var(--radius); padding:1.05rem 1.2rem; color:#fff;
  box-shadow:0 12px 26px rgba(8,20,60,.30); border:1px solid rgba(255,255,255,.28); min-height:112px; margin-bottom:.8rem;
}
.kpi-card::after{ content:""; position:absolute; right:-30px; top:-30px; width:110px; height:110px; border-radius:50%; background:rgba(255,255,255,.16); }
.kpi-card .ico{ font-size:1.5rem; line-height:1; }
.kpi-card.blue{ background:linear-gradient(135deg,#1E3A8A,#2563EB); }
.kpi-card.teal{ background:linear-gradient(135deg,#0F766E,#06B6D4); }
.kpi-card.purple{ background:linear-gradient(135deg,#6D28D9,#EC4899); }
.kpi-card.orange{ background:linear-gradient(135deg,#EA580C,#FBBF24); }
.kpi-label{ font-size:.74rem; font-weight:600; text-transform:uppercase; letter-spacing:.06em; opacity:.92; margin-top:.35rem; }
.kpi-value{ font-size:1.55rem; font-weight:800; margin-top:.1rem; line-height:1.2; word-break:break-word; }

/* ---------- Kartu rekomendasi ---------- */
.bundle-card{
  background:var(--glass); border-radius:var(--radius); padding:1.1rem 1.3rem; margin-bottom:1rem;
  border-left:8px solid var(--purple); box-shadow:0 12px 26px rgba(8,20,60,.25); backdrop-filter:blur(8px);
}
.bundle-card:nth-of-type(3n+1){ border-left-color:var(--orange); }
.bundle-card:nth-of-type(3n+2){ border-left-color:var(--turq); }
.bundle-card h4{ margin:.6rem 0 .3rem 0; color:var(--navy); font-weight:700; }
.bundle-card .meta{ font-size:.86rem; color:var(--muted); margin:0 0 .4rem 0; }
.bundle-card .tip{ font-size:.86rem; color:#0F766E; font-weight:600; margin:0; }
.badge-orange,.badge-teal{ padding:.2rem .65rem; border-radius:999px; font-size:.76rem; font-weight:700; margin-right:.3rem; }
.badge-orange{ background:#FFF7ED; color:#EA580C; border:1px solid #FDBA74; }
.badge-teal{ background:#F0FDFA; color:#0D9488; border:1px solid #5EEAD4; }

/* ---------- Grafik & tabel dalam kartu kaca ---------- */
[data-testid="stPlotlyChart"], [data-testid="stDataFrame"]{
  background:var(--glass); border-radius:var(--radius); padding:.6rem; box-shadow:0 12px 26px rgba(8,20,60,.25);
  backdrop-filter:blur(8px); border:1px solid rgba(255,255,255,.5);
}
[data-testid="stDownloadButton"] button, [data-testid="stMain"] .stButton button{
  border-radius:14px; font-weight:700; border:0; color:#fff; padding:.7rem 1rem;
  background:linear-gradient(135deg,#0D9488,#06B6D4); box-shadow:0 8px 18px rgba(8,20,60,.28);
}
[data-testid="stDownloadButton"] button:hover, [data-testid="stMain"] .stButton button:hover{ filter:brightness(1.08); color:#fff; }


/* slider dalam panel berwarna agar terbaca di atas gambar */
[data-testid="stMain"] [data-testid="stSlider"]{
  background:rgba(15,42,92,.68); border:1px solid rgba(255,255,255,.28); border-radius:16px; padding:.8rem 1.2rem 1rem 1.2rem;
  backdrop-filter:blur(6px); margin-bottom:.8rem;
}
[data-testid="stMain"] [data-testid="stSlider"] [data-testid="stSliderThumbValue"],
[data-testid="stMain"] [data-testid="stSlider"] [data-testid="stTickBarMin"],
[data-testid="stMain"] [data-testid="stSlider"] [data-testid="stTickBarMax"]{ color:#FDE68A !important; font-weight:700; }
[data-testid="stMain"] [data-testid="stMultiSelect"],[data-testid="stMain"] [data-testid="stSelectbox"]{ margin-bottom:.5rem; }

/* gelembung chat di halaman penuh */
[data-testid="stMain"] [data-testid="stChatMessage"]{
  background:var(--glass) !important; border-radius:var(--radius); box-shadow:0 10px 22px rgba(8,20,60,.22); margin-bottom:.7rem;
}
[data-testid="stMain"] [data-testid="stChatMessage"] *{ color:var(--ink); }
.st-key-page_chat{
  background:var(--glass); border-radius:var(--radius); padding:1rem 1.2rem; box-shadow:0 12px 26px rgba(8,20,60,.25);
  backdrop-filter:blur(8px); margin-bottom:5rem;
}
.st-key-page_chat, .st-key-page_chat *{ color:var(--ink); }
[data-testid="stBottom"], [data-testid="stBottom"] > div{ background:transparent !important; }
[data-testid="stChatInput"]{ border-radius:18px; box-shadow:0 10px 24px rgba(8,20,60,.3); }

/* ---------- Sidebar ---------- */
section[data-testid="stSidebar"]{
  background:linear-gradient(180deg,rgba(11,27,77,.97) 0%,rgba(14,116,144,.95) 60%,rgba(13,148,136,.95) 100%);
  border-right:1px solid rgba(255,255,255,.18);
}
section[data-testid="stSidebar"] *{ color:#E6FFFB; }
section[data-testid="stSidebar"] h3{ color:#FDE68A; font-size:.95rem; letter-spacing:.04em; text-transform:uppercase; }
section[data-testid="stSidebar"] hr{ border-color:rgba(255,255,255,.2); }
.side-brand{ text-align:center; padding:.4rem 0 .2rem 0; }
.side-brand .nm{ font-weight:800; font-size:1.15rem; color:#fff; margin-top:.35rem; }
.side-brand .sub{ font-size:.74rem; color:#FDE68A; letter-spacing:.05em; }
.side-uti{ display:flex; align-items:center; gap:.6rem; margin-top:.6rem; padding:.55rem .7rem; border-radius:14px;
  background:rgba(255,255,255,.12); border:1px solid rgba(255,255,255,.2); font-size:.74rem; line-height:1.3; }
.side-uti img{ background:#fff; border-radius:50%; padding:3px; }

/* menu navigasi berbentuk tombol */
section[data-testid="stSidebar"] [data-testid="stRadio"] [role="radiogroup"]{ gap:.35rem; width:100%; align-items:stretch; }
section[data-testid="stSidebar"] [data-testid="stRadio"] label[data-testid="stRadioOption"]{
  width:100%; padding:.6rem .9rem; border-radius:14px; cursor:pointer; border:1px solid transparent;
  background:rgba(255,255,255,.07); transition:all .15s ease; margin:0;
}
section[data-testid="stSidebar"] [data-testid="stRadio"] label[data-testid="stRadioOption"]:hover{ background:rgba(255,255,255,.18); }
/* sembunyikan bulatan radio */
section[data-testid="stSidebar"] [data-testid="stRadio"] label[data-testid="stRadioOption"] > div > div:first-child:not([data-testid="stMarkdownContainer"]){ display:none; }
section[data-testid="stSidebar"] [data-testid="stRadio"] label[data-testid="stRadioOption"] p{ font-weight:600; font-size:.93rem; }
section[data-testid="stSidebar"] [data-testid="stRadio"] label[data-testid="stRadioOption"]:has(input:checked){
  background:linear-gradient(135deg,#F97316,#FBBF24); border-color:rgba(255,255,255,.55); box-shadow:0 8px 18px rgba(0,0,0,.28);
}
section[data-testid="stSidebar"] [data-testid="stRadio"] label[data-testid="stRadioOption"]:has(input:checked) p{ color:#0F2A5C; font-weight:800; }
section[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"]{ background:rgba(255,255,255,.12); border:1px dashed rgba(255,255,255,.5); }
section[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] button{ background:#FBBF24; color:#0F2A5C !important; }
section[data-testid="stSidebar"] [data-baseweb="select"] > div{ background:rgba(255,255,255,.95); }
section[data-testid="stSidebar"] [data-baseweb="select"] *{ color:#0F172A; }
section[data-testid="stSidebar"] input{ color:#0F172A !important; }

/* ---------- Chatbot mengambang (selalu terlihat) ---------- */
.st-key-chat_fab{
  position:fixed !important; right:26px; bottom:24px; z-index:999990; width:auto !important;
}
.st-key-chat_fab [data-testid="stPopover"] > div > button, .st-key-chat_fab button[data-testid="stPopoverButton"]{
  border-radius:999px; padding:.75rem 1.3rem; font-weight:800; color:#fff; border:2px solid rgba(255,255,255,.85);
  background:linear-gradient(135deg,#F97316,#EC4899 60%,#7C3AED); box-shadow:0 14px 30px rgba(8,20,60,.45);
  animation:fabPulse 2.4s ease-in-out infinite;
}
.st-key-chat_fab button p{ color:#fff !important; font-size:.98rem; }
@keyframes fabPulse{ 0%,100%{ box-shadow:0 14px 30px rgba(8,20,60,.45),0 0 0 0 rgba(249,115,22,.55);} 50%{ box-shadow:0 14px 30px rgba(8,20,60,.45),0 0 0 14px rgba(249,115,22,0);} }
[data-testid="stPopoverBody"]{
  width:min(430px,92vw) !important; max-height:78vh; overflow-y:auto; border-radius:22px; padding:1rem 1.1rem;
  background:rgba(255,255,255,.97); border:1px solid rgba(15,42,92,.15); box-shadow:0 24px 60px rgba(8,20,60,.5);
}
[data-testid="stPopoverBody"] *{ color:#0F172A; }
[data-testid="stPopoverBody"] .stButton button{ color:#0F172A !important; }
[data-testid="stPopoverBody"] .stButton button p{ color:#0F172A !important; }
[data-testid="stPopoverBody"] .chat-head{
  display:flex; align-items:center; gap:.7rem; margin:-.2rem -.3rem .7rem -.3rem; padding:.7rem .9rem; border-radius:16px; color:#fff;
  background:linear-gradient(120deg,#0F2A5C,#0D9488 60%,#F97316);
}
[data-testid="stPopoverBody"] .chat-head *{ color:#fff !important; }
[data-testid="stPopoverBody"] .chat-head b{ font-size:1rem; }
[data-testid="stPopoverBody"] .chat-head span{ font-size:.74rem; opacity:.9; display:block; }
[data-testid="stPopoverBody"] .stButton button{
  background:#F0FDFA; border:1px solid #5EEAD4; box-shadow:none; border-radius:999px; font-size:.8rem; padding:.3rem .7rem; font-weight:600;
}
[data-testid="stPopoverBody"] .stButton button:hover{ background:#CCFBF1; }
[data-testid="stPopoverBody"] [data-testid="stFormSubmitButton"] button{
  background:linear-gradient(135deg,#F97316,#EC4899); color:#fff !important; border:0; border-radius:12px;
}
[data-testid="stPopoverBody"] [data-testid="stFormSubmitButton"] button p{ color:#fff !important; }
[data-testid="stPopoverBody"] [data-testid="InputInstructions"]{ display:none; }
@media (max-width:640px){ .st-key-chat_fab{ right:14px; bottom:14px; } }
</style>
"""
    st.markdown(css.replace("__BG__", bg_css), unsafe_allow_html=True)


def sec(title: str) -> None:
    st.markdown(f'<div class="sec-title"><span class="dot"></span>{title}</div>', unsafe_allow_html=True)


def note(text: str) -> None:
    st.markdown(f'<div class="note">{text}</div>', unsafe_allow_html=True)


def kpi(label: str, value: str, color: str = "blue", icon: str = "", sub: str = "") -> None:
    st.markdown(
        f'<div class="kpi-card {color}"><div class="ico">{icon}</div>'
        f'<div class="kpi-label">{label}</div><div class="kpi-value">{value}</div>'
        + (f'<div class="kpi-sub">{sub}</div>' if sub else "") + '</div>',
        unsafe_allow_html=True,
    )


def hero(title: str, subtitle: str, kicker: str, chips: list | None = None) -> None:
    chips_html = ("<div class=\"chips\">" + "".join(f"<span>{c}</span>" for c in chips) + "</div>") if chips else ""
    st.markdown(
        f"""<div class="hero">
        {img_tag(LOGO_CAFE_PATH, 104, "logo-cafe")}
        <div class="txt"><span class="kicker">{kicker}</span><h1>{title}</h1><p>{subtitle}</p>{chips_html}</div>
        {img_tag(LOGO_UTI_PATH, 78, "logo-uti")}
        </div>""",
        unsafe_allow_html=True,
    )


def style_fig(fig, height: int = 380, legend: bool = True):
    """Gaya Plotly seragam: latar transparan di dalam kartu kaca, warna cerah."""
    fig.update_layout(
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        colorway=COLORWAY,
        font=dict(family="Poppins, Segoe UI, sans-serif", color="#0F172A", size=12),
        title=dict(font=dict(size=15, color="#0F2A5C"), y=0.97, yanchor="top"),
        margin=dict(l=16, r=16, t=78, b=16),
        showlegend=legend,
        legend=dict(orientation="h", yanchor="bottom", y=1.0, x=0),
    )
    fig.update_xaxes(gridcolor="rgba(15,42,92,.10)", zerolinecolor="rgba(15,42,92,.15)")
    fig.update_yaxes(gridcolor="rgba(15,42,92,.10)", zerolinecolor="rgba(15,42,92,.15)")
    return fig
