"""Surprise Sandwich: Claude vs. Cheese Shop experts.  Run with:  streamlit run app.py"""
import html
import importlib
import json
import os
import random
import re
import time
from datetime import date

import pandas as pd
import plotly.graph_objects as go  # type: ignore[reportMissingImports]
import streamlit as st  # type: ignore[reportMissingImports]

import gallery
import generator as g
import profiles
import sprites

# Streamlit reruns this file on every click but keeps the helper modules it already imported, even after their files
# change (on Streamlit Cloud after a push, or after a local edit), so new app.py code could run against old helpers.
# Reload a helper the first time this runs in a process and whenever its file has changed since. Reloading updates the
# module in place, so modules that import each other (profiles uses gallery and generator) all see the new code.
for _mod in (g, gallery, profiles, sprites):
    _mtime = os.path.getmtime(_mod.__file__)
    if getattr(_mod, "_loaded_mtime", None) != _mtime:
        importlib.reload(_mod)
        _mod._loaded_mtime = _mtime

sprites.set_categories(g.load_ingredients("claude"))
st.set_page_config(page_title="Surprise Sandwich", page_icon=sprites.icon_image("ciabatta"), layout="centered")

# Look and feel copied from web/prototype.html: deli-tile floor, ink-bordered pixel panels with hard shadows,
# Jersey 10 for headings and buttons, VT323 for text (both pixel fonts, easier to read than the prototype's). Colors also set in .streamlit/config.toml.
INK, PANEL, PANEL_2, TILE_2, MUTED = "#2b2140", "#fffdf6", "#f3efe2", "#bcdcc9", "#6b6180"
MUSTARD, KETCHUP, PICKLE, CLAUDE = "#f2b632", "#e0533d", "#4f9a45", "#d97757"
st.markdown("""
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Jersey+10&family=VT323&display=swap">
<style>
:root {
  --tile: #cfe6d8; --tile-2: #bcdcc9; --ink: #2b2140; --panel: #fffdf6; --panel-2: #f3efe2;
  --mustard: #f2b632; --ketchup: #e0533d; --pickle: #4f9a45; --muted: #6b6180; --claude: #d97757;
  --display: "Jersey 10", ui-monospace, Menlo, monospace;
  --body: "VT323", ui-monospace, Menlo, monospace;
}
/* floor + one centered panel */
.stApp { background: var(--tile) repeating-conic-gradient(var(--tile-2) 0 25%, var(--tile) 0 50%) 0 0 / 48px 48px; color: var(--ink); }
[data-testid="stHeader"] { background: transparent; }
[data-testid="stMainBlockContainer"], .block-container {
  background: var(--panel); border: 4px solid var(--ink); box-shadow: 6px 6px 0 var(--ink);
  padding: 28px 28px 36px !important; margin-top: 48px; margin-bottom: 48px; max-width: 860px; }
/* type */
.stApp, .stApp p, .stApp li, .stApp label, .stApp input, .stApp textarea, .stApp button,
[data-testid="stMarkdownContainer"], [data-testid="stCaptionContainer"], [data-baseweb="select"] {
  font-family: var(--body) !important; color: var(--ink); font-variant-ligatures: none; }
.stApp p, .stApp li, [data-testid="stMarkdownContainer"] { font-size: 20px; line-height: 1.35; }
.stApp h1, .stApp h2, .stApp h3, .stApp h4 {
  font-family: var(--display) !important; font-weight: 400 !important; color: var(--ink) !important;
  letter-spacing: 0.03em; line-height: 1.15 !important; }
/* VT323 has no bold, so bold text (e.g. the About tab's "Research question:" labels) uses the heading font */
.stApp strong, .stApp b { font-family: var(--display) !important; font-weight: 400; font-size: 1.1em; letter-spacing: 0.03em; }
.stApp h1 { font-size: 44px !important; }
.stApp h2 { font-size: 30px !important; }
.stApp h3 { font-size: 24px !important; }
.stApp h4 { font-size: 22px !important; }
[data-testid="stCaptionContainer"], .muted { color: var(--muted) !important; font-size: 19px; }
/* tabs look like the prototype's nav */
/* older Streamlit uses baseweb tabs; 1.68 uses role=tablist/tab with a SelectionIndicator underline */
.stTabs :is([data-baseweb="tab-list"], [role="tablist"]) { gap: 10px; border: 0 !important; box-shadow: none !important;
  flex-wrap: wrap; overflow: visible; padding: 0 6px 6px 0; }
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"], .stTabs .react-aria-SelectionIndicator { display: none !important; }
.stTabs [role="tablist"]::after, [data-testid^="stTabsScroll"] { display: none !important; }
.stTabs :is([data-baseweb="tab"], [role="tab"]) { font-family: var(--display) !important; font-size: 20px; color: var(--ink);
  padding: 10px 12px; height: auto; border: 3px solid var(--ink); background: var(--panel); box-shadow: 3px 3px 0 var(--ink); }
.stTabs :is([data-baseweb="tab"], [role="tab"]) p { font-family: var(--display) !important; font-size: 20px; letter-spacing: 0.03em; }
.stTabs :is([data-baseweb="tab"], [role="tab"])[aria-selected="true"] { background: var(--mustard); }
/* buttons */
.stButton button, [data-testid="stFormSubmitButton"] button {
  font-family: var(--display) !important; color: var(--ink) !important; background: var(--mustard) !important;
  border: 3px solid var(--ink) !important; border-radius: 0 !important; box-shadow: 4px 4px 0 var(--ink); padding: 12px 16px; }
.stButton button p, [data-testid="stFormSubmitButton"] button p { font-family: var(--display) !important; font-size: 22px; letter-spacing: 0.03em; }
/* Streamlit 1.68 cuts long button labels off with "…"; wrap them instead (e.g. "Rate my 3 ingredients" in the narrow plate column) */
.stButton button *, [data-testid="stFormSubmitButton"] button * { white-space: normal !important; overflow: visible !important;
  text-overflow: clip !important; line-height: 1.15; }
.stButton button:hover, [data-testid="stFormSubmitButton"] button:hover { transform: translate(-1px, -1px); box-shadow: 5px 5px 0 var(--ink); }
.stButton button:active, [data-testid="stFormSubmitButton"] button:active { transform: translate(3px, 3px); box-shadow: 1px 1px 0 var(--ink); }
/* inputs, forms, expanders, metrics, alerts: square ink borders */
[data-baseweb="input"], [data-baseweb="textarea"], [data-baseweb="select"] > div, [data-testid="stDateInput"] [data-baseweb="input"] {
  border: 3px solid var(--ink) !important; border-radius: 0 !important; background: var(--panel) !important; }
[data-testid="stForm"], [data-testid="stExpander"] details, [data-testid="stFileUploaderDropzone"] {
  border: 3px solid var(--ink) !important; border-radius: 0 !important; background: var(--panel-2); }
[data-testid="stMetric"] { background: var(--panel-2); border: 3px solid var(--ink); padding: 12px 14px; }
[data-testid="stMetricLabel"] p { font-size: 19px; color: var(--muted) !important; }
[data-testid="stMetricValue"] { font-family: var(--display) !important; font-size: 36px; color: var(--ink); }
[data-testid="stAlert"] > div { border: 3px solid var(--ink); border-radius: 0; color: var(--ink); }
[data-baseweb="tag"] { background: var(--mustard) !important; border: 2px solid var(--ink); border-radius: 0 !important; }
[data-baseweb="tag"] span { color: var(--ink) !important; font-family: var(--body); }
hr { border-color: var(--ink) !important; border-top-width: 3px !important; }
/* sandwich cards + ingredient chips */
.card { background: var(--panel); border: 4px solid var(--ink); box-shadow: 6px 6px 0 var(--ink); padding: 16px 18px; margin: 4px 6px 16px 0; }
.card h4 { margin: 0 0 8px 0; }
.card p { margin: 6px 0 0; }
.tag { display: inline-block; background: var(--panel-2); color: var(--ink); border: 2px solid var(--ink);
       padding: 2px 8px; margin: 3px 4px 3px 0; font-size: 19px; }
.tag.bread { background: #f1d9a8; } .tag.protein { background: #f6c9c0; } .tag.cheese { background: #fbe7a6; }
.tag.condiment { background: #f7d2b2; } .tag.produce { background: #cfe8c3; }
.hero-sub { color: var(--muted); font-size: 20px; }
/* build -> rate -> shape flow (same pieces as the prototype) */
.stages { display: grid; grid-template-columns: repeat(5, 1fr); gap: 6px; margin: 4px 0 14px; }
.stage { font-family: var(--display); font-size: 18px; line-height: 1.1; letter-spacing: 0.03em; padding: 8px; border: 3px solid var(--ink);
         background: var(--panel-2); color: var(--muted); }
.stage.on { background: var(--mustard); color: var(--ink); }
.stage.done { background: var(--pickle); color: var(--panel); }
[data-testid="stButtonGroup"] button { font-family: var(--body) !important; border: 3px solid var(--ink) !important;
  border-radius: 0 !important; background: var(--panel) !important; color: var(--ink) !important; }
[data-testid="stButtonGroup"] button p { font-size: 19px; }
[data-testid="stButtonGroup"] button[kind="pillsActive"], [data-testid="stBaseButton-pillsActive"],
[data-testid="stButtonGroup"] button:is([aria-pressed="true"], [aria-checked="true"]) {
  background: var(--mustard) !important; box-shadow: inset 0 0 0 2px var(--panel); }
.plate { background: var(--panel-2); border: 4px solid var(--ink); box-shadow: 4px 4px 0 var(--ink); padding: 14px; margin-bottom: 14px; }
.picklist { list-style: none; padding: 0; margin: 8px 0 0; display: grid; gap: 4px; }
.picklist li { display: flex; justify-content: space-between; gap: 8px; border-bottom: 2px dotted var(--tile-2); font-size: 19px; }
.picklist li span:first-child { color: var(--muted); }
.picklist li span:last-child { text-align: right; }
.spread { display: flex; flex-wrap: wrap; gap: 10px; align-items: center; justify-content: space-between; }
.pips { display: flex; gap: 6px; }
.pip { width: 16px; height: 16px; border: 3px solid var(--ink); background: var(--panel); display: inline-block; }
.pip.done { background: var(--pickle); } .pip.on { background: var(--mustard); }
.rate-hero { display: grid; justify-items: start; gap: 10px; padding-top: 8px; }
.compare { background: var(--panel-2); border: 3px solid var(--ink); padding: 12px 14px; margin: 8px 0 12px; }
.compare .legend { display: flex; gap: 14px; margin-bottom: 6px; font-size: 19px; }
.compare .legend span::before { content: ""; display: inline-block; width: 12px; height: 12px; margin-right: 6px;
  border: 2px solid var(--ink); vertical-align: -1px; }
.compare .legend .you::before { background: var(--mustard); } .compare .legend .cl::before { background: var(--claude); }
.cmp-row { display: grid; grid-template-columns: 80px 1fr 70px; gap: 10px; align-items: center; font-size: 19px; }
.cmp-row .bars { display: grid; gap: 3px; }
.cmp-row .bar { height: 9px; background: var(--panel); border: 2px solid var(--ink); }
.cmp-row .bar i { display: block; height: 100%; background: var(--mustard); }
.cmp-row .bar.c i { background: var(--claude); }
.compare p { margin-top: 8px; }
[data-testid="stImage"] img { border: 3px solid var(--ink); }
/* pixel sprites (same art as the prototype) */
img.sprite { image-rendering: pixelated; image-rendering: crisp-edges; display: inline-block; max-width: 100%; }
@keyframes bob { 50% { transform: translateY(-6px); } }
.hero { display: grid; grid-template-columns: auto 1fr; gap: 20px; align-items: center; margin-bottom: 10px; }
.hero h1 { margin: 0 0 6px !important; padding: 0 !important; }
.hero [data-testid="stHeaderActionElements"] { display: none; }   /* Streamlit's heading link icon wrapped onto its own line */
@media (max-width: 640px) { .hero { grid-template-columns: 1fr; gap: 10px; } .stApp .hero h1 { font-size: 34px !important; }
  .hero-stack img.sprite { width: 60px; } }   /* five 84 px icons don't fit across a phone */
.hero-stack { display: flex; gap: 6px; align-items: flex-end; }
.hero-stack img { animation: bob 1.2s steps(2) infinite; }
.hero-stack img:nth-child(2) { animation-delay: .2s; } .hero-stack img:nth-child(3) { animation-delay: .4s; }
.hero-stack img:nth-child(4) { animation-delay: .6s; } .hero-stack img:nth-child(5) { animation-delay: .8s; }
img.bob { animation: bob 1s steps(2) infinite; }
/* older Streamlit renders pills in a baseweb button-group; 1.68 uses a role=toolbar (multi) or radiogroup (single) that scrolls sideways, so wrap it */
[data-testid="stButtonGroup"] :is([role="toolbar"], [role="radiogroup"]) { flex-wrap: wrap; overflow: visible; }
[data-testid="stButtonGroup"] :is([data-baseweb="button-group"], [role="toolbar"], [role="radiogroup"]) > button { display: flex; align-items: center; flex-direction: column; gap: 4px;
  min-width: 104px; min-height: 88px; padding: 8px 6px !important; }
[data-testid="stButtonGroup"] :is([data-baseweb="button-group"], [role="toolbar"], [role="radiogroup"]) > button::before { content: ""; width: 44px; height: 37px;
  background: center / contain no-repeat; image-rendering: pixelated; }
[data-testid="stButtonGroup"] :is([data-baseweb="button-group"], [role="toolbar"], [role="radiogroup"]) > button:hover::before { animation: bob .5s steps(2) infinite; }
.plate-stack { display: flex; justify-content: center; align-items: flex-end; min-height: 190px; margin: 10px 0;
  border-bottom: 10px solid var(--ink); padding-bottom: 2px; }
.card { display: grid; grid-template-columns: auto 1fr; column-gap: 16px; }
.card > * { grid-column: 2; } .card .card-pic { grid-column: 1; grid-row: 1 / span 6; align-self: center; }
.tag img.sprite { vertical-align: -3px; margin-right: 4px; }
/* gallery and likes tiles */
.gtile { background: var(--panel); border: 3px solid var(--ink); box-shadow: 4px 4px 0 var(--ink); padding: 8px; margin: 0 4px 10px 0; }
.gpic { aspect-ratio: 1; overflow: hidden; border: 2px solid var(--ink); background: var(--panel-2);
  display: flex; align-items: center; justify-content: center; }
.gpic img.photo { width: 100%; height: 100%; object-fit: cover; display: block; }
.gname { font-family: var(--display); font-size: 20px; letter-spacing: 0.03em; line-height: 1.1; margin-top: 6px; }
.gmeta, .gings { font-size: 17px; line-height: 1.2; }
.gmeta { color: var(--muted); }
.thinking { display: flex; gap: 14px; align-items: center; padding: 14px; background: var(--panel-2); border: 3px solid var(--ink); margin: 10px 0; }
.thinking .hop { display: flex; gap: 8px; }
.thinking .hop img { animation: bob .6s steps(2) infinite; }
.thinking .hop img:nth-child(2) { animation-delay: .15s; } .thinking .hop img:nth-child(3) { animation-delay: .3s; }
</style>
""", unsafe_allow_html=True)
st.markdown(f"<style>{sprites.size_css()}</style>", unsafe_allow_html=True)

