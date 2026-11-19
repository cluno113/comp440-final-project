"""Surprise Sandwich: Claude vs. Cheese Shop experts.  Run with:  streamlit run app.py"""
import json
import random
from datetime import date

import plotly.graph_objects as go
import streamlit as st

import generator as g

st.set_page_config(page_title="Surprise Sandwich", page_icon="🥪", layout="centered")

st.markdown("""
<style>
.stApp { background: #FAF7F0; }
h1, h2, h3 { color: #1F5C3A; }
.card { background: white; border-radius: 16px; padding: 18px 20px; margin-bottom: 12px;
        border: 1px solid #E8E1D2; box-shadow: 0 2px 6px rgba(0,0,0,0.04); }
.card h4 { margin: 0 0 6px 0; color: #2E7D4F; }
.tag { display: inline-block; background: #EEF5F0; color: #1F5C3A; border-radius: 999px;
       padding: 2px 10px; margin: 2px 4px 2px 0; font-size: 0.9em; }
.muted { color: #7A7363; font-size: 0.9em; }
div.stButton > button { background: #2E7D4F; color: white; border-radius: 12px; border: 0; }
div.stButton > button:hover { background: #1F5C3A; color: white; }
</style>
""", unsafe_allow_html=True)

st.markdown("# 🥪 Surprise Sandwich")
st.markdown("<span class='muted'>Can an AI capture a cheese shop expert's instincts? "
            "COMP 440 · Collective Intelligence · Macalester</span>", unsafe_allow_html=True)

claude_ing = g.load_ingredients("claude")
expert_ing = g.load_ingredients("expert")
HAS_EXPERT = expert_ing is not None
expert_view = expert_ing if HAS_EXPERT else claude_ing
menu = g.load_menu()
descriptions = g.load_descriptions()
STARS = ["⭐", "⭐⭐", "⭐⭐⭐", "⭐⭐⭐⭐", "⭐⭐⭐⭐⭐"]


# ---------------- helpers ----------------
def persona_inputs(prefix, defaults=None):
    d = defaults or {}
    name = st.text_input("Your name", value=d.get("name", ""), key=f"{prefix}name")
    st.markdown("**How much do you like…** (0 = not at all, 3 = love it)")
    cols = st.columns(2)
    prefs = {}
    for i, dim in enumerate(g.DIMS):
        prefs[dim] = cols[i % 2].slider(dim.capitalize(), 0, 3, d.get("prefs", {}).get(dim, 1),
                                        key=f"{prefix}{dim}")
    favorite = st.text_input("Favorite sandwich ever", value=d.get("favorite", ""), key=f"{prefix}fav")
    loves = st.text_input("Ingredients you love", value=d.get("loves", ""), key=f"{prefix}loves")
    hates = st.text_input("Ingredients you hate (comma-separated)", value=d.get("hates", ""), key=f"{prefix}hates")
    diet = st.text_input("Dietary restrictions", value=d.get("diet", ""), key=f"{prefix}diet",
                         placeholder="e.g. vegetarian, no pork")
    adventure = st.slider("How adventurous are you?", 1, 5, d.get("adventure", 3), key=f"{prefix}adv",
                          help="1 = stick to what I know · 5 = surprise me with anything")
    return dict(name=name.strip(), prefs=prefs, favorite=favorite, loves=loves,
                hates=hates, diet=diet, adventure=adventure)


def sandwich_card(title, bread, items, ing, subtitle="", body=""):
    by_cat = {c: [] for c in g.CATEGORIES}
    for i in items:
        cat = ing.loc[i, "category"] if i in ing.index else "other"
        by_cat.setdefault(cat, []).append(i)
    tags = "".join(f"<span class='tag'>{i}</span>" for c in by_cat for i in by_cat[c])
    st.markdown(
        f"<div class='card'><h4>{title}</h4>"
        f"{f'<div class=muted>{subtitle}</div>' if subtitle else ''}"
        f"<p><b>Bread:</b> {bread}</p><p>{tags}</p>"
        f"{f'<p>{body}</p>' if body else ''}</div>", unsafe_allow_html=True)


