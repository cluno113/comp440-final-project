"""Turn the Google Form responses (expert ingredient ratings) into the app's expert data files.

Usage:
    python scripts/process_expert_form.py "path/to/Cheese Shop Ingredient Flavor Profiles (Responses).csv" \
        data/employee_ratings_new_ingredients.csv

    Give one or more response CSVs. They are combined into one row per employee (see scripts/responses.py), so an
    ingredient is averaged over everyone who rated it.
    The 8 ingredients added later (6 add-on cheeses, balsamic, red wine vinegar; data/employee_ratings_new_ingredients.csv) were rated by one employee only: their expert
    scores are that one person's ratings, and they have no agreement (std dev) values.
    Bitter was added after the form too. One employee's 0-3 bitter scores come from data/employee_ratings_bitter.csv
    (one row per ingredient; a blank means not rated yet and stays blank, never 0). Bitter has no agreement values.

Writes:
    data/ingredients_expert.csv     averaged 0-3 scores per ingredient (same columns as ingredients_claude.csv, plus bitter)
    data/expert_descriptions.csv    most common descriptive words per ingredient
    data/expert_agreement.csv       std dev across raters per ingredient x dimension (how much experts agree)
"""
import re
import sys
from collections import Counter
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from responses import read_responses  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DIMS = ["salty", "sweet", "acidic", "spicy", "umami", "fatty", "crunchy", "creamy"]   # the form's flavors
BITTER = ROOT / "data" / "employee_ratings_bitter.csv"
STOP = {"and", "a", "the", "very", "kind", "of", "bit", "little", "but", "with", "it", "is", "not", "really", "more", "too"}


def main(paths):
    resp = read_responses(paths)
    base = pd.read_csv(ROOT / "data" / "ingredients_claude.csv")[["ingredient", "category"]]

    rows, sds, words = [], [], []
    for ing, cat in base.itertuples(index=False):
        rec, sd = {"ingredient": ing, "category": cat}, {"ingredient": ing}
        for d in DIMS:
            # Google Forms grid columns look like: "brie [Salty]" or "brie [Acidic (tangy/sour)]"
            col = next((c for c in resp.columns
                        if c.lower().startswith(f"{ing} [") and c.lower().split("[")[1].startswith(d)), None)
            vals = resp[col].dropna().astype(str).str.extract(r"(\d)")[0].astype(float) if col else pd.Series(dtype=float)
            rec[d] = round(vals.mean(), 2) if len(vals) else None
            sd[d] = round(vals.std(), 2) if len(vals) > 1 else None
        rows.append(rec)
        sds.append(sd)

        desc_col = next((c for c in resp.columns if c.lower().startswith(f"{ing}: describe")), None)
        text = " ".join(resp[desc_col].dropna().astype(str)) if desc_col else ""
        tokens = [t for t in re.split(r"[^a-zA-Z\-]+", text.lower()) if len(t) > 2 and t not in STOP]
        words.append({"ingredient": ing, "words": ", ".join(w for w, _ in Counter(tokens).most_common(5))})

    expert = pd.DataFrame(rows)
    bitter = pd.read_csv(BITTER).set_index("ingredient")["bitter"] if BITTER.exists() else pd.Series(dtype=float)
    expert["bitter"] = expert["ingredient"].map(pd.to_numeric(bitter, errors="coerce"))
    print(f"Bitter: {expert['bitter'].notna().sum()} of {len(expert)} ingredients rated in {BITTER.name}.")
    expert.to_csv(ROOT / "data" / "ingredients_expert.csv", index=False)
    pd.DataFrame(words).to_csv(ROOT / "data" / "expert_descriptions.csv", index=False)
    pd.DataFrame(sds).to_csv(ROOT / "data" / "expert_agreement.csv", index=False)
    missing = [r["ingredient"] for r in rows if r["salty"] is None]
    print(f"Processed {len(resp)} responses for {len(rows)} ingredients.")
    if missing:
        print("No ratings found for:", missing)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1:])