HERO = "".join(sprites.icon(n, 84) for n in ["baguette", "prosciutto", "comte", "fig jam", "arugula"])
st.markdown(f"<div class='hero'><div class='hero-stack'>{HERO}</div><div><h1>Surprise Sandwich</h1>"
            "<span class='hero-sub'>Can an AI capture the St. Paul Cheese Shop's expert instincts? "
            "COMP440 · Collective Intelligence · Macalester College</span></div></div>", unsafe_allow_html=True)

claude_ing = g.load_ingredients("claude")
expert_ing = g.load_ingredients("expert")
HAS_EXPERT = expert_ing is not None
expert_view = expert_ing if HAS_EXPERT else claude_ing
menu = g.load_menu()
descriptions = g.load_descriptions()
STARS = ["⭐", "⭐⭐", "⭐⭐⭐", "⭐⭐⭐⭐", "⭐⭐⭐⭐⭐"]


# ---------------- helpers ----------------
@st.cache_data(ttl=60, show_spinner=False)
def load_gallery():
    return gallery.load()


def sandwich_card(title, bread, items, ing, subtitle="", body=""):
    by_cat = {c: [] for c in g.CATEGORIES}
    for i in items:
        cat = ing.loc[i, "category"] if i in ing.index else "other"
        by_cat.setdefault(cat, []).append(i)
    tags = "".join(f"<span class='tag {c}'>{sprites.icon(i, 18) if c in g.CATEGORIES else ''}{i}</span>"
                   for c in by_cat for i in by_cat[c])
    pic = sprites.sandwich(bread if bread in ing.index else "ciabatta", items, 120)   # menu bread -> ciabatta, like the prototype
    st.markdown(
        f"<div class='card'><div class='card-pic'>{pic}</div><h4>{title}</h4>"
        f"{f'<div class=muted>{subtitle}</div>' if subtitle else ''}"
        f"<p><b>Bread:</b> {bread}</p><p>{tags}</p>"
        f"{f'<p>{body}</p>' if body else ''}</div>", unsafe_allow_html=True)