def radar(series):
    fig = go.Figure()
    labels = [d.capitalize() for d in g.DIMS]
    for name, vals, color in series:
        v = list(vals)
        fig.add_trace(go.Scatterpolar(r=v + v[:1], theta=labels + labels[:1], name=name,
                                      line=dict(color=color, width=2), fill="toself", opacity=0.45))
    fig.update_layout(polar=dict(radialaxis=dict(range=[0, 3], tickvals=[0, 1, 2, 3])),
                      paper_bgcolor="rgba(0,0,0,0)", margin=dict(l=30, r=30, t=30, b=30),
                      legend=dict(orientation="h", y=-0.1), height=420)
    st.plotly_chart(fig, use_container_width=True)


def bread_for_menu(kind):
    return "country white (melt)" if kind == "melt" else "ciabatta or baguette"


# ---------------- tabs ----------------
tab1, tab2 = st.tabs(["🤖 vs 🧀  Surprise me", "🥪  Log a real surprise sandwich"])

# ===== TAB 1: blind agent vs expert =====
with tab1:
    ss = st.session_state
    ss.setdefault("stage", "persona")

    if ss.stage == "persona":
        st.subheader("1 · Build your persona")
        with st.form("persona_form"):
            persona = persona_inputs("t1_")
            go_btn = st.form_submit_button("Make my surprise sandwiches 🥪")
        if go_btn:
            if not persona["name"]:
                st.warning("Add a name first!")
            else:
                with st.spinner("The agent is building your sandwich…"):
                    try:
                        agent, prompt = g.make_sandwich(g.describe_persona(persona), claude_ing)
                    except Exception as e:
                        st.error(f"Couldn't reach Claude: {e}")
                        st.stop()
                expert = g.expert_pick(persona, menu, expert_view)
                ss.persona, ss.agent, ss.expert = persona, agent, expert
                ss.agent_is_a = random.random() < 0.5
                g.save_persona(persona)
                ss.stage = "rate"
                st.rerun()

    elif ss.stage == "rate":
        st.subheader(f"2 · Taste test for {ss.persona['name']}")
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
        if st.button("Reveal! 🎉"):
            if rate_a is None or rate_b is None or prefer is None:
                st.warning("Rate both sandwiches and pick a favorite first.")
            else:
                ra, rb = STARS.index(rate_a) + 1, STARS.index(rate_b) + 1
                agent_rating, expert_rating = (ra, rb) if ss.agent_is_a else (rb, ra)
                preferred = "agent" if (prefer == "A") == ss.agent_is_a else "expert"
                a_prof = g.profile([ss.agent["bread"]] + ss.agent["ingredients"], claude_ing)
                e_prof = g.profile(ss.expert["items"], expert_view)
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
        st.subheader("3 · The reveal")
        winner = "🤖 the agent's" if m["preferred"] == "agent" else "🧀 the expert's"
        st.success(f"You preferred **{winner}** sandwich "
                   f"(Sandwich {'A' if (m['preferred'] == 'agent') == ss.agent_is_a else 'B'}).")

        c1, c2 = st.columns(2)
        with c1:
            st.markdown("### 🤖 What the agent thinks")
            sandwich_card(agent.get("name", "Agent sandwich"), agent["bread"], agent["ingredients"],
                          claude_ing, subtitle=f"You rated it {'⭐' * m['agent_rating']} · "
                          f"Sandwich {'A' if ss.agent_is_a else 'B'}", body=agent.get("explanation", ""))
        with c2:
            st.markdown("### 🧀 What the experts say")
            sandwich_card(expert["name"].title(), bread_for_menu(expert["type"]), expert["items"],
                          claude_ing, subtitle=f"You rated it {'⭐' * m['expert_rating']} · "
                          f"Sandwich {'B' if ss.agent_is_a else 'A'}",
                          body=f"Staff-designed menu sandwich closest to your taste "
                               f"(match {expert['score']:.0%}).")

        k1, k2 = st.columns(2)
        k1.metric("Ingredient overlap", f"{m['overlap']:.0%}")
        k2.metric("Flavor-profile similarity", f"{m['similarity']:.0%}")

        radar([("You", g.persona_vector(p), "#7A7363"),
               ("🤖 Agent", g.profile([agent["bread"]] + agent["ingredients"], claude_ing), "#2F75B5"),
               ("🧀 Expert", g.profile(expert["items"], expert_view), "#E0A030")])

        st.markdown("#### 🗣️ How the experts describe these ingredients")
        if descriptions:
            for i in dict.fromkeys(agent["ingredients"] + expert["items"]):
                st.markdown(f"- **{i}** — {descriptions.get(i, '_no description yet_')}")
        else:
            st.info("Expert data coming soon: once Cheese Shop staff fill out the ingredient form, "
                    "their words will show up here.")

        if HAS_EXPERT:
            diffs = g.disagreements(agent["ingredients"], claude_ing, expert_ing)
            st.markdown("#### ⚖️ Where the experts disagree with the agent")
            st.markdown("\n".join(f"- {d}" for d in diffs) if diffs else "Claude and the experts agree "
                        "on every ingredient in this sandwich (within 1 point).")

        if not agent.get("valid", True):
            st.caption("⚠️ The agent's sandwich broke a rule even after a retry; invalid ingredients were removed.")
        if st.button("Start over 🔄"):
            for k in ["stage", "persona", "agent", "expert", "metrics", "agent_is_a", "rate_a", "rate_b"]:
                ss.pop(k, None)
            st.rerun()

