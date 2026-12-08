"""Rate each ingredient's bitterness (0-3) in the terminal, as an employee, into data/employee_ratings_bitter.csv.

One ingredient at a time, in menu order (bread, protein, cheese, condiment, produce). Claude's score is not shown,
so it can't anchor your rating. Every answer is saved right away, so you can quit and pick up later.

    0-3      rate it (0 = not bitter, 3 = very bitter)
    Enter    skip (keep the current rating, or leave it blank = not rated, never counted as 0)
    -        clear the rating
    b        go back one ingredient
    q        save and stop

When you finish (or quit), it rebuilds data/ingredients_expert.csv so the app uses your scores.

Usage (from surprise_sandwich/):
    .venv/bin/python scripts/rate_bitter.py            # every ingredient
    .venv/bin/python scripts/rate_bitter.py --unrated  # only the ones still blank
"""
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PATH = ROOT / "data" / "employee_ratings_bitter.csv"
FORM = ROOT / "data" / "Cheese Shop Ingredient Flavor Profiles (Responses) - Form Responses 1.csv"
NEW = ROOT / "data" / "employee_ratings_new_ingredients.csv"


def save(rows):
    with open(PATH, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["ingredient", "category", "bitter"], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def rebuild():
    """Copy the ratings into data/ingredients_expert.csv (needs pandas, which the project's .venv has)."""
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import process_expert_form
    except ImportError as e:
        print(f"\nSaved, but couldn't rebuild the expert file ({e}). Run:\n"
              f'  .venv/bin/python scripts/process_expert_form.py "{FORM.relative_to(ROOT)}" {NEW.relative_to(ROOT)}')
        return
    print()
    process_expert_form.main([str(FORM), str(NEW)])


def main(unrated_only=False):
    with open(PATH, newline="") as f:
        rows = list(csv.DictReader(f))
    todo = [i for i, r in enumerate(rows) if not (unrated_only and r["bitter"].strip())]
    if not todo:
        print("Every ingredient already has a bitter rating.")
        return
    print(__doc__.split("When you finish")[0].strip().split("\n\n", 1)[1])
    print(f"\n{len(todo)} ingredients to go.\n")

    k = 0
    while k < len(todo):
        r = rows[todo[k]]
        now = r["bitter"].strip()
        prompt = f"[{k + 1}/{len(todo)}] {r['ingredient']} ({r['category']})" + (f" [now {now}]" if now else "") + ": "
        try:
            ans = input(prompt).strip().lower()
        except EOFError:
            ans = "q"
        if ans == "q":
            break
        if ans == "b":
            k = max(0, k - 1)
            continue
        if ans == "":
            k += 1
            continue
        if ans == "-":
            r["bitter"] = ""
        elif ans in {"0", "1", "2", "3"}:
            r["bitter"] = ans
        else:
            print("  Type 0, 1, 2 or 3 (or Enter to skip, - to clear, b for back, q to quit).")
            continue
        save(rows)
        k += 1

    rated = sum(bool(r["bitter"].strip()) for r in rows)
    print(f"\nSaved. {rated} of {len(rows)} ingredients have a bitter rating.")
    rebuild()


if __name__ == "__main__":
    main(unrated_only="--unrated" in sys.argv[1:])