def radar(series, rmax=3, key=None):
    fig = go.Figure()
    labels = [d.capitalize() for d in g.DIMS]
    for name, vals, color in series:
        v = [None if pd.isna(x) else x for x in vals]   # no score for a flavor: skip that point
        fig.add_trace(go.Scatterpolar(r=v + v[:1], theta=labels + labels[:1], name=name, connectgaps=True,
                                      line=dict(color=color, width=3), fill="toself", opacity=0.55))
    grid = dict(gridcolor=TILE_2, linecolor=INK, tickfont=dict(color=MUTED))
    fig.update_layout(polar=dict(bgcolor=PANEL_2, radialaxis=dict(range=[0, rmax], tickvals=list(range(0, rmax + 1, 1 if rmax <= 3 else 2)), **grid),
                                 angularaxis=dict(gridcolor=TILE_2, linecolor=INK, tickfont=dict(color=INK, size=14))),
                      font=dict(family="VT323, monospace", color=INK, size=18),
                      paper_bgcolor="rgba(0,0,0,0)", margin=dict(l=40, r=40, t=30, b=30),
                      legend=dict(orientation="h", y=-0.12), height=440)
    st.plotly_chart(fig, key=key)  # fills the column by default


def bread_for_menu(kind):
    return "country white (melt)" if kind == "melt" else "ciabatta or baguette"


# ---------- "build your flavor persona" flow, same steps as web/prototype.html ----------
STAGES = [("build", "1 · Build"), ("rate_ing", "2 · Rate"), ("shape", "3 · Shape"),
          ("taste", "4 · Taste test"), ("reveal", "5 · Reveal")]
PICK_CATS = [("bread", "Bread", "pick 1", "single"), ("protein", "Protein", "optional: pick none, 1 or more", "multi"),
             ("cheese", "Cheese", "optional: pick none or 1", "single"),
             ("condiment", "Condiments", "optional: pick as many as you like", "multi"),
             ("produce", "Produce", "optional: pick as many as you like", "multi")]
HINTS = {"acidic": "tangy, sour", "spicy": "heat, bite", "umami": "savory, meaty", "fatty": "rich"}


def tracker(stage):
    at = [k for k, _ in STAGES].index(stage)
    cells = "".join(f"<div class='stage {'on' if i == at else 'done' if i < at else ''}'>{label}</div>"
                    for i, (_, label) in enumerate(STAGES))
    st.markdown(f"<div class='stages'>{cells}</div>", unsafe_allow_html=True)


def picked_items(ss):
    """The user's favorite sandwich, bread first, in rating order."""
    out = []
    for key, *_ in PICK_CATS:
        v = ss.get(f"pick_{key}")
        out += [v] if isinstance(v, str) else list(v or [])
    return out


