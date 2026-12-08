"""Build a sandwich for each survey respondent from Cheese Shop ingredients, using flavor profiles only (no AI).

How it works
    1. Taste target: average the 0-3 flavor ratings each person gave their 3 favorite sandwiches.
    2. Likes / dislikes: find Cheese Shop ingredients named in their favorite sandwiches or in
       "Likes and dislikes". Up to 2 familiar ones get a small bonus (smaller for adventurous people),
       ingredients they say they love get a bigger one, and ones in a "hate" sentence are excluded.
       "too spicy" caps the sandwich's spicy score at 1.
    3. Search every core of exactly 1 bread, 1 protein and 1 cheese (2 x 11 x 15 = 330). For each core, add
       condiments and produce one at a time, each time taking the one that raises the score most, and stop
       when none raises it (at most 3 of each). So every condiment and produce on the sandwich is there because
       it brought the flavor closer to the target. Same rule as surpriseMatch() in web/prototype.html.
    4. Sandwich flavor profile = max of each dimension across its ingredients (same as generator.py).
       Score = closeness to the taste target (1 - mean absolute gap / 3) + familiarity bonus.
    5. Keep the top 3 sandwiches that differ by at least 2 ingredients.

Usage
    python scripts/recommend_from_survey.py "path/to/Cheese Shop Ingredient Flavor Profiles (Responses).csv" \
        data/employee_ratings_new_ingredients.csv                                                       # employee profiles
    python scripts/recommend_from_survey.py                                                                     # Claude's profiles

Reads   data/sandwich_preference.csv, data/ingredients_claude.csv
Writes  figures/6_survey_sandwiches_<source>.png/.svg   taste target vs. recommended sandwich, per person
        figures/survey_sandwiches_<source>.csv           top 3 sandwiches per person with scores
"""
import itertools
import re
import sys
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
matplotlib.rcParams["svg.fonttype"] = "none"
import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parent))
from flavor_map import FORM_DIMS as DIMS, load_profiles  # noqa: E402  (the survey has no bitter, so 8 flavors)

ROOT = Path(__file__).resolve().parent.parent
FIG = ROOT / "figures"
CORE = ["bread", "protein", "cheese"]   # exactly 1 of each
EXTRAS = ["condiment", "produce"]       # 0-3 of each, added while they improve the fit
MAX_EXTRA = 3
# survey wording -> Cheese Shop ingredient (only clear matches)
ALIASES = {
    "brie": "double-cream brie", "creme brie": "double-cream brie", "pickled red onion": "pickled onion",
    "pickled onions": "pickled onion", "pickled carrots": "pickled carrot", "jalapeño": "jalapeno",
    "mayo": "mayonnaise", "dijon": "dijon mustard", "lettuce": "romaine", "prosciutto di parma": "prosciutto",
    "roasted turkey": "turkey",
}


def score_of(cell):
    return int(str(cell)[0]) if pd.notna(cell) else np.nan  # "2 - Noticeable" -> 2


def find_ingredients(text, names):
    text = " " + re.sub(r"[^a-zñé\- ]", " ", str(text).lower()) + " "
    found = {n for n in names if f" {n} " in text}
    found |= {v for k, v in ALIASES.items() if f" {k} " in text and v in names}
    return found


def read_survey(names):
    df = pd.read_csv(ROOT / "data" / "sandwich_preference.csv")
    people = []
    for _, r in df.iterrows():
        cols = [c for c in df.columns if "flavor profile [" in c]
        ratings = np.array([[score_of(r[f"Sandwich #{i}: flavor profile [{d}"])
                             for d in ["Salty]", "Sweet]", "Acidic (tangy/sour)]", "Spicy (heat/bite)]",
                                       "Umami (savory/meaty)]", "Fatty (rich)]", "Crunchy]", "Creamy]"]]
                            for i in (1, 2, 3)], float)
        assert len(cols) == 24
        favorites = " ".join(str(r[f"Sandwich #{i}: {f}"]) for i in (1, 2, 3) for f in ("name or short description", "ingredients"))
        notes = str(r["Likes and dislikes"]) if pd.notna(r["Likes and dislikes"]) else ""
        hate_text = " ".join(s for s in re.split(r"[.!?]", notes) if re.search(r"hate|dislike|don.t like|no ", s, re.I))
        love_text = " ".join(s for s in re.split(r"[.!?]", notes) if not re.search(r"hate|dislike|don.t like", s, re.I))
        hates = find_ingredients(hate_text, names)
        loves = find_ingredients(love_text, names) - hates
        people.append({
            "name": str(r["Your first name"]).split()[0],  # first name only
            "target": np.nanmean(ratings, axis=0),
            "likes": find_ingredients(favorites, names) - hates - loves,  # in their favorite sandwiches
            "loves": loves,  # named directly in "Likes and dislikes"
            "hates": hates,
            "spicy_cap": 1 if re.search(r"spicy", hate_text, re.I) else 3,
            "adventure": int(r["How adventurous are you with sandwiches?"]) if pd.notna(r["How adventurous are you with sandwiches?"]) else 3,
            "diet": str(r["Dietary restrictions or allergies"]) if pd.notna(r["Dietary restrictions or allergies"]) else "",
            "notes": notes,
        })
    return people


