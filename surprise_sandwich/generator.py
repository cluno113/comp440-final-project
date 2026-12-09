"""Core logic for the Surprise Sandwich app: data loading, prompts, Claude calls, comparisons, logging."""
import json
import os
import re
import subprocess
from collections import Counter
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# On Streamlit Community Cloud the key lives in the app's Secrets (never in GitHub). Copy it into the
# environment so the Anthropic client finds it the same way it finds a local .env key.
if not os.getenv("ANTHROPIC_API_KEY"):
    try:
        import streamlit as st
        if "ANTHROPIC_API_KEY" in st.secrets:
            os.environ["ANTHROPIC_API_KEY"] = st.secrets["ANTHROPIC_API_KEY"]
    except Exception:
        pass

# ---------------- config ----------------
MODEL = "claude-sonnet-5-5"
TEMPERATURE = 1.0  # the API default; logged with each result, not sent (current SDKs and models reject it)
PROMPT_VERSION = "surprise_v3"

ROOT = Path(__file__).parent
DATA = ROOT / "data"
OUT = ROOT / "outputs"
OUT.mkdir(exist_ok=True)

DIMS = ["salty", "sweet", "acidic", "spicy", "umami", "fatty", "crunchy", "creamy"]
# Bitter was tried as a 9th flavor and dropped (see the README's Limitations); its scores stay in the data files
# but aren't used. A missing score loads as NaN and is left out of comparisons, not counted as 0.
CATEGORIES = ["bread", "protein", "cheese", "condiment", "produce"]
# The Cheese Shop's "surprise!" menu item: 1 protein and 1 cheese, plus as many condiments and produce as the
# employee thinks it needs (capped at 10 each only so a runaway answer is rejected).
COUNT_RULES = {"protein": (1, 1), "cheese": (1, 1), "condiment": (0, 10), "produce": (0, 10)}


# ---------------- data ----------------
def load_ingredients(kind="claude"):
    path = DATA / f"ingredients_{kind}.csv"
    if not path.exists():
        return None
    df = pd.read_csv(path)
    df["ingredient"] = df["ingredient"].str.strip().str.lower()
    for d in DIMS:
        if d not in df.columns:
            df[d] = np.nan
    return df.set_index("ingredient")


def load_menu():
    """Fixed menu sandwiches from cheese_shop_menu.csv. The "surprise!" and cheese-of-the-week rows have no fixed
    ingredients, so they're skipped. Ingredients without flavor scores (e.g. ricotta) are ignored by profile()."""
    df = pd.read_csv(DATA / "cheese_shop_menu.csv", dtype=str).fillna("")
    df = df[df["type"] == "sandwich"].copy()
    cols = ["protein", "cheese", "condiments", "produce"]
    df["items"] = df[cols].apply(
        lambda r: [i.strip().lower() for c in cols for i in r[c].split(";") if i.strip()], axis=1)
    return df.reset_index(drop=True)


def load_descriptions():
    path = DATA / "expert_descriptions.csv"
    if not path.exists():
        return {}
    df = pd.read_csv(path).fillna("")
    return dict(zip(df["ingredient"].str.lower(), df["words"]))


# ---------------- profiles & similarity ----------------
def profile(items, ing):
    """Sandwich flavor profile = max of each dimension across its ingredients (NaN where none has a score)."""
    known = [i for i in items if i in ing.index]
    if not known:
        return np.zeros(len(DIMS))
    return ing.loc[known, DIMS].max().values.astype(float)