def compare_bars(name, mine):
    """You vs. Claude on one ingredient, both on the 0-10 scale (prototype's lock-in reveal)."""
    rows, gaps = [], []
    for d in g.DIMS:
        cl = round(float(claude_ing.loc[name, d]) * 10 / 3, 1)
        gaps.append((abs(mine[d] - cl), d, mine[d], cl))
        rows.append(f"<div class='cmp-row'><span>{d.capitalize()}</span><div class='bars'>"
                    f"<div class='bar'><i style='width:{mine[d] * 10}%'></i></div>"
                    f"<div class='bar c'><i style='width:{cl * 10}%'></i></div></div>"
                    f"<span class='muted'>{mine[d]} / {cl:g}</span></div>")
    gap, d, me, cl = max(gaps)
    note = (f"You and Claude taste {name} almost the same way." if gap < 2 else
            f"Biggest gap: you rated {name} {me} for {d}, Claude rated it {cl:g}. "
            "Your ratings are the ones used for your sandwich.")
    st.markdown("<div class='compare'><div class='legend'><span class='you'>You</span>"
                f"<span class='cl'>Claude</span></div>{''.join(rows)}<p>{note}</p></div>", unsafe_allow_html=True)


def my_tables(p):
    """Claude's and the experts' score tables with your own ratings swapped in for every ingredient you rated."""
    r = p.get("ingredient_ratings", {})
    return g.with_ratings(claude_ing, r), g.with_ratings(expert_view, r)


def reset_round(ss):
    for k in [k for k in ss.keys() if k.startswith(("pick_", "r_", "shape_", "about_"))] + [
            "stage", "persona", "agent", "expert", "metrics", "agent_is_a", "rate_a", "rate_b",
            "rate_idx", "locked", "target", "order", "about", "round_id"]:
        ss.pop(k, None)


def tile_html(pic, title, meta, ings):
    """One square tile for the Gallery and Likes grids (all text already escaped)."""
    return (f"<div class='gtile'><div class='gpic'>{pic}</div><div class='gname'>{title}</div>"
            f"<div class='gmeta'>{meta}</div><div class='gings'>{ings}</div></div>")


def load_profile(name):
    """Load the saved taste profile for this name into the session (a blank one if it's new)."""
    ss = st.session_state
    try:
        doc, sha = profiles.load(name)
        ss.profile_note = ""
    except Exception as e:
        doc, sha = profiles.blank(name), None
        ss.profile_note = f"Couldn't load a saved profile for {name}, so this starts fresh: {e}"
    if ss.get("profile_doc", {}).get("slug") != doc["slug"]:
        ss.ing_ratings = dict(doc.get("ing_ratings", {}))   # someone else's session: start from their own ratings
    ss.profile_doc, ss.profile_sha, ss.profile_name = doc, sha, doc["name"]


def save_profile():
    ss = st.session_state
    if not gallery.can_post():
        ss.profile_note = "Your profile only lasts this visit here: saving it needs GITHUB_TOKEN."
        return
    try:
        ss.profile_sha = profiles.save(ss.profile_doc, ss.profile_sha)
        ss.profile_note = ""
    except Exception as e:
        ss.profile_note = f"Couldn't save your profile: {e}"


def liked_profile(items, table):
    """A sandwich's flavor profile on the 0-10 scale profiles use (a flavor none of its ingredients has: 0)."""
    return {d: round(float(v) * 10 / 3, 1) if v == v else 0.0 for d, v in zip(g.DIMS, g.profile(items, table))}


LIKE_DEBOUNCE_S = 3


def toggle_and_save(entry):
    """Like or unlike, with a spinner while it saves to GitHub. Another tap on the same sandwich within a few
    seconds is ignored, so an impatient double tap doesn't undo the like."""
    ss = st.session_state
    last = ss.setdefault("like_times", {})
    if time.time() - last.get(entry["id"], 0) < LIKE_DEBOUNCE_S:
        return
    with st.spinner("Saving…"):
        liked = profiles.toggle_like(ss.profile_doc, entry)
        save_profile()
    last[entry["id"]] = time.time()   # counted from when the save finished, when a queued second tap arrives
    name = entry.get("name") or "that sandwich"
    ss.like_toast = (("♥ Liked " + name + ": it now nudges your taste profile." if liked else "Unliked " + name + ".")
                     + (" It isn't saved for next time, though: see the warning." if ss.get("profile_note") else ""))
    st.rerun()


def like_button(entry, key):
    doc = st.session_state.profile_doc
    liked = any(l["id"] == entry["id"] for l in doc["likes"])
    if st.button("♥ Liked" if liked else "♡ Like", key=key, type="primary" if liked else "secondary"):
        toggle_and_save(entry)


def like_summary(doc):
    n = len(doc["likes"])
    return (f"{n} liked sandwich{'' if n == 1 else 'es'}: likes add 5% weight each to your taste profile, "
            f"up to 30% (now {profiles.like_weight(n):.0%}).")


KIND_LABEL = {"claude": "Claude's surprise", "menu": "Cheese Shop menu"}


# ---------------- tabs ----------------
if toast := st.session_state.pop("like_toast", None):   # set by toggle_and_save just before its rerun
    st.toast(toast)
tab3, tab1, tab5, tab2, tab4 = st.tabs(["About", "Surprise me", "Your likes", "Log a real surprise sandwich",
                                       "Gallery"])  # About first, open on load

