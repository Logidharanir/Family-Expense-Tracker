"""Neon theme: CSS, floating bubbles and HTML cards."""
import html

import streamlit as st

from . import config as C
from . import photos

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Orbitron:wght@600;800;900&family=Poppins:wght@300;400;500;600&display=swap');
.stApp{background:radial-gradient(1200px 700px at 10% -10%,#2a1a5e 0%,transparent 60%),
 radial-gradient(900px 600px at 100% 10%,#0b3b5c 0%,transparent 55%),#080a1c;font-family:'Poppins',sans-serif}
.stApp p,.stApp label,.stApp li{font-family:'Poppins',sans-serif}
h1,h2,h3{font-family:'Orbitron',sans-serif!important;letter-spacing:.5px}
h2,h3{text-shadow:0 0 12px rgba(139,92,246,.7)}
header[data-testid="stHeader"]{background:transparent}
section[data-testid="stSidebar"]{background:linear-gradient(180deg,#12143a,#0a0b22);border-right:1px solid #8b5cf6;box-shadow:0 0 28px rgba(139,92,246,.35)}
.stApp .hero{font-family:'Orbitron',sans-serif!important;font-weight:900;font-size:2.3rem!important;line-height:1.25;background:linear-gradient(90deg,#22d3ee,#a78bfa,#f472b6,#22d3ee);
 background-size:300% 100%;-webkit-background-clip:text;background-clip:text;color:transparent;
 animation:shine 7s linear infinite;filter:drop-shadow(0 0 12px rgba(167,139,250,.6));margin:0}
.sub{color:#a9b0dd;margin:0 0 1rem}
@keyframes shine{to{background-position:300% 0}}
@keyframes floaty{0%,100%{transform:translateY(0)}50%{transform:translateY(-7px)}}
@keyframes rise{0%{transform:translateY(0) scale(1);opacity:0}10%{opacity:.55}100%{transform:translateY(-115vh) scale(1.35);opacity:0}}
.bubbles{position:fixed;inset:0;pointer-events:none;overflow:hidden;z-index:0}
.bubbles i{position:absolute;bottom:-90px;border-radius:50%;animation:rise linear infinite;
 background:radial-gradient(circle at 30% 30%,rgba(255,255,255,.55),var(--c) 45%,transparent 72%);box-shadow:0 0 18px var(--c)}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:16px;margin:8px 0 18px}
.kpi{background:linear-gradient(145deg,rgba(30,33,80,.85),rgba(15,17,45,.85));border:1px solid var(--c);
 border-radius:18px;padding:16px 18px;box-shadow:0 0 16px -2px var(--c),inset 0 0 22px -14px var(--c);
 animation:floaty 5s ease-in-out infinite;transition:scale .2s,box-shadow .2s}
.kpi:nth-child(2n){animation-delay:-2.5s}
.kpi:hover{scale:1.04;box-shadow:0 0 32px 0 var(--c)}
.kpi .l{color:#b7bde8;font-size:.78rem;text-transform:uppercase;letter-spacing:1px}
.kpi .v{color:#fff;font:800 1.55rem 'Orbitron',sans-serif;margin:6px 0 2px;text-shadow:0 0 10px var(--c);overflow-wrap:anywhere}
.kpi .d{font-size:.78rem;color:#9aa1cf}
.good{color:#4ade80!important}.bad{color:#fb7185!important}
.family{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:16px;margin-bottom:18px}
.person{text-align:center;padding:20px 12px;border-radius:22px;border:1px solid var(--c);
 background:rgba(20,22,58,.75);box-shadow:0 0 18px -4px var(--c);animation:floaty 6s ease-in-out infinite}
.person:nth-child(2){animation-delay:-1.5s}.person:nth-child(3){animation-delay:-3s}.person:nth-child(4){animation-delay:-4.5s}
.person img{width:110px;height:110px;border-radius:50%;object-fit:cover;border:3px solid var(--c);
 box-shadow:0 0 22px var(--c);transition:transform .5s}
.person:hover img{transform:scale(1.1) rotate(4deg)}
.person h4{margin:10px 0 0;color:#fff;font-family:'Orbitron',sans-serif;padding:0}
.person small{color:#a9b0dd}.person .n{display:flex;justify-content:space-around;margin-top:10px;font-size:.82rem;color:#c9cef5}
.person b{display:block;color:#fff;font-size:.95rem}
.insight{background:rgba(30,33,80,.7);border-left:4px solid #8b5cf6;border-radius:12px;padding:11px 16px;margin:8px 0;
 box-shadow:0 0 14px -6px #8b5cf6;color:#e7e9ff}
div[data-testid="stPlotlyChart"]{background:rgba(16,18,46,.78);border:1px solid rgba(139,92,246,.45);
 border-radius:18px;padding:8px;box-shadow:0 0 22px -8px #8b5cf6}
.stButton button,.stDownloadButton button,.stFormSubmitButton button{border-radius:30px;border:1px solid #a78bfa;
 background:linear-gradient(90deg,#4c1d95,#155e75);color:#fff;box-shadow:0 0 14px -3px #a78bfa;transition:.2s}
.stButton button:hover,.stDownloadButton button:hover,.stFormSubmitButton button:hover{box-shadow:0 0 26px #22d3ee;color:#fff;border-color:#22d3ee;transform:translateY(-2px)}
@media (prefers-reduced-motion:reduce){.hero,.kpi,.person,.bubbles i{animation:none!important}.bubbles{display:none}}
</style>
"""


def inject(bubbles=True):
    st.markdown(CSS, unsafe_allow_html=True)
    if bubbles:
        colors = ["#22d3ee55", "#f472b655", "#a78bfa55", "#fbbf2444"]
        spans = "".join(
            f'<i style="left:{(i * 37 + 5) % 97}%;width:{14 + (i * 13) % 48}px;height:{14 + (i * 13) % 48}px;'
            f'--c:{colors[i % 4]};animation-duration:{16 + (i * 7) % 19}s;animation-delay:-{(i * 11) % 23}s"></i>'
            for i in range(18))
        st.markdown(f'<div class="bubbles">{spans}</div>', unsafe_allow_html=True)


def hero(title, subtitle):
    st.markdown(f'<div class="hero">{html.escape(title)}</div><p class="sub">{html.escape(subtitle)}</p>',
                unsafe_allow_html=True)


def kpis(cards):
    """cards: list of (label, value, note, colour, note_class)."""
    body = "".join(
        f'<div class="kpi" style="--c:{c}"><div class="l">{html.escape(l)}</div>'
        f'<div class="v">{html.escape(v)}</div><div class="d {cls}">{html.escape(n)}</div></div>'
        for l, v, n, c, cls in cards)
    st.markdown(f'<div class="kpis">{body}</div>', unsafe_allow_html=True)


def family(cards):
    """cards: list of (member, display name, occupation, {label: value})."""
    body = ""
    for member, name, job, stats in cards:
        nums = "".join(f"<span>{html.escape(k)}<b>{html.escape(v)}</b></span>" for k, v in stats.items())
        body += (f'<div class="person" style="--c:{C.MEMBER_COLORS[member]}"><img src="{photos.uri(member)}" alt="{member}">'
                 f'<h4>{html.escape(name)}</h4><small>{html.escape(job)}</small><div class="n">{nums}</div></div>')
    st.markdown(f'<div class="family">{body}</div>', unsafe_allow_html=True)


def insight(text):
    st.markdown(f'<div class="insight">{html.escape(text)}</div>', unsafe_allow_html=True)
