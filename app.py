# TeamFlow demo UI
# Run:  python -m streamlit run app.py
# This app makes NO AI/API calls. It only reads saved results and runs the
# local simulated tools, so the demo is free and gives the same output every time.
import ast
import base64
import csv
import html
import json
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent
RESULTS_FILE = ROOT / "results" / "baseline_results.json"
CASES_FILE = ROOT / "data" / "cases.json"
BENCH_FILE = ROOT / "eval" / "results.csv"
LOGO_FILE = ROOT / "assets" / "rebase_logo.png"

st.set_page_config(page_title="TeamFlow", page_icon="📦", layout="wide")

# ---------- colours ----------
RES_COLOR = {
    "full_refund": "#22c55e",
    "partial_refund": "#84cc16",
    "replacement": "#38bdf8",
    "reship": "#a78bfa",
    "reject_request": "#f87171",
    "escalate_to_human": "#fbbf24",
}
DIFF_COLOR = {"simple": "#2dd4bf", "medium": "#60a5fa", "hard": "#f472b6"}
GOOD, BAD, WARN = "#22c55e", "#ef4444", "#f59e0b"

# ---------- style and animation ----------
GRAIN = ("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='160' height='160'>"
         "<filter id='n'><feTurbulence type='fractalNoise' baseFrequency='.9' numOctaves='3' stitchTiles='stitch'/></filter>"
         "<rect width='100%' height='100%' filter='url(%23n)' opacity='.55'/></svg>")
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;800&family=Instrument+Serif:ital@0;1&family=JetBrains+Mono&display=swap');
@property --num { syntax: '<integer>'; initial-value: 0; inherits: false; }
:root { --gold: #ffd166; --orange: #ff8a1f; --ink: #07081a; --line: rgba(255,255,255,.08); }
html, body, [class*="css"], .stApp { font-family: 'Inter', sans-serif; }
.stApp { background: var(--ink); color: #e5e7eb; }
.stApp::before { content: ""; position: fixed; inset: 0; pointer-events: none; z-index: 0;
  background-image: linear-gradient(var(--line) 1px, transparent 1px), linear-gradient(90deg, var(--line) 1px, transparent 1px);
  background-size: 56px 56px; mask-image: radial-gradient(ellipse at 50% 0%, #000 30%, transparent 80%); opacity: .55; }
.stApp::after { content: ""; position: fixed; inset: 0; pointer-events: none; z-index: 999;
  background-image: url("GRAIN_URL"); opacity: .09; mix-blend-mode: overlay; }
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"], [data-testid="stToolbar"] { display: none !important; }
[data-testid="stHeader"] { background: transparent; height: 0; }
.block-container { padding-top: 1.2rem; max-width: 1200px; position: relative; z-index: 2; }
h1, h2, h3, p, label { color: #e5e7eb; }

/* floating colour blobs */
.blob { position: fixed; border-radius: 50%; filter: blur(70px); pointer-events: none; z-index: 1; opacity: .14;
  animation: drift 18s ease-in-out infinite alternate, breathe 6s ease-in-out infinite; }
.haze { position: fixed; left: 0; right: 0; top: 0; height: 420px; pointer-events: none; z-index: 1;
  background: radial-gradient(55% 70% at 50% -10%, rgba(124,58,237,.22), transparent 70%), radial-gradient(35% 50% at 82% -5%, rgba(56,189,248,.10), transparent 70%); }
.b2 { width: 360px; height: 360px; background: #6d28d9; top: 30%; right: -140px; animation-delay: -6s, -2s; }
.b3 { width: 320px; height: 320px; background: #0ea5e9; bottom: -120px; left: 25%; animation-delay: -12s, -4s; opacity: .25; }
@keyframes drift { 0% { transform: translate(0,0) scale(1); } 50% { transform: translate(60px,40px) scale(1.12); } 100% { transform: translate(-40px,70px) scale(.95); } }
@keyframes breathe { 0%,100% { opacity: .18; } 50% { opacity: .34; } }

/* floating pill navbar */
.st-key-nav { position: sticky; top: 12px; z-index: 60; background: rgba(14,16,36,.72); backdrop-filter: blur(16px) saturate(140%);
  border: 1px solid rgba(255,255,255,.1); border-radius: 999px; padding: 8px 10px 8px 18px; margin-bottom: 26px;
  box-shadow: 0 10px 40px rgba(0,0,0,.45); animation: navOpen .9s cubic-bezier(.2,.8,.2,1) both; }
.st-key-nav [data-testid="stHorizontalBlock"] { align-items: center; }
@keyframes navOpen { from { clip-path: inset(0 50% 0 50% round 999px); opacity: 0; } to { clip-path: inset(0 0 0 0 round 999px); opacity: 1; } }
@keyframes dropIn { from { opacity: 0; transform: translateY(-30px); } to { opacity: 1; transform: none; } }
.brand { display: flex; align-items: center; gap: 10px; font-weight: 800; letter-spacing: .02em; }
.brand img { height: 30px; border-radius: 8px; }
.brand span { color: #f8fafc; } .brand small { color: #94a3b8; font-weight: 500; }
.livepill { float: right; display: inline-flex; align-items: center; gap: 8px; background: #f8fafc; color: #07081a !important;
  border-radius: 999px; padding: 7px 16px; font-weight: 700; font-size: .8rem; transition: transform .2s, background .2s; }
.livepill:hover { transform: translateY(-2px); background: var(--gold); }
.livepill i { width: 8px; height: 8px; border-radius: 50%; background: #22c55e; box-shadow: 0 0 0 0 #22c55e; animation: ping 1.6s infinite; }
@keyframes ping { 0% { box-shadow: 0 0 0 0 rgba(34,197,94,.7); } 100% { box-shadow: 0 0 0 9px rgba(34,197,94,0); } }

/* radios become pills (works with old and new Streamlit radio markup) */
[data-testid="stRadio"] > label[data-testid="stWidgetLabel"] { display: none; }
[data-testid="stRadio"] [role="radiogroup"] { gap: 6px; flex-wrap: wrap; }
[data-testid="stRadio"] [role="radiogroup"] > div { margin: 0 !important; }
[data-testid="stRadioOption"], [data-testid="stRadio"] label[data-baseweb="radio"] { margin: 0 !important; padding: 7px 15px; border-radius: 999px;
  cursor: pointer; border: 1px solid transparent; transition: background .25s, transform .2s, box-shadow .25s; }
[data-testid="stRadioOption"] > div > div:first-child:not([data-testid]), [data-testid="stRadio"] label[data-baseweb="radio"] > div:first-child { display: none !important; }
[data-testid="stRadioOption"] p, [data-testid="stRadio"] label[data-baseweb="radio"] p { font-size: .86rem; font-weight: 600; color: #cbd5e1; margin: 0; }
[data-testid="stRadioOption"]:hover, [data-testid="stRadio"] label[data-baseweb="radio"]:hover { background: rgba(255,255,255,.07); transform: translateY(-1px); }
[data-testid="stRadioOption"][data-selected="true"], [data-testid="stRadio"] label[data-baseweb="radio"]:has(input:checked) {
  background: #f1f5f9; box-shadow: 0 6px 20px rgba(0,0,0,.35); }
[data-testid="stRadioOption"][data-selected="true"] p, [data-testid="stRadio"] label[data-baseweb="radio"]:has(input:checked) p { color: #07081a; }
.st-key-casefilter [data-testid="stRadioOption"]:not([data-selected="true"]), .st-key-casefilter label[data-baseweb="radio"]:not(:has(input:checked)) { border-color: rgba(255,255,255,.1); }
.st-key-faultpick [data-testid="stRadioOption"]:not([data-selected="true"]), .st-key-faultpick label[data-baseweb="radio"]:not(:has(input:checked)) { border-color: #334155; background: rgba(17,24,39,.7); }

/* widgets */
[data-baseweb="select"] > div { background: rgba(17,24,39,.85) !important; border: 1px solid #334155 !important; border-radius: 14px !important;
  color: #e5e7eb !important; transition: border-color .2s, box-shadow .2s; }
[data-baseweb="select"] > div:hover { border-color: var(--gold) !important; box-shadow: 0 0 0 4px rgba(255,209,102,.12); }
[data-baseweb="select"] * { color: #e5e7eb; }
[data-baseweb="popover"] li { background: #0f1226; }
[data-testid="stSelectbox"] [role="group"], [data-testid="stTextInputRootElement"], [data-testid="stNumberInputContainer"] {
  background: rgba(17,24,39,.85) !important; border: 1px solid #334155 !important; border-radius: 14px !important; transition: border-color .2s, box-shadow .2s; }
[data-testid="stSelectbox"] [role="group"]:hover, [data-testid="stTextInputRootElement"]:hover { border-color: var(--gold) !important; box-shadow: 0 0 0 4px rgba(255,209,102,.12); }
[data-testid="stSelectbox"] input, [data-testid="stTextInputRootElement"] input { background: transparent !important; color: #e5e7eb !important; }
[data-testid="stSelectbox"] button svg { color: var(--gold); }
[data-testid="stTextInput"] input, [data-testid="stNumberInput"] input { background: rgba(17,24,39,.85) !important; color: #e5e7eb !important; border-radius: 12px !important; }
[data-testid="stWidgetLabel"] p { color: #94a3b8 !important; font-size: .78rem; text-transform: uppercase; letter-spacing: .1em; }
div.stButton > button { background: #f8fafc; color: #07081a; border: 0; border-radius: 999px; font-weight: 800;
  padding: .6rem 1.6rem; transition: transform .2s, box-shadow .2s, background .2s; }
div.stButton > button:hover { transform: translateY(-3px); background: var(--gold); color: #07081a; box-shadow: 0 12px 30px rgba(255,209,102,.35); }
div.stButton > button p { color: #07081a !important; }
[data-testid="stExpander"] { background: rgba(17,24,39,.6); border: 1px solid var(--line) !important; border-radius: 16px; }
pre, pre * { font-family: 'JetBrains Mono', monospace !important; }

/* keyframes */
@keyframes fadeUp { from { opacity: 0; transform: translateY(26px); } to { opacity: 1; transform: none; } }
@keyframes slideIn { from { opacity: 0; transform: translateX(-40px); } to { opacity: 1; transform: none; } }
@keyframes rise { from { transform: translateY(105%); } to { transform: none; } }
@keyframes grow { from { width: 0; } }
@keyframes ring { from { stroke-dashoffset: 440; } }
@keyframes count { from { --num: 0; } to { --num: var(--to); } }
@keyframes pulse { 0%,100% { box-shadow: 0 0 0 0 rgba(245,158,11,.55); } 50% { box-shadow: 0 0 0 8px rgba(245,158,11,0); } }
@keyframes shine { from { background-position: 200% 0; } to { background-position: -200% 0; } }
@keyframes draw { from { stroke-dashoffset: 1400; } to { stroke-dashoffset: 0; } }
@keyframes float { 0%,100% { transform: translateY(0) rotate(var(--r,0deg)); } 50% { transform: translateY(-10px) rotate(var(--r,0deg)); } }
@keyframes flow { to { stroke-dashoffset: -20; } }
@keyframes pop { 0% { transform: scale(.7); opacity: 0; } 70% { transform: scale(1.06); } 100% { transform: scale(1); opacity: 1; } }
@keyframes spin { to { transform: rotate(360deg); } }

/* hero */
.hero { position: relative; padding: 18px 0 8px; margin-bottom: 18px; min-height: 170px; }
.eyebrow { display: inline-block; color: #a78bfa; font-size: .78rem; font-weight: 600; letter-spacing: .14em; text-transform: uppercase; animation: fadeUp .6s .1s both; }
.hero h1 { position: relative; z-index: 2; max-width: 760px; font-family: 'Instrument Serif', serif; font-weight: 400; font-size: 4rem; line-height: 1.02; margin: 14px 0 0; color: #f8fafc; letter-spacing: -.01em; }
.hero h1 .w { display: inline-block; overflow: hidden; vertical-align: bottom; padding-bottom: .08em; }
.hero h1 .w > span { display: inline-block; animation: rise .9s cubic-bezier(.2,.8,.2,1) both; }
.hero h1 .gold > span { font-style: italic; background: linear-gradient(90deg, #c4b5fd, #7dd3fc, #c4b5fd); background-size: 200% auto;
  -webkit-background-clip: text; -webkit-text-fill-color: transparent; animation: rise .9s cubic-bezier(.2,.8,.2,1) both, shine 5s linear infinite; }
.hero p.sub { color: #94a3b8 !important; margin: 12px 0 0; max-width: 620px; font-size: 1.02rem; animation: fadeUp .8s .6s both; }

/* cards */
.card { position: relative; background: linear-gradient(180deg, rgba(23,27,52,.78), rgba(13,15,32,.78)); border: 1px solid var(--line);
  border-radius: 22px; padding: 20px 22px; animation: fadeUp .7s cubic-bezier(.2,.8,.2,1) both;
  transition: transform .35s cubic-bezier(.2,.8,.2,1), box-shadow .35s, border-color .35s; backdrop-filter: blur(10px); overflow: hidden; }
.card::before { content: ""; position: absolute; inset: 0; border-radius: inherit; padding: 1px; pointer-events: none;
  background: linear-gradient(135deg, rgba(255,209,102,.7), transparent 40%, transparent 60%, rgba(139,92,246,.7));
  -webkit-mask: linear-gradient(#000 0 0) content-box, linear-gradient(#000 0 0); -webkit-mask-composite: xor; mask-composite: exclude;
  opacity: 0; transition: opacity .35s; }
.card:hover { transform: translateY(-6px); box-shadow: 0 24px 50px rgba(0,0,0,.45), 0 0 40px rgba(255,209,102,.08); }
.card:hover::before { opacity: 1; }
.label { color: #94a3b8 !important; font-size: .74rem; text-transform: uppercase; letter-spacing: .12em; font-weight: 600; }
.big { font-size: 2.3rem; font-weight: 800; margin-top: 6px; letter-spacing: -.02em; }
.count { animation: count 1.8s cubic-bezier(.2,.8,.2,1) .4s both; counter-reset: num var(--num); }
.count::before { content: counter(num); }
.row { display: flex; gap: 16px; flex-wrap: wrap; margin-bottom: 18px; }
.row > .card { flex: 1 1 170px; }
.ringwrap { display: flex; align-items: center; gap: 20px; }
.ring circle.fg { animation: ring 1.8s cubic-bezier(.2,.8,.2,1) .3s both; }
.ring .orbit { transform-origin: 80px 80px; animation: spin 12s linear infinite; }
.bar { height: 10px; background: rgba(255,255,255,.06); border-radius: 99px; overflow: hidden; margin-top: 14px; }
.bar > div { height: 100%; border-radius: 99px; animation: grow 1.4s cubic-bezier(.2,.8,.2,1) both; position: relative; }
.bar > div::after { content: ""; position: absolute; inset: 0; background: linear-gradient(90deg, transparent, rgba(255,255,255,.5), transparent);
  background-size: 50% 100%; background-repeat: no-repeat; animation: shine 2.4s linear infinite; }

.chip { display: inline-block; padding: 4px 11px; border-radius: 99px; font-size: .76rem; font-weight: 600;
  border: 1px solid currentColor; background: rgba(255,255,255,.04); white-space: nowrap; transition: transform .2s, box-shadow .2s; }
.chip:hover { transform: translateY(-2px); box-shadow: 0 6px 16px rgba(0,0,0,.35); }
.fault { color: #fbbf24 !important; animation: pulse 1.8s infinite; }
.keyrow { display: flex; gap: 8px; flex-wrap: wrap; margin: 4px 0 22px; }

.sec { display: flex; align-items: baseline; gap: 14px; margin: 26px 0 14px; }
.sec h3 { font-family: 'Instrument Serif', serif; font-weight: 400; font-size: 2.1rem; margin: 0; color: #f8fafc; }
.sec .num { font-family: 'JetBrains Mono', monospace; color: #a78bfa; font-size: .8rem; }
.sec .rule { flex: 1; height: 1px; background: linear-gradient(90deg, rgba(167,139,250,.45), transparent); }

.heroSplit { display: grid; grid-template-columns: 1.5fr 1fr; gap: 24px; align-items: center; }
.heroSplit .hero { margin: 0; }
.orb { position: relative; width: 300px; height: 300px; margin: 0 auto; }
.cdot { position: absolute; left: 50%; top: 50%; width: 14px; height: 14px; margin: -7px; border-radius: 50%; background: #334155;
  animation: fly 1s cubic-bezier(.2,.8,.2,1) var(--d) both, lit .4s ease var(--l) forwards; }
@keyframes fly { from { transform: translate(var(--sx), var(--sy)) scale(.3); opacity: 0; } to { transform: rotate(var(--a)) translateY(-126px); opacity: 1; } }
@keyframes lit { to { background: var(--c); box-shadow: 0 0 12px var(--c); } }
.cdot:hover::after { content: attr(data-id); position: absolute; left: 20px; top: -6px; white-space: nowrap; font-size: .7rem; color: #e5e7eb;
  background: #0f172a; border: 1px solid var(--line); padding: 3px 8px; border-radius: 6px; }
.core { position: absolute; inset: 0; display: flex; flex-direction: column; align-items: center; justify-content: center; animation: fadeUp .6s 1.1s both; pointer-events: none; }
.core .n { font-size: 3.4rem; font-weight: 800; letter-spacing: -.03em; color: #f8fafc; }
.core .n i { font-style: normal; color: #475569; font-weight: 600; font-size: 1.9rem; }
.cnt { counter-reset: num var(--num); animation: count 1.3s cubic-bezier(.2,.8,.2,1) 1.1s both; }
.cnt::before { content: counter(num); }
.core small { color: #64748b; font-size: .74rem; letter-spacing: .12em; text-transform: uppercase; }
.strip { display: grid; grid-template-columns: repeat(4, 1fr); background: rgba(15,18,36,.7); border: 1px solid var(--line); border-radius: 18px;
  margin: 26px 0 8px; animation: fadeUp .8s 1.6s both; }
.strip > div { padding: 18px 22px; border-left: 1px solid rgba(255,255,255,.06); }
.strip > div:first-child { border-left: 0; }
.strip small { display: block; color: #64748b; font-size: .72rem; letter-spacing: .12em; text-transform: uppercase; margin-bottom: 6px; }
.strip b { font-size: 1.5rem; color: #f8fafc; }
.drow { display: grid; grid-template-columns: 120px 1fr 60px; align-items: center; gap: 16px; padding: 10px 0; border-bottom: 1px solid rgba(255,255,255,.05); animation: fadeUp .6s var(--d) both; }
.dl { text-transform: capitalize; color: #cbd5e1; display: flex; align-items: center; gap: 9px; }
.dl b, .meta b { width: 8px; height: 8px; border-radius: 50%; display: inline-block; }
.track { height: 6px; background: rgba(255,255,255,.06); border-radius: 9px; overflow: hidden; }
.track div { height: 100%; border-radius: 9px; animation: grow 1.2s cubic-bezier(.2,.8,.2,1) var(--d) both; }
.dv { text-align: right; font-weight: 700; color: #f8fafc; }
.grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(200px, 1fr)); gap: 14px; }
.tile { position: relative; overflow: hidden; border-radius: 18px; padding: 16px 16px 18px; min-height: 132px;
  background: linear-gradient(180deg, rgba(22,26,48,.9), rgba(14,16,32,.9)); border: 1px solid rgba(255,255,255,.06);
  animation: pop .55s cubic-bezier(.2,.8,.2,1) both; transition: transform .3s, border-color .3s, box-shadow .3s; }
.tile.miss { background: linear-gradient(180deg, rgba(60,22,36,.55), rgba(20,14,30,.9)); border-color: rgba(248,113,113,.18); }
.tile .wm { position: absolute; right: -4px; bottom: -16px; font-family: 'Instrument Serif', serif; font-size: 4.4rem; color: rgba(255,255,255,.025); line-height: 1; }
.tile .top { display: flex; justify-content: space-between; align-items: center; }
.tile .cid { font-weight: 700; font-size: .95rem; color: #f8fafc; }
.tile .sd { width: 9px; height: 9px; border-radius: 50%; background: var(--c); box-shadow: 0 0 0 4px color-mix(in srgb, var(--c) 18%, transparent), 0 0 12px var(--c); }
.tile .meta { display: flex; align-items: center; gap: 7px; color: #94a3b8; font-size: .8rem; margin-top: 8px; text-transform: capitalize; }
.tile .bolt { margin-left: auto; color: #fbbf24; font-size: .72rem; text-transform: none; }
.tile .ans { display: block; margin-top: 16px; font-size: .9rem; color: #e2e8f0; font-weight: 500; }
.tile .ans .bad { color: #fca5a5; }
.tile .ans .exp { display: block; margin-top: 4px; font-size: .76rem; color: #64748b; }
.tile .ans s { color: #94a3b8; text-decoration-color: #f87171; }
.tile .peek { position: absolute; left: 0; right: 0; bottom: 0; top: 62px; padding: 12px 16px; background: #0f1224; font-size: .84rem; color: #e2e8f0;
  transform: translateY(101%); transition: transform .35s cubic-bezier(.2,.8,.2,1); border-top: 1px solid rgba(255,255,255,.08); }
.tile:hover { transform: translateY(-5px); box-shadow: 0 20px 40px rgba(0,0,0,.45); border-color: rgba(167,139,250,.4); }
.tile:hover .peek { transform: none; }

.msg { background: linear-gradient(135deg, rgba(255,209,102,.14), rgba(139,92,246,.14)); border: 1px solid rgba(255,209,102,.25);
  border-radius: 22px 22px 22px 6px; padding: 16px 20px; font-size: 1.15rem; animation: slideIn .6s cubic-bezier(.2,.8,.2,1) both; }
.verdict { font-size: 1.7rem; font-weight: 800; animation: pop .6s .4s both; }
.mono { font-family: 'JetBrains Mono', monospace; }

.timeline { position: relative; margin-left: 14px; padding-left: 26px; }
.timeline::before { content: ""; position: absolute; left: 0; top: 0; bottom: 0; width: 2px;
  background: linear-gradient(180deg, var(--gold), #8b5cf6, transparent); }
.step { position: relative; margin-bottom: 16px; animation: slideIn .55s cubic-bezier(.2,.8,.2,1) both; }
.step::before { content: ""; position: absolute; left: -33px; top: 18px; width: 14px; height: 14px; border-radius: 50%;
  background: var(--c); box-shadow: 0 0 0 4px rgba(7,8,26,1), 0 0 16px var(--c); }
.step .card { padding: 14px 18px; }
.step .card::after { content: ""; position: absolute; left: 0; top: 0; bottom: 0; width: 3px; background: var(--c); }
.step .tool { font-weight: 700; font-family: 'JetBrains Mono', monospace; }

.flow { display: flex; align-items: center; flex-wrap: wrap; gap: 6px; margin: 10px 0 2px; }
.node { padding: 8px 14px; border-radius: 999px; font-size: .82rem; font-weight: 700; background: rgba(7,8,26,.8);
  border: 1px solid var(--c); color: var(--c) !important; animation: pop .5s both; box-shadow: 0 0 18px color-mix(in srgb, var(--c) 25%, transparent);
  transition: transform .2s; }
.node:hover { transform: translateY(-3px); }
.arrow { width: 30px; height: 10px; }
.arrow line { stroke: var(--gold); stroke-width: 2; stroke-dasharray: 4 4; animation: flow .6s linear infinite; opacity: .7; }
.arrow polygon { fill: var(--gold); opacity: .8; }
.code { font-family: 'JetBrains Mono', monospace !important; font-size: .76rem; line-height: 1.5; color: #cbd5e1;
  background: rgba(4,5,15,.7); border: 1px solid var(--line); border-radius: 14px; padding: 12px 14px; margin-top: 10px; max-height: 230px; overflow: auto; }
.code * { font-family: 'JetBrains Mono', monospace !important; }
.note { border: 1px solid rgba(245,158,11,.35); background: rgba(245,158,11,.08); border-radius: 16px; padding: 12px 16px; color: #fde68a; margin-bottom: 14px; animation: fadeUp .6s both; }

/* scroll reveals, like the reference portfolio */
@supports (animation-timeline: view()) {
  .sec, .tile, .step, .reveal { animation-timeline: view(); animation-range: entry 0% cover 28%; animation-delay: 0s !important; animation-fill-mode: both; }
  .sec { animation-name: slideIn; animation-timing-function: ease-out; }
  .tile { animation-name: pop; }
  .step { animation-name: slideIn; }
  .reveal { animation-name: fadeUp; }
}
</style>
""".replace("GRAIN_URL", GRAIN)
st.markdown(CSS, unsafe_allow_html=True)
st.markdown('<div class="haze"></div><div class="blob b2"></div><div class="blob b3"></div>', unsafe_allow_html=True)


def show(markup):
    """Render HTML. Lines are stripped so Markdown never turns them into code blocks."""
    st.markdown("".join(line.strip() for line in markup.splitlines()), unsafe_allow_html=True)


def esc(v):
    return html.escape(str(v))


def pre(text):
    """Escape text and keep its line breaks and indents inside HTML."""
    return esc(text).replace("\n", "<br>").replace("  ", "&nbsp;&nbsp;")


# ---------- loading ----------
@st.cache_data
def load_cases():
    with open(CASES_FILE, encoding="utf-8") as f:
        return {c["case_id"]: c for c in json.load(f)}


@st.cache_data
def load_results():
    if not RESULTS_FILE.exists():
        return []
    with open(RESULTS_FILE, encoding="utf-8") as f:
        return json.load(f)


def as_bool(v):
    return v is True or str(v).lower() == "true"


def as_num(v, default=0.0):
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def as_list(v):
    """Saved fields are sometimes real lists and sometimes text like "[...]"."""
    if isinstance(v, list):
        return v
    if isinstance(v, str) and v.startswith("["):
        try:
            return ast.literal_eval(v)
        except (ValueError, SyntaxError):
            return []
    return []


def res_chip(res):
    c = RES_COLOR.get(res, "#94a3b8")
    return f'<span class="chip mono" style="color:{c}">{esc(res)}</span>'


def diff_chip(d):
    c = DIFF_COLOR.get(d, "#94a3b8")
    return f'<span class="chip" style="color:{c}">{esc(d)}</span>'


def ring(pct, color, size=150):
    dash = 440
    off = dash * (1 - pct)
    return f"""
    <svg class="ring" width="{size}" height="{size}" viewBox="0 0 160 160">
      <circle cx="80" cy="80" r="70" stroke="#1f2937" stroke-width="14" fill="none"/>
      <circle class="fg" cx="80" cy="80" r="70" stroke="{color}" stroke-width="14" fill="none"
        stroke-linecap="round" stroke-dasharray="{dash}" stroke-dashoffset="{off:.1f}"
        transform="rotate(-90 80 80)" style="filter: drop-shadow(0 0 6px {color});"/>
      <g class="orbit"><circle cx="80" cy="10" r="5" fill="#ffd166" style="filter: drop-shadow(0 0 6px #ffd166)"/></g>
      <text x="80" y="90" text-anchor="middle" font-size="30" font-weight="800" fill="#e5e7eb">{pct:.0%}</text>
    </svg>"""


CASES = load_cases()
RESULTS = load_results()

# ---------- navbar ----------
LOGO_B64 = base64.b64encode(LOGO_FILE.read_bytes()).decode() if LOGO_FILE.exists() else ""

with st.container(key="nav"):
    n1, n2, n3 = st.columns([1.3, 2.6, 1.1])
    logo = f'<img src="data:image/png;base64,{LOGO_B64}">' if LOGO_B64 else "📦"
    n1.markdown(f'<div class="brand">{logo}<span>TeamFlow</span><small>by Rebase</small></div>', unsafe_allow_html=True)
    page = n2.radio("Go to", ["Overview", "Case replay", "Tools and faults", "Architectures"],
                    horizontal=True, label_visibility="collapsed")
    n3.markdown('<span class="livepill"><i></i>Replay · no AI calls</span>', unsafe_allow_html=True)


def hero(eyebrow, words, sub, as_html=False):
    """Big serif headline. Words wrapped in *stars* get a soft gradient. Each word rises in, one after another."""
    parts = []
    for i, w in enumerate(words.split()):
        gold = w.startswith("*")
        w = w.strip("*")
        parts.append(f'<span class="w{" gold" if gold else ""}"><span style="animation-delay:{.15 + i * .08:.2f}s'
                     f'">{esc(w)}</span></span>')
    markup = (f'<div class="hero"><span class="eyebrow">{esc(eyebrow)}</span>'
              f'<h1>{" ".join(parts)}</h1><p class="sub">{esc(sub)}</p></div>')
    if as_html:
        return markup
    show(markup)


def section(num, title):
    show(f'<div class="sec"><span class="num">{esc(num)}</span><h3>{esc(title)}</h3><span class="rule"></span></div>')


# ---------- 1. overview ----------
if page == "Overview":
    if not RESULTS:
        hero("Single-agent baseline", "One agent, five tools, *twenty-five* hard calls.", "No saved results yet.")
        show('<div class="note">results/baseline_results.json not found. Run the baseline first.</div>')
        st.stop()

    n = len(RESULTS)
    right = sum(as_bool(r["correct"]) for r in RESULTS)
    model = RESULTS[0].get("model", "?")
    avg_tools = sum(as_num(r["tool_calls"]) for r in RESULTS) / n
    avg_sec = sum(as_num(r["latency_s"]) for r in RESULTS) / n

    # intro: one dot per case flies in, settles into a ring, then lights green or red
    dots = ""
    for i, r in enumerate(RESULTS):
        c = "#34d399" if as_bool(r["correct"]) else "#f87171"
        sx = ((i * 137) % 760) - 380      # fixed "random" start spots, same every run
        sy = ((i * 89) % 480) - 240
        dots += (f'<i class="cdot" data-id="{esc(r["case_id"])}" style="--a:{i * 360 / n:.1f}deg;--sx:{sx}px;--sy:{sy}px;'
                 f'--c:{c};--d:{i * .035:.3f}s;--l:{1.1 + i * .05:.2f}s"></i>')
    head = hero("Single-agent baseline", "One agent, five tools, *twenty-five* hard calls.",
                f"Every number here is from the real baseline run on {model}, replayed with no AI calls. Each dot is one case.",
                as_html=True)
    show(f"""<div class="heroSplit">{head}
      <div class="orb">{dots}<div class="core"><div class="n"><span class="cnt" style="--to:{right}"></span><i>/{n}</i></div>
      <small>cases correct</small></div></div></div>
    <div class="strip"><div><small>Accuracy</small><b>{right / n:.0%}</b></div>
      <div><small>Avg tool calls</small><b>{avg_tools:.1f}</b></div>
      <div><small>Avg seconds</small><b>{avg_sec:.1f}</b></div>
      <div><small>Model</small><b style="font-size:1.05rem">{esc(model)}</b></div></div>""")

    rows = ""
    for k, level in enumerate(["simple", "medium", "hard"]):
        lv = [r for r in RESULTS if CASES.get(r["case_id"], {}).get("difficulty") == level]
        if not lv:
            continue
        ok = sum(as_bool(r["correct"]) for r in lv)
        c = DIFF_COLOR[level]
        rows += (f'<div class="drow" style="--d:{1.8 + k * .1:.2f}s"><span class="dl"><b style="background:{c}"></b>{level}</span>'
                 f'<div class="track"><div style="width:{ok / len(lv) * 100:.0f}%;background:{c};--d:{2 + k * .12:.2f}s"></div></div>'
                 f'<span class="dv">{ok}/{len(lv)}</span></div>')
    section("01", "Accuracy by difficulty")
    show(rows)

    section("02", "Every case")
    n_fault = sum(1 for r in RESULTS if CASES.get(r["case_id"], {}).get("faults"))
    labels = {f"All {n}": "all", f"Correct {right}": "ok", f"Missed {n - right}": "miss", f"With faults {n_fault}": "fault"}
    with st.container(key="casefilter"):
        pick = labels[st.radio("Show", list(labels), horizontal=True, label_visibility="collapsed")]

    def nice(x):
        return str(x).replace("_", " ").capitalize()

    tiles = ""
    for i, r in enumerate(RESULTS):
        case = CASES.get(r["case_id"], {})
        ok = as_bool(r["correct"])
        if (pick == "ok" and not ok) or (pick == "miss" and ok) or (pick == "fault" and not case.get("faults")):
            continue
        d = case.get("difficulty", "")
        num = r["case_id"][-3:]
        bolt = '<span class="bolt">⚡ fault</span>' if case.get("faults") else ""
        ans = (f'<span class="ans">{esc(nice(r["resolution"]))}</span>' if ok else
               f'<span class="ans"><span class="bad">{esc(nice(r["resolution"]))}</span>'
               f'<span class="exp">should be <s>{esc(nice(r["expected"]))}</s></span></span>')
        tiles += f"""<div class="tile{'' if ok else ' miss'}" style="animation-delay:{i * .03:.2f}s"><span class="wm">{num}</span>
          <div class="top"><span class="cid">Case {num}</span><span class="sd" style="--c:{'#34d399' if ok else '#f87171'}"></span></div>
          <div class="meta"><b style="background:{DIFF_COLOR.get(d, '#94a3b8')}"></b>{esc(d)}{bolt}</div>{ans}
          <div class="peek">&ldquo;{esc(case.get('customer_message', ''))}&rdquo;</div></div>"""
    show('<div class="grid">' + tiles + "</div>")

    with st.expander("Table view"):
        st.dataframe([{
            "Case": r["case_id"],
            "Difficulty": CASES.get(r["case_id"], {}).get("difficulty", ""),
            "Fault": ", ".join(f"{t}: {f}" for t, f in CASES.get(r["case_id"], {}).get("faults", {}).items()) or "-",
            "Expected": r["expected"],
            "Agent said": r["resolution"],
            "Result": "✅" if as_bool(r["correct"]) else "❌",
            "Tool calls": int(as_num(r["tool_calls"])),
        } for r in RESULTS], width="stretch", hide_index=True)


# ---------- 2. case replay ----------
elif page == "Case replay":
    hero("Case replay", "Watch the agent *think,* one tool at a *time.*",
         "Pick a case. Every step below is what the agent really called and what came back.")
    if not RESULTS:
        st.error("results/baseline_results.json not found.")
        st.stop()

    by_id = {r["case_id"]: r for r in RESULTS}
    case_id = st.selectbox(
        "Pick a case",
        list(by_id),
        format_func=lambda cid: f"{cid}  {'✅' if as_bool(by_id[cid]['correct']) else '❌'}  "
                                f"({CASES.get(cid, {}).get('difficulty', '')})",
    )
    r = by_id[case_id]
    case = CASES.get(case_id, {})
    ok = as_bool(r["correct"])

    faults_html = "".join(
        f'<span class="chip fault" style="margin-right:8px">⚡ {esc(t)} → {esc(f)}</span>'
        for t, f in case.get("faults", {}).items()
    )
    show(f"""
    <div style="margin:6px 0 4px">{diff_chip(case.get('difficulty', ''))} {faults_html}</div>
    <div class="label" style="margin-top:12px">Customer message</div>
    <div class="msg">💬 {esc(case.get('customer_message', ''))}</div>
    <div class="row" style="margin-top:16px">
      <div class="card" style="animation-delay:.1s"><div class="label">Expected</div>
        <div style="margin-top:10px">{res_chip(r['expected'])}</div></div>
      <div class="card" style="animation-delay:.2s"><div class="label">Agent decided</div>
        <div style="margin-top:10px">{res_chip(r['resolution'])}</div></div>
      <div class="card" style="animation-delay:.3s;border-color:{GOOD if ok else BAD}">
        <div class="label">Result</div>
        <div class="verdict" style="color:{GOOD if ok else BAD}">{'✅ Correct' if ok else '❌ Wrong'}</div></div>
      <div class="card" style="animation-delay:.4s"><div class="label">Tool calls · seconds</div>
        <div class="big" style="font-size:1.5rem">{int(as_num(r['tool_calls']))} · {as_num(r['latency_s']):.1f}s</div></div>
    </div>""")

    trace = as_list(r.get("trace"))
    steps = ""
    for i, step in enumerate(trace, 1):
        out = step.get("output", {})
        tool = step.get("tool", "?")
        if tool == "submit_resolution":
            c, status = "#a78bfa", "final answer"
        elif out.get("ok"):
            c, status = GOOD, "ok"
        else:
            c, status = WARN, out.get("error", {}).get("type", "error")
        body = json.dumps(out if tool != "submit_resolution" else step.get("input", {}), indent=1)
        steps += f"""
        <div class="step" style="--c:{c};animation-delay:{i * .25:.2f}s">
          <div class="card">
            <div style="display:flex;justify-content:space-between;align-items:center;gap:8px">
              <span class="tool">{i}. {esc(tool)}</span>
              <span class="chip" style="color:{c}">{esc(status)}</span></div>
            <div class="mono" style="color:#94a3b8;font-size:.78rem;margin-top:4px">input {esc(json.dumps(step.get('input', {})))[:160]}</div>
            <div class="code">{pre(body)}</div>
          </div></div>"""
    section("01", "Tool calls, step by step")
    show(
         (f'<div class="timeline">{steps}</div>' if steps else "<p>No tool calls were saved for this case.</p>"))

    unresolved = as_list(r.get("unresolved"))
    show(f"""
    <div class="row" style="margin-top:10px">
      <div class="card"><div class="label">Agent's reasoning</div>
        <p style="margin-top:8px">{esc(r.get('reasoning', ''))}</p>
        {'<p style="color:#fbbf24">Unresolved: ' + esc('; '.join(map(str, unresolved))) + '</p>' if unresolved else ''}</div>
      <div class="card"><div class="label">Why the expected answer is right</div>
        <p style="margin-top:8px">{esc(case.get('why', ''))}</p></div>
    </div>""")


# ---------- 3. tools and faults ----------
elif page == "Tools and faults":
    hero("Tools and fault injection", "Break the tools *on purpose.*",
         "Runs the real simulated tools on local data. Pick a fault and watch what the agent has to deal with.")

    from tools import faults
    from tools.get_order import get_order
    from tools.get_shipment_status import get_shipment_status
    from tools.get_payment_record import get_payment_record
    from tools.check_inventory import check_inventory
    from tools.check_return_policy import check_return_policy

    faults.set_latency(0)

    c1, c2 = st.columns([1, 1])
    tool = c1.selectbox("Tool", [
        "get_order", "get_shipment_status", "get_payment_record",
        "check_inventory", "check_return_policy",
    ])
    with c2.container(key="faultpick"):
        st.markdown('<div class="label" style="margin-bottom:6px">Fault</div>', unsafe_allow_html=True)
        fault = st.radio("Fault", ["none", "timeout", "server_error", "incomplete"], horizontal=True)

    if tool in ("get_order", "get_shipment_status", "get_payment_record"):
        order_id = st.text_input("order_id", "ORD-1001")
        call = {"get_order": get_order, "get_shipment_status": get_shipment_status,
                "get_payment_record": get_payment_record}[tool]
        run = lambda: call(order_id)
    elif tool == "check_inventory":
        sku = st.text_input("sku", "SKU-HEAD-01")
        run = lambda: check_inventory(sku)
    else:
        category = st.text_input("item_category", "electronics")
        delivered = st.checkbox("Item was delivered", value=True)
        days = st.number_input("days_since_delivery", 0, 400, 2) if delivered else None
        reason = st.selectbox("reason", ["damaged", "defective", "wrong_item",
                                         "change_of_mind", "not_received"])
        run = lambda: check_return_policy(category, days, reason)

    if st.button("▶ Call tool"):
        faults.clear_faults()
        if fault != "none":
            faults.set_fault(tool, fault)
        try:
            result = run()
        finally:
            faults.clear_faults()
        if result.get("ok") and fault == "incomplete":
            c, title, note = WARN, "ok: true … but half the fields are missing", \
                "Incomplete is the hardest fault: it looks like a success."
        elif result.get("ok"):
            c, title, note = GOOD, "ok: true", "Normal answer."
        else:
            c, title, note = BAD, f"ok: false ({result.get('error', {}).get('type')})", \
                "The agent must notice this and retry or escalate."
        show(f"""
        <div class="card" style="border-left:5px solid {c};margin-top:10px">
          <div class="verdict" style="color:{c};font-size:1.3rem">{esc(title)}</div>
          <div style="color:#94a3b8">{esc(note)}</div>
          <div class="code" style="max-height:none;font-size:.82rem">{pre(json.dumps(result, indent=2))}</div>
        </div>""")


# ---------- 4. architectures ----------
else:
    hero("Four architectures", "Same tools. Four ways to *organise* the *agents.*",
         "Every decision is a recommendation a human approves.")

    def node(name, c, d):
        return f'<span class="node" style="--c:{c};animation-delay:{d:.2f}s">{esc(name)}</span>'

    arrow = '<svg class="arrow" viewBox="0 0 26 10"><line x1="0" y1="5" x2="19" y2="5"/><polygon points="19,1 26,5 19,9"/></svg>'
    specs = {
        "Single": [("Single agent · all 5 tools", "#38bdf8")],
        "Sequential": [(n, "#a78bfa") for n in ["Order", "Shipping", "Policy", "Inventory", "Payment"]]
                      + [("Reviewer", "#fbbf24"), ("Verifier", "#22c55e")],
        "Parallel": [("5 specialists at once", "#a78bfa"), ("Reviewer", "#fbbf24"), ("Verifier", "#22c55e")],
        "Hybrid": [("Order", "#38bdf8"), ("4 checks in parallel", "#a78bfa"),
                   ("Reviewer", "#fbbf24"), ("Verifier", "#22c55e")],
    }
    cards = ""
    for k, (mode, nodes) in enumerate(specs.items()):
        flow = arrow.join(node(n, c, .2 + k * .15 + j * .1) for j, (n, c) in enumerate(nodes))
        cards += f"""<div class="card reveal" style="margin-bottom:12px;animation-delay:{k * .15:.2f}s">
          <div class="label">{esc(mode)}</div><div class="flow">{flow}</div></div>"""
    show(cards)

    section("01", "Benchmark results")
    if BENCH_FILE.exists():
        with open(BENCH_FILE, encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        cases_used = sorted({r["case"] for r in rows})
        if cases_used and not all(c in CASES for c in cases_used):
            show(f'<div class="note">⚠️ These results use {len(cases_used)} separate benchmark cases '
                 f'({esc(", ".join(cases_used[:3]))}…), not the 25 cases in data/cases.json.</div>')
        out = ""
        for k, m in enumerate(sorted({r["mode"] for r in rows})):
            mr = [r for r in rows if r["mode"] == m]
            ok = sum(as_bool(r["correct"]) for r in mr)
            p = ok / len(mr)
            c = GOOD if p >= .8 else (WARN if p >= .5 else BAD)
            out += f"""<div class="card" style="animation-delay:{k * .12:.2f}s">
              <div class="label">{esc(m)}</div><div class="big" style="color:{c}">{p:.0%}</div>
              <div class="bar"><div style="width:{p * 100:.0f}%;background:{c}"></div></div>
              <div style="color:#94a3b8;margin-top:8px">{len(mr)} cases ·
                {sum(as_num(r['seconds']) for r in mr) / len(mr):.1f}s avg ·
                {sum(as_num(r['tool_calls']) for r in mr) / len(mr):.1f} tool calls ·
                {sum(as_num(r['llm_calls']) for r in mr) / len(mr):.1f} AI calls</div></div>"""
        show('<div class="row">' + out + "</div>")
        with st.expander("Every row"):
            st.dataframe(rows, width="stretch", hide_index=True)
    else:
        st.caption("eval/results.csv not found. Run: python -m eval.benchmark")