# ===== TAB 1: blind agent vs expert =====
with tab1:
    ss = st.session_state
    ss.setdefault("stage", "build")
    ss.setdefault("ing_ratings", {})   # your 0-10 ratings, kept between rounds like the prototype
    tracker(ss.stage)

    if ss.stage == "build":
        st.markdown("## Build it. Rate it. Get surprised.")
        st.markdown("Make your favorite sandwich from the Cheese Shop line, tell us how each layer tastes, then "
                    "shape the flavor you're after. **The goal is a surprise sandwich:** the AI agent builds you one "
                    "by the menu's rule (1 bread, 1 protein, 1 cheese, plus condiments and produce), and you taste-test "
                    "it blind against the staff-designed menu sandwich closest to your taste.")
        st.text_input("Your name", key="name", value=ss.get("profile_name", ""),
                      placeholder="saves your taste profile and likes for next time")
        st.caption("Use the same name next time to pick up your taste profile and likes. Profiles are saved "
                   "publicly under your name.")
        left, right = st.columns([3, 1.9], gap="large")   # wide enough for the 240 px plate sandwich
        st.markdown("<style>" + "".join(sprites.pill_css(f"pick_{k}", list(claude_ing[claude_ing.category == k].index))
                                        for k, *_ in PICK_CATS) + "</style>", unsafe_allow_html=True)
        with left:
            for key, label, hint, mode in PICK_CATS:
                st.markdown(f"### {label} <span class='muted' style='font-family:var(--body)'>{hint}</span>",
                            unsafe_allow_html=True)
                st.pills(label, list(claude_ing[claude_ing.category == key].index), selection_mode=mode,
                         key=f"pick_{key}", label_visibility="collapsed")
            with st.expander("A bit more about you (optional)"):
                st.text_input("Ingredients you hate (comma-separated)", key="about_hates")
                st.text_input("Dietary restrictions", key="about_diet", placeholder="e.g. vegetarian, no pork")
                st.slider("How adventurous are you?", 1, 5, 3, key="about_adv",
                          help="1 = stick to what I know · 5 = surprise me with anything")
        with right:
            items = picked_items(ss)
            rows = "".join(f"<li><span>{label}</span><span>"
                           f"{', '.join([v] if isinstance(v := ss.get(f'pick_{key}'), str) else list(v or [])) or '—'}"
                           "</span></li>" for key, label, *_ in PICK_CATS)
            stack = (sprites.sandwich(items[0], items[1:], 240) if ss.get("pick_bread")
                     else "<p class='muted'>Pick a bread to start stacking.</p>")
            st.markdown(f"<div class='plate'><h3>Your sandwich</h3><div class='plate-stack'>{stack}</div>"
                        f"<p class='muted'>{len(items)} ingredient"
                        f"{'' if len(items) == 1 else 's'}</p><ul class='picklist'>{rows}</ul></div>",
                        unsafe_allow_html=True)
            name = (ss.get("name") or "").strip()
            ready = bool(ss.get("pick_bread"))
            go_rate = st.button(f"Rate my {len(items)} ingredients" if ready else "Pick a bread", disabled=not ready,
                                width="stretch")
            if go_rate and not name:
                st.warning("Type your name first, so your taste profile can be saved.")
            elif go_rate:
                load_profile(name)
                # widget values disappear once the build widgets stop being drawn, so keep copies
                ss.order = items
                ss.about = dict(name=name, hates=ss.get("about_hates", ""),
                                diet=ss.get("about_diet", ""), adventure=ss.get("about_adv", 3))
                ss.rate_idx, ss.locked, ss.stage = 0, False, "rate_ing"
                st.rerun()

    elif ss.stage == "rate_ing":
        order = ss.order
        i = ss.rate_idx
        name = order[i]
        pips = "".join(f"<span class='pip {'done' if j < i else 'on' if j == i else ''}'></span>" for j in range(len(order)))
        st.markdown(f"<div class='spread'><h2>How does each layer taste?</h2><div class='pips'>{pips}</div></div>",
                    unsafe_allow_html=True)
        st.caption("Slide each flavor from 0 (none) to 10 (the strongest it gets).")
        hero, sliders = st.columns([1, 2.4], gap="large")
        with hero:
            st.markdown(f"<div class='rate-hero'>{sprites.icon(name, 132, cls='sprite bob')}"
                        f"<span class='tag {claude_ing.loc[name, 'category']}'>"
                        f"{claude_ing.loc[name, 'category'].capitalize()}</span><h2>{name}</h2></div>",
                        unsafe_allow_html=True)
            if name in ss.ing_ratings and not ss.locked:
                st.caption("Sliders start at your ratings from last time.")
        with sliders:
            prev = ss.ing_ratings.get(name, {})
            cols = st.columns(2)
            vals = {d: cols[k % 2].slider(d.capitalize() + (f" ({HINTS[d]})" if d in HINTS else ""), 0, 10,
                                          prev.get(d, 0), key=f"r_{name}_{d}", disabled=ss.locked)
                    for k, d in enumerate(g.DIMS)}
            if ss.locked:
                compare_bars(name, ss.ing_ratings[name])
            b1, b2, _ = st.columns([1, 1.6, 1])
            if i > 0 and not ss.locked and b1.button("Back"):
                ss.rate_idx -= 1
                st.rerun()
            last = i == len(order) - 1
            if not ss.locked:
                if b2.button("Lock in rating"):
                    ss.ing_ratings[name] = vals
                    ss.locked = True
                    st.rerun()
            elif b2.button("Shape the flavor" if last else "Next ingredient"):
                if last:
                    # start the radar from the ratings: each flavor at its strongest ingredient (prototype rule)
                    ss.target = {d: max(ss.ing_ratings[n][d] for n in order) for d in g.DIMS}
                    ss.stage = "shape"
                else:
                    ss.rate_idx += 1
                ss.locked = False
                st.rerun()

    elif ss.stage == "shape":
        st.markdown("## Shape the flavor")
        st.caption("The chart starts from your layer ratings: each flavor at its strongest ingredient. Move the "
                   "sliders to say how much each flavor should shine in the sandwich you want.")
        chart, ctrl = st.columns([1.4, 1], gap="large")
        with ctrl:
            target = {d: st.slider(d.capitalize(), 0, 10, ss.target[d], key=f"shape_{d}") for d in g.DIMS}
        doc = ss.profile_doc
        saved = profiles.effective(doc)
        with chart:
            radar([("Your target", [target[d] for d in g.DIMS], KETCHUP),
                   ("Your favorite as rated", [ss.target[d] for d in g.DIMS], MUTED)]
                  + ([("Your saved taste", [saved[d] for d in g.DIMS], PICKLE)] if saved else []),
                  rmax=10, key="shape_radar")
        if saved:
            n = len(doc["likes"])
            st.caption(f"Welcome back, {html.escape(doc['name'])}. Your profile will blend this round (60%) with your "
                       f"saved taste (40%), plus {n} liked sandwich{'' if n == 1 else 'es'} adding "
                       f"{profiles.like_weight(n):.0%} weight. That blend is what Claude and the menu match use.")
        else:
            st.caption("This is your first round, so this shape becomes your taste profile.")
        b1, b2, _ = st.columns([1, 2, 2])
        if b1.button("Back"):
            ss.stage, ss.rate_idx, ss.locked = "rate_ing", len(ss.order) - 1, False
            st.rerun()
        if b2.button("Make my surprise sandwiches"):
            order, about = ss.order, ss.about
            new_base = profiles.blend_round(doc["base"], target)        # saved only once Claude answers
            profile = profiles.effective({**doc, "base": new_base})     # plus the weight of liked sandwiches
            persona = dict(
                name=about["name"],
                prefs={d: round(profile[d] * 3 / 10, 1) for d in g.DIMS},   # 0-10 profile -> the app's 0-3 scale
                favorite=f"{order[0]} with " + (", ".join(order[1:]) or "nothing else"),
                loves=", ".join(order), hates=about["hates"], diet=about["diet"],
                adventure=about["adventure"], target_0_10=profile, round_target=target,
                like_weight=profiles.like_weight(len(doc["likes"])),
                ingredient_ratings=dict(ss.ing_ratings))   # every rating so far, like the prototype
            hop = st.empty()
            hop.markdown("<div class='thinking'><div class='hop'>" + "".join(sprites.icon(n, 36) for n in order[:3])
                         + "</div><span>Claude is building your surprise sandwich…</span></div>", unsafe_allow_html=True)
            try:
                agent, prompt = g.make_sandwich(g.describe_persona(persona), claude_ing)
            except Exception as e:
                hop.empty()
                st.error(f"Couldn't reach Claude: {e}")
                st.stop()
            hop.empty()
            expert = g.expert_pick(persona, menu, my_tables(persona)[1])
            ss.persona, ss.agent, ss.expert = persona, agent, expert
            ss.agent_is_a = random.random() < 0.5
            ss.round_id = f"{date.today():%Y%m%d}-{random.randrange(16 ** 6):06x}"
            doc.update(base=new_base, rounds=doc.get("rounds", 0) + 1, ing_ratings=dict(ss.ing_ratings))
            save_profile()
            ss.stage = "taste"
            st.rerun()

    elif ss.stage == "taste":
        st.subheader(f"Taste test for {ss.persona['name']}")
        st.caption("Two sandwiches were made for you: one by the AI agent, one picked from real expert data. "
                   "Rate both before we reveal which is which.")
        agent_card = (ss.agent["bread"], ss.agent["ingredients"])
        expert_card = (bread_for_menu(ss.expert["type"]), ss.expert["items"])
        a, b = (agent_card, expert_card) if ss.agent_is_a else (expert_card, agent_card)
        c1, c2 = st.columns(2)
        with c1:
            sandwich_card("Sandwich A", a[0], a[1], claude_ing)
            rate_a = st.radio("Rate A", STARS, index=None, horizontal=True, key="rate_a")
        with c2:
            sandwich_card("Sandwich B", b[0], b[1], claude_ing)
            rate_b = st.radio("Rate B", STARS, index=None, horizontal=True, key="rate_b")
        prefer = st.radio("Which would you rather eat?", ["A", "B"], index=None, horizontal=True)
        comment = st.text_input("Any comments? (optional)")
        if st.button("Reveal!"):
            if rate_a is None or rate_b is None or prefer is None:
                st.warning("Rate both sandwiches and pick a favorite first.")
            else:
                ra, rb = STARS.index(rate_a) + 1, STARS.index(rate_b) + 1
                agent_rating, expert_rating = (ra, rb) if ss.agent_is_a else (rb, ra)
                preferred = "agent" if (prefer == "A") == ss.agent_is_a else "expert"
                my_claude, my_expert = my_tables(ss.persona)
                a_prof = g.profile([ss.agent["bread"]] + ss.agent["ingredients"], my_claude)
                e_prof = g.profile(ss.expert["items"], my_expert)
                ss.metrics = dict(overlap=g.overlap(ss.agent["ingredients"], ss.expert["items"]),
                                  similarity=g.cosine(a_prof, e_prof),
                                  agent_rating=agent_rating, expert_rating=expert_rating,
                                  preferred=preferred)
                g.log_row("sandwich_log.csv", {
                    "persona": json.dumps(ss.persona), "prompt_version": g.PROMPT_VERSION,
                    "model": g.MODEL, "temperature": g.TEMPERATURE,
                    "agent_sandwich": json.dumps(ss.agent), "expert_sandwich": ss.expert["name"],
                    "expert_data": "expert" if HAS_EXPERT else "claude_fallback",
                    "agent_shown_as": "A" if ss.agent_is_a else "B",
                    "agent_rating": agent_rating, "expert_rating": expert_rating,
                    "preferred": preferred, "ingredient_overlap": round(ss.metrics["overlap"], 3),
                    "profile_similarity": round(ss.metrics["similarity"], 3), "comment": comment,
                })
                ss.stage = "reveal"
                st.rerun()

    elif ss.stage == "reveal":
        m, p, agent, expert = ss.metrics, ss.persona, ss.agent, ss.expert
        st.subheader("The reveal")
        winner = "Claude's" if m["preferred"] == "agent" else "the experts'"
        st.success(f"You preferred **{winner}** sandwich "
                   f"(Sandwich {'A' if (m['preferred'] == 'agent') == ss.agent_is_a else 'B'}).")

        c1, c2 = st.columns(2)
        with c1:
            st.markdown("### What Claude made")
            sandwich_card(agent.get("name", "Agent sandwich"), agent["bread"], agent["ingredients"],
                          claude_ing, subtitle=f"You rated it {'⭐' * m['agent_rating']} · "
                          f"Sandwich {'A' if ss.agent_is_a else 'B'}", body=agent.get("explanation", ""))
            like_button(dict(id=f"{ss.round_id}-claude", kind="claude", name=agent.get("name") or "Claude's surprise",
                             bread=agent["bread"], ingredients=agent["ingredients"],
                             note=agent.get("explanation", ""),
                             profile=liked_profile([agent["bread"]] + agent["ingredients"], my_tables(p)[0])),
                        key="like_claude")
        with c2:
            st.markdown("### What the experts picked")
            sandwich_card(expert["name"].title(), bread_for_menu(expert["type"]), expert["items"],
                          claude_ing, subtitle=f"You rated it {'⭐' * m['expert_rating']} · "
                          f"Sandwich {'B' if ss.agent_is_a else 'A'}",
                          body=f"Staff-designed menu sandwich closest to your taste "
                               f"(match {expert['score']:.0%}).")
            like_button(dict(id=f"{ss.round_id}-menu", kind="menu", name=expert["name"].title(),
                             bread=bread_for_menu(expert["type"]), ingredients=expert["items"],
                             note="Staff-designed Cheese Shop menu sandwich.",
                             profile=liked_profile(expert["items"], my_tables(p)[1])),
                        key="like_menu")
        st.caption("Like a sandwich and it nudges your taste profile toward it next round. "
                   + like_summary(ss.profile_doc))
        if ss.get("profile_note"):
            st.warning(ss.profile_note)

        k1, k2 = st.columns(2)
        k1.metric("Ingredient overlap", f"{m['overlap']:.0%}")
        k2.metric("Flavor-profile similarity", f"{m['similarity']:.0%}")

        my_claude, my_expert = my_tables(p)
        radar([("You", g.persona_vector(p), MUTED),
               ("Claude", g.profile([agent["bread"]] + agent["ingredients"], my_claude), CLAUDE),
               ("Experts", g.profile(expert["items"], my_expert), MUSTARD)])
        st.caption("Ingredients you rated use your own scores here; the rest use Claude's or the experts' scores.")

        st.markdown("#### How the experts describe these ingredients")
        if descriptions:
            for i in dict.fromkeys(agent["ingredients"] + expert["items"]):
                st.markdown(f"- **{i}** — {descriptions.get(i, '_no description yet_')}")
        else:
            st.info("Expert data coming soon: once Cheese Shop staff fill out the ingredient form, "
                    "their words will show up here.")

        if HAS_EXPERT:
            diffs = g.disagreements(agent["ingredients"], claude_ing, expert_ing)
            st.markdown("#### Where the experts disagree with Claude")
            st.markdown("\n".join(f"- {d}" for d in diffs) if diffs else "Claude and the experts agree "
                        "on every ingredient in this sandwich (within 1 point).")

        if not agent.get("valid", True):
            st.caption("Note: the agent's sandwich broke a rule even after a retry; invalid ingredients were removed.")
        if st.button("Start over"):
            reset_round(ss)
            st.rerun()