def recommend(person, ing, top=3):
    exclude = set(person["hates"])
    if "veg" in person["diet"].lower():
        exclude |= set(ing.index[ing["category"] == "protein"])
    by = {c: [i for i in ing.index[ing["category"] == c] if i not in exclude] for c in CORE + EXTRAS}
    if not by["protein"]:
        by["protein"] = [None]  # vegetarian: no protein
    prof_of = {i: ing.loc[i, DIMS].values.astype(float) for c in by for i in by[c] if i}
    like_w = .015 * (6 - person["adventure"])  # adventure 5 -> small bonus, 1 -> big bonus
    liked, loved = person["likes"], person["loves"]
    spicy = DIMS.index("spicy")

    def evaluate(items):
        prof = np.max([prof_of[i] for i in items], axis=0)
        closeness = 1 - np.abs(prof - person["target"]).mean() / 3
        # familiarity: up to 2 liked ingredients count (so it doesn't just stuff in every favorite),
        # ingredients they explicitly said they love count more
        s = set(items)
        score = closeness + like_w * min(len(s & liked), 2) + .05 * min(len(s & loved), 2)
        if prof[spicy] > person["spicy_cap"]:
            score = -np.inf
        return score, closeness, prof

    cands = []
    for core in itertools.product(*(by[c] for c in CORE)):
        items = [i for i in core if i]
        score, closeness, prof = evaluate(items)
        counts = dict.fromkeys(EXTRAS, 0)
        while True:  # greedy: add the condiment or produce that improves the score most
            best = None
            for c in EXTRAS:
                if counts[c] >= MAX_EXTRA:
                    continue
                for n in by[c]:
                    if n in items:
                        continue
                    r = evaluate(items + [n])
                    if r[0] > (best[1][0] if best else score) + 1e-9:
                        best = (n, r, c)
            if not best:
                break
            items.append(best[0]); counts[best[2]] += 1
            score, closeness, prof = best[1]
        cands.append({"items": tuple(items), "profile": prof, "closeness": closeness, "score": score,
                      "liked_used": sorted(set(items) & (liked | loved))})

    picks = []
    for c in sorted(cands, key=lambda c: -c["score"]):
        s = set(c["items"])
        if all(len(s ^ set(p["items"])) >= 4 for p in picks):  # differ by >= 2 swaps
            picks.append(c)
        if len(picks) == top:
            break
    return picks


def main(responses=None):
    FIG.mkdir(exist_ok=True)
    ing, source = load_profiles(responses)
    people = read_survey(set(ing.index))
    rows = []
    ncol = 2 if len(people) > 1 else 1
    nrow = int(np.ceil(len(people) / ncol))
    fig, axes = plt.subplots(nrow, ncol, figsize=(6.5 * ncol, 6.3 * nrow), subplot_kw={"polar": True})
    axes = np.atleast_1d(axes).ravel()
    for ax in axes[len(people):]:
        ax.set_visible(False)
    angles = np.linspace(0, 2 * np.pi, len(DIMS), endpoint=False).tolist()
    for ax, p in zip(axes, people):
        picks = recommend(p, ing)
        print(f"\n{p['name']} (adventure {p['adventure']}/5) target: "
              + ", ".join(f"{d} {v:.1f}" for d, v in zip(DIMS, p["target"])))
        print(f"   loves: {sorted(p['loves']) or '-'} | in favorites: {sorted(p['likes']) or '-'} | excluded: {sorted(p['hates']) or '-'}"
              + (" | spicy capped at 1" if p["spicy_cap"] < 3 else ""))
        for rank, s in enumerate(picks, 1):
            cat_of = lambda i: ing.loc[i, "category"]
            bread = [i for i in s["items"] if cat_of(i) == "bread"][0]
            fill = [i for i in s["items"] if cat_of(i) != "bread"]
            print(f"   #{rank} on {bread}: {', '.join(fill)}  (closeness {s['closeness']:.2f}, liked: {s['liked_used'] or '-'})")
            rows.append({"person": p["name"], "rank": rank, "bread": bread, "fillings": "; ".join(fill),
                         "closeness": round(s["closeness"], 3), "score": round(s["score"], 3),
                         "liked_ingredients_used": "; ".join(s["liked_used"]),
                         **{f"target_{d}": round(v, 2) for d, v in zip(DIMS, p["target"])},
                         **{f"sandwich_{d}": round(v, 2) for d, v in zip(DIMS, s["profile"])}})
        best = picks[0]
        for vals, col, lab in [(p["target"], "#7A7363", "taste target (their favorites)"),
                               (best["profile"], "#d97a3a", "recommended sandwich")]:
            v = list(vals) + [vals[0]]
            ax.plot(angles + angles[:1], v, color=col, lw=2, label=lab)
            ax.fill(angles + angles[:1], v, color=col, alpha=.2)
        ax.set_xticks(angles, DIMS, fontsize=10)
        ax.set_ylim(0, 3)
        ax.set_yticks([1, 2, 3], ["1", "2", "3"], fontsize=8, color="#888")
        bread = [i for i in best["items"] if ing.loc[i, "category"] == "bread"][0]
        fill = [i for i in best["items"] if ing.loc[i, "category"] != "bread"]
        ax.set_title(f"{p['name']}\n{bread}: " + "\n".join(", ".join(fill[k:k + 3]) for k in range(0, len(fill), 3))
                     + f"\ncloseness {best['closeness']:.2f}", fontsize=10, pad=18)
    handles, labels = axes[0].get_legend_handles_labels()
    who = "Cheese Shop employees" if source == "employees" else "Claude"
    fig.legend(handles, labels, loc="lower center", ncol=2, frameon=False)
    fig.suptitle(f"Surprise sandwiches for each survey respondent\n(ingredient profiles from {who})", fontsize=14)
    fig.tight_layout(rect=(0, .04, 1, .94), h_pad=3)
    for ext in ("png", "svg"):
        fig.savefig(FIG / f"6_survey_sandwiches_{source}.{ext}", dpi=200)
    pd.DataFrame(rows).to_csv(FIG / f"survey_sandwiches_{source}.csv", index=False)


if __name__ == "__main__":
    main(sys.argv[1:] or None)