# ===== TAB 2: log a real surprise sandwich =====
with tab2:
    st.subheader("Log a real Cheese Shop surprise sandwich")
    st.caption("Order a 'surprise!' at the shop, log what the expert made, then see what Claude would have done.")
    personas = g.load_personas()
    choice = st.selectbox("Who ordered it?", ["➕ New persona"] + sorted(personas))
    if choice == "➕ New persona":
        with st.expander("Build persona", expanded=True):
            persona2 = persona_inputs("t2_")
    else:
        persona2 = personas[choice]
        st.caption(f"Using saved persona: {choice}")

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
        submit = st.form_submit_button("Log it & see what Claude would make 🤖")

    if submit:
        if not persona2.get("name"):
            st.warning("Give the persona a name first.")
        elif not picked or rating is None:
            st.warning("Pick at least one ingredient and a rating.")
        else:
            g.save_persona(persona2)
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

    if "t2" in st.session_state:
        r = st.session_state.t2
        st.divider()
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("### 🧀 What the expert made")
            extra = f"<br><span class='muted'>Also: {r['other']}</span>" if r["other"] else ""
            sandwich_card("Real surprise sandwich", r["bread"], r["picked"], claude_ing,
                          subtitle=f"You rated it {'⭐' * r['rating']}",
                          body=(f"<b>Employee said:</b> {r['employee_said']}" if r["employee_said"] else "") + extra)
        with c2:
            st.markdown("### 🤖 What Claude would make")
            sandwich_card(r["claude"].get("name", "Claude's sandwich"), r["claude"]["bread"],
                          r["claude"]["ingredients"], claude_ing, body=r["claude"].get("explanation", ""))
        k1, k2 = st.columns(2)
        k1.metric("Ingredient overlap", f"{r['overlap']:.0%}")
        k2.metric("Flavor-profile similarity", f"{r['similarity']:.0%}")
        real_items = ([r["bread"]] if r["bread"] in claude_ing.index else []) + r["picked"]
        radar([("You", g.persona_vector(r["persona"]), "#7A7363"),
               ("🧀 Real sandwich", g.profile(real_items, expert_view), "#E0A030"),
               ("🤖 Claude", g.profile([r["claude"]["bread"]] + r["claude"]["ingredients"], claude_ing), "#2F75B5")])
        st.markdown("#### 🤖 Claude explains the expert's choice")
        st.markdown(f"<div class='card'>{r['why']}</div>", unsafe_allow_html=True)