# ===== TAB 5: your liked Surprise me sandwiches =====
with tab5:
    ss = st.session_state
    st.subheader("Your likes")
    doc = ss.get("profile_doc")
    if not doc:
        st.caption("Type the name you use in Surprise me to see the sandwiches you've liked.")
        who = st.text_input("Your name", key="likes_name")
        if st.button("Show my likes"):
            if who.strip():
                load_profile(who.strip())
                st.rerun()
            st.warning("Type your name first.")
    else:
        likes = doc["likes"]
        st.caption(f"{html.escape(doc['name'])} · {like_summary(doc)}")
        if ss.get("profile_note"):
            st.warning(ss.profile_note)
        if doc.get("base"):
            eff = profiles.effective(doc)
            radar([("Saved taste", [doc["base"][d] for d in g.DIMS], MUTED),
                   ("With your likes", [eff[d] for d in g.DIMS], KETCHUP)], rmax=10, key="likes_radar")
        if not likes:
            st.info("No likes yet. On the reveal screen in Surprise me, tap ♡ Like under a sandwich.")
        shown = likes[::-1]   # newest first
        for row in range(0, len(shown), 3):
            for col, l in zip(st.columns(3), shown[row:row + 3]):
                with col:
                    known = [i for i in l["ingredients"] if i in claude_ing.index]
                    pic = sprites.sandwich(l["bread"] if l["bread"] in claude_ing.index else "ciabatta", known, 120)
                    st.markdown(tile_html(pic, html.escape(l["name"]),
                                          f"{KIND_LABEL.get(l['kind'], '')} · {html.escape(l.get('liked_at', '')[:10])}",
                                          html.escape(", ".join([l["bread"]] + list(l["ingredients"])))),
                                unsafe_allow_html=True)
                    if l.get("note"):
                        with st.expander("Why"):
                            st.markdown(html.escape(l["note"]))
                    if st.button("Unlike", key=f"unlike_{l['id']}"):
                        toggle_and_save(l)
        if st.button("Not you? Switch name"):
            for k in ("profile_doc", "profile_sha", "profile_name", "profile_note", "likes_name"):
                ss.pop(k, None)
            st.rerun()