def cosine(a, b):
    """Cosine similarity over the flavors both vectors have scores for."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    ok = np.isfinite(a) & np.isfinite(b)
    a, b = a[ok], b[ok]
    denom = np.linalg.norm(a) * np.linalg.norm(b)
    return float(a @ b / denom) if denom else 0.0


def overlap(a, b):
    a, b = set(a), set(b)
    return len(a & b) / len(a | b) if a | b else 0.0


def with_ratings(ing, ratings):
    """Copy of ing where every ingredient you rated uses your scores instead (the prototype's rule). Your ratings
    are 0-10, so they're scaled to the data's 0-3 (x 3/10)."""
    out = ing.copy()
    out[DIMS] = out[DIMS].astype(float)
    for name, r in (ratings or {}).items():
        if name in out.index:
            for d in DIMS:
                if r.get(d) is not None:
                    out.loc[name, d] = r[d] * 3 / 10
    return out


def persona_vector(persona):
    return np.array([persona["prefs"].get(d, 0) for d in DIMS], float)  # a flavor a saved persona lacks: 0


# ---------------- prompt building ----------------
def describe_persona(p):
    likes = ", ".join(f"{d} {p['prefs'][d]}/3" if d in p["prefs"] else f"{d} not given" for d in DIMS)
    return (
        f"Name: {p['name']}\n"
        f"How much they like each quality (0-3): {likes}\n"
        f"Favorite sandwich: {p.get('favorite') or 'not given'}\n"
        f"{rated_text(p.get('ingredient_ratings'))}"
        f"Loves: {p.get('loves') or 'not given'}\n"
        f"Hates: {p.get('hates') or 'nothing listed'}\n"
        f"Dietary restrictions: {p.get('diet') or 'none'}\n"
        f"Adventurousness: {p['adventure']}/5"
    )


def rated_text(ratings):
    """The customer's own 0-10 ratings, for the prompt (the prototype sends these too)."""
    if not ratings:
        return ""
    lines = "\n".join(f"- {n}: " + ", ".join(f"{d} {r[d]}" for d in DIMS if r.get(d) is not None)
                      for n, r in ratings.items())
    return f"Their own ratings of ingredients they've tasted (0-10; use these over the scores below):\n{lines}\n"


def ingredient_table(ing):
    lines = []
    for cat in CATEGORIES:
        rows = ing[ing["category"] == cat]
        lines.append(f"\n{cat.upper()}")
        for name, r in rows.iterrows():
            scores = ", ".join(f"{d} {int(r[d])}" for d in DIMS)
            lines.append(f"- {name}: {scores}")
    return "\n".join(lines)


def build_prompt(persona_text, ing):
    template = (ROOT / "prompts" / f"{PROMPT_VERSION}.txt").read_text()
    return template.format(persona=persona_text, ingredients=ingredient_table(ing))


# ---------------- calling Claude ----------------
def call_claude(prompt, max_tokens=800):
    """Anthropic API if ANTHROPIC_API_KEY is set; otherwise the Claude Code CLI (`claude -p`)."""
    if os.getenv("ANTHROPIC_API_KEY"):
        import anthropic
        client = anthropic.Anthropic()
        msg = client.messages.create(
            model=MODEL, max_tokens=max_tokens,
            messages=[{"role": "user", "content": prompt}],
        )
        return "".join(b.text for b in msg.content if b.type == "text")
    try:
        r = subprocess.run(["claude", "-p", prompt, "--output-format", "json"],
                           capture_output=True, text=True, timeout=240)
    except FileNotFoundError:
        raise RuntimeError("No ANTHROPIC_API_KEY found and the Claude Code CLI isn't installed. "
                           "Add a key to a .env file or install Claude Code.")
    if r.returncode != 0:
        raise RuntimeError(f"Claude Code CLI error: {r.stderr[:500]}")
    return json.loads(r.stdout).get("result", "")


def parse_json(text):
    m = re.search(r"\{.*\}", text, re.DOTALL)
    if not m:
        raise ValueError("No JSON found in Claude's reply")
    return json.loads(m.group(0))


def validate(sandwich, ing):
    errors = []
    bread = str(sandwich.get("bread", "")).strip().lower()
    items = [str(i).strip().lower() for i in sandwich.get("ingredients", [])]
    if bread not in ing.index or ing.loc[bread, "category"] != "bread":
        errors.append(f"'{bread}' is not a bread on the list")
    unknown = [i for i in items if i not in ing.index]
    if unknown:
        errors.append(f"not on the ingredient list: {unknown}")
    cats = Counter(ing.loc[i, "category"] for i in items if i in ing.index)
    for cat, (lo, hi) in COUNT_RULES.items():
        if not lo <= cats.get(cat, 0) <= hi:
            errors.append(f"needs {lo}-{hi} {cat}, got {cats.get(cat, 0)}")
    return errors


def make_sandwich(persona_text, ing):
    """Ask Claude for a sandwich; retry once with feedback if it breaks the rules."""
    prompt = build_prompt(persona_text, ing)
    last = None
    for _ in range(2):
        try:
            s = parse_json(call_claude(prompt))
        except (ValueError, json.JSONDecodeError) as e:
            prompt += f"\n\nYour last reply couldn't be parsed ({e}). Return JSON only."
            continue
        s["bread"] = str(s.get("bread", "")).strip().lower()
        s["ingredients"] = [str(i).strip().lower() for i in s.get("ingredients", [])]
        errors = validate(s, ing)
        last = s
        if not errors:
            s["valid"] = True
            return s, prompt
        prompt += f"\n\nYour last sandwich broke the rules: {'; '.join(errors)}. Try again, JSON only."
    if last is None:
        raise RuntimeError("Claude didn't return a usable sandwich. Try again.")
    last["ingredients"] = [i for i in last["ingredients"] if i in ing.index]
    last["valid"] = False
    return last, prompt


def explain_expert_choice(bread, items, info_text, employee_said=""):
    prompt = (
        "A sandwich expert at the Cheese Shop in Saint Paul made a customer a 'surprise' sandwich.\n"
        f"What the customer told them: {info_text}\n"
        f"Bread: {bread}\nIngredients: {', '.join(items)}\n\n"
        "In 3-4 sentences, explain why an expert might have built this sandwich: "
        "what flavors and textures balance each other and why it works. Plain text, no lists."
    )
    return call_claude(prompt, max_tokens=400).strip()


# ---------------- expert side (real data, no Claude) ----------------
def expert_pick(persona, menu, ing):
    """Menu (staff-designed) sandwich closest to the persona's preference vector."""
    pv = persona_vector(persona)
    hates = [h.strip().lower() for h in re.split(r"[,;\n]", persona.get("hates", "")) if h.strip()]
    veg = "veg" in persona.get("diet", "").lower()
    best = None
    for _, row in menu.iterrows():
        items = row["items"]
        if veg and any(i in ing.index and ing.loc[i, "category"] == "protein" for i in items):
            continue
        if any(h in i or i in h for h in hates for i in items):
            continue
        score = cosine(pv, profile(items, ing))
        if best is None or score > best["score"]:
            best = {"name": row["sandwich"], "type": row["type"], "items": items, "score": score}
    return best or {"name": "(no menu sandwich fits)", "type": "", "items": [], "score": 0.0}


def disagreements(items, claude_ing, expert_ing, threshold=1):
    out = []
    for i in items:
        if i in claude_ing.index and i in expert_ing.index:
            for d in DIMS:
                c, e = claude_ing.loc[i, d], expert_ing.loc[i, d]
                if pd.notna(c) and pd.notna(e) and abs(c - e) >= threshold:
                    out.append(f"**{i}**: Claude says {d} = {c:g}; experts say {e:.1f}")
    return out


# ---------------- logging & personas ----------------
def log_row(filename, row):
    path = OUT / filename
    row = {"timestamp": datetime.now().isoformat(timespec="seconds"), **row}
    pd.DataFrame([row]).to_csv(path, mode="a", header=not path.exists(), index=False)


def load_personas():
    path = OUT / "personas.json"
    return json.loads(path.read_text()) if path.exists() else {}


def save_persona(p):
    personas = load_personas()
    personas[p["name"]] = p
    (OUT / "personas.json").write_text(json.dumps(personas, indent=2))