# ===== TAB 2: log a real surprise sandwich =====
with tab2:
    st.subheader("Log a real Cheese Shop surprise sandwich")
    st.caption("Order a 'surprise!' at the shop, log what the expert made, then see what Claude would have done.")
    # no key: when your Surprise me name changes, the box starts again from it
    who = st.text_input("Who ordered it? (optional)", value=st.session_state.get("profile_name", ""),
                        help="The name you use in Surprise me. Your saved taste profile goes on the comparison chart.")

    with st.form("real_form"):
        visit = st.date_input("Date", value=date.today())
        told = st.radio("What did you tell the employee?",
                        ["Nothing — true surprise", "Shared some preferences"], horizontal=True)
        told_text = st.text_input("If you shared, what did you say?")
        breads = list(claude_ing[claude_ing.category == "bread"].index)
        bread = st.selectbox("Bread", breads + ["other / not sure"])
        picked = []
        for cat in g.CATEGORIES[1:]:
            opts = list(claude_ing[claude_ing.category == cat].index)
            picked += st.multiselect(cat.capitalize(), opts, key=f"real_{cat}")
        other = st.text_input("Anything not on the list? (comma-separated)")
        photo = st.file_uploader("Photo (optional)", type=["jpg", "jpeg", "png", "heic"])
        rating = st.radio("Your rating", STARS, index=None, horizontal=True)
        notes = st.text_area("Tasting notes")
        employee_said = st.text_area("Did the employee say anything about why they made it? (optional)")
        share = st.checkbox("Add it to the public Gallery tab", disabled=not gallery.can_post(),
                            help="Posts the photo, ingredients, rating, notes and what you told the employee. "
                                 "Your persona and flavor ratings stay private." if gallery.can_post()
                                 else "The gallery isn't set up here: it needs a GITHUB_TOKEN.")
        shown_as = st.text_input("Name to show in the gallery (optional; blank shows Anonymous)")
        st.caption("The gallery is public, and its posts are saved in this project's public GitHub repo.")
        submit = st.form_submit_button("Log it & see what Claude would make")

    if submit:
        if not picked or rating is None:
            st.warning("Pick at least one ingredient and a rating.")
        else:
            persona2 = {"name": who.strip() or "Anonymous", "prefs": {}}
            if who.strip():
                try:
                    saved = profiles.effective(profiles.load(who.strip())[0])
                except Exception:
                    saved = None
                if saved:
                    persona2.update(prefs={d: round(saved[d] * 3 / 10, 1) for d in g.DIMS}, target_0_10=saved)
            if told.startswith("Nothing"):
                info_text = "Nothing. This was a true surprise."
                persona_text = "The customer told you nothing about themselves. Make your best true surprise sandwich."
            else:
                info_text = told_text or "some preferences (not recorded)"
                persona_text = f"The customer only told you: \"{info_text}\""
            real_bread = bread if bread in claude_ing.index else ""
            with st.spinner("Asking Claude what it would have made…"):
                try:
                    claude_s, _ = g.make_sandwich(persona_text, claude_ing)
                    why = g.explain_expert_choice(bread, picked, info_text)
                except Exception as e:
                    st.error(f"Couldn't reach Claude: {e}")
                    st.stop()
            photo_path = ""
            if photo:
                (g.OUT / "photos").mkdir(exist_ok=True)
                photo_path = str(g.OUT / "photos" / f"{visit}_{persona2['name']}_{photo.name}")
                with open(photo_path, "wb") as f:
                    f.write(photo.getbuffer())
            real_items = [real_bread] * bool(real_bread) + picked
            st.session_state.t2 = dict(
                persona=persona2, bread=bread, picked=picked, other=other, claude=claude_s, why=why,
                employee_said=employee_said, rating=STARS.index(rating) + 1,
                overlap=g.overlap(picked, claude_s["ingredients"]),
                similarity=g.cosine(g.profile(real_items, expert_view),
                                    g.profile([claude_s["bread"]] + claude_s["ingredients"], claude_ing)))
            r = st.session_state.t2
            g.log_row("real_sandwiches_log.csv", {
                "date": str(visit), "persona": json.dumps(persona2), "told_employee": told,
                "told_text": told_text, "real_bread": bread, "real_ingredients": ";".join(picked),
                "other_ingredients": other, "rating": r["rating"], "notes": notes,
                "employee_said": employee_said, "photo": photo_path, "model": g.MODEL,
                "claude_sandwich": json.dumps(claude_s), "claude_explains_expert": why,
                "ingredient_overlap": round(r["overlap"], 3), "profile_similarity": round(r["similarity"], 3),
            })
            if share:
                try:
                    jpeg = gallery.prepare_photo(photo.getvalue()) if photo else None
                except Exception:
                    jpeg = None
                    st.warning("Couldn't read the photo, so the gallery post has no picture.")
                try:
                    with st.spinner("Adding it to the gallery…"):
                        gallery.post({
                            "shown_as": shown_as.strip(), "date": str(visit), "told_employee": told,
                            "told_text": told_text if not told.startswith("Nothing") else "",
                            "bread": bread, "ingredients": picked, "other_ingredients": other,
                            "rating": r["rating"], "notes": notes, "employee_said": employee_said,
                            "claude_sandwich": {k: claude_s.get(k) for k in ("name", "bread", "ingredients", "explanation")},
                            "ingredient_overlap": round(r["overlap"], 3), "profile_similarity": round(r["similarity"], 3),
                        }, jpeg)
                    load_gallery.clear()
                    st.success("Added to the Gallery tab.")
                except Exception as e:
                    st.warning(f"Logged, but couldn't add it to the gallery: {e}")

    if "t2" in st.session_state:
        r = st.session_state.t2
        st.divider()
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("### What the employee made")
            extra = f"<br><span class='muted'>Also: {r['other']}</span>" if r["other"] else ""
            sandwich_card("Real surprise sandwich", r["bread"], r["picked"], claude_ing,
                          subtitle=f"You rated it {'⭐' * r['rating']}",
                          body=(f"<b>Employee said:</b> {r['employee_said']}" if r["employee_said"] else "") + extra)
        with c2:
            st.markdown("### What Claude would make")
            sandwich_card(r["claude"].get("name", "Claude's sandwich"), r["claude"]["bread"],
                          r["claude"]["ingredients"], claude_ing, body=r["claude"].get("explanation", ""))
        k1, k2 = st.columns(2)
        k1.metric("Ingredient overlap", f"{r['overlap']:.0%}")
        k2.metric("Flavor-profile similarity", f"{r['similarity']:.0%}")
        real_items = ([r["bread"]] if r["bread"] in claude_ing.index else []) + r["picked"]
        radar(([("You", g.persona_vector(r["persona"]), MUTED)] if r["persona"].get("prefs") else []) + [
               ("Real sandwich", g.profile(real_items, expert_view), MUSTARD),
               ("Claude", g.profile([r["claude"]["bread"]] + r["claude"]["ingredients"], claude_ing), CLAUDE)])
        st.markdown("#### Claude explains the employee's choice")
        st.markdown(f"<div class='card'>{r['why']}</div>", unsafe_allow_html=True)

# ===== TAB 4: gallery of real surprise sandwiches people chose to share =====
with tab4:
    st.subheader("Gallery")
    st.caption("Real Cheese Shop surprise sandwiches that visitors logged and chose to share, newest first.")
    try:
        posts = load_gallery()
    except Exception as e:
        posts = None
        st.error(f"Couldn't load the gallery: {e}")
    if posts == []:
        st.info("No sandwiches yet. Log one in the 'Log a real surprise sandwich' tab and tick "
                "'Add it to the public Gallery tab'.")
    moderator = st.session_state.get("gallery_moderator", False)
    COLS = 3
    for row in range(0, len(posts or []), COLS):
        for col, p in zip(st.columns(COLS), posts[row:row + COLS]):
            with col:
                esc = lambda k: html.escape(str(p.get(k) or ""))
                items = list(p.get("ingredients", []))
                known = [i for i in items if i in claude_ing.index]
                if p.get("photo_url"):
                    pic = f"<img class='photo' src='{html.escape(p['photo_url'], quote=True)}' alt='Sandwich photo'>"
                else:   # no photo: draw it like the rest of the app
                    pic = sprites.sandwich(p.get("bread") if p.get("bread") in claude_ing.index else "ciabatta", known, 120)
                rating = int(p.get("rating") or 0)
                st.markdown(
                    f"<div class='gtile'><div class='gpic'>{pic}</div>"
                    f"<div class='gname'>{html.escape(p.get('shown_as') or 'Anonymous')}</div>"
                    f"<div class='gmeta'>{esc('date')} · {'⭐' * rating}</div>"
                    f"<div class='gings'>{html.escape(', '.join([str(p.get('bread') or '')] + items))}</div></div>",
                    unsafe_allow_html=True)
                with st.expander("Details"):
                    for label, key in [("Also", "other_ingredients"), ("Notes", "notes"),
                                       ("Employee said", "employee_said"), ("Told the employee", "told_text")]:
                        if p.get(key):
                            st.markdown(f"**{label}:** {esc(key)}", unsafe_allow_html=True)
                    cs = p.get("claude_sandwich") or {}
                    if cs.get("ingredients"):
                        st.markdown(f"**Claude would have made:** {html.escape(cs.get('name') or '')}<br>"
                                    f"{html.escape(', '.join([str(cs.get('bread') or '')] + list(cs['ingredients'])))}",
                                    unsafe_allow_html=True)
                        st.caption(f"Ingredient overlap {p.get('ingredient_overlap', 0):.0%} · "
                                   f"flavor-profile similarity {p.get('profile_similarity', 0):.0%}")
                if moderator:
                    with st.popover("🗑 Delete"):
                        st.markdown("Remove this post and its photo from the gallery?")
                        if st.button("Yes, delete it", key=f"delete_{p['id']}", type="primary"):
                            try:
                                gallery.delete(p)
                                load_gallery.clear()
                                st.rerun()
                            except Exception as e:
                                st.error(f"Couldn't delete it: {e}")

    st.divider()
    with st.expander("Moderator"):
        if not gallery.moderation_ready():
            st.caption("Deleting posts needs GALLERY_ADMIN_PASSWORD and GITHUB_TOKEN in the app's Secrets.")
        elif moderator:
            st.caption("Signed in: each post has a Delete button.")
            if st.button("Sign out"):
                st.session_state.gallery_moderator = False
                st.rerun()
        else:
            pw = st.text_input("Password", type="password", key="moderator_pw")
            if st.button("Sign in"):
                if gallery.is_moderator(pw):
                    st.session_state.gallery_moderator = True
                    st.rerun()
                else:
                    st.error("Wrong password.")

# ===== TAB 3: About (the project README, so visitors see the research behind the app) =====
with tab3:
    readme = (g.ROOT / "README.md").read_text()
    readme = re.sub(r"\A# [^\n]*\n", "", readme)   # the app already shows the title
    # st.markdown can't load local images, so draw each ![alt](path) figure with st.image instead
    pos = 0
    for m in re.finditer(r"!\[([^\]]*)\]\(([^)\s]+)\)", readme):
        if readme[pos:m.start()].strip():
            st.markdown(readme[pos:m.start()])
        img = g.ROOT / m.group(2)
        if img.exists():
            st.image(str(img), caption=m.group(1), width="stretch")
        pos = m.end()
    st.markdown(readme[pos:])
