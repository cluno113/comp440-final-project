# data/

Inputs the app and scripts read.

| File | What it is |
|---|---|
| `ingredients_claude.csv` | The 45 ingredients on the Cheese Shop line, each with its category (bread, protein, cheese, condiment, produce) and Claude's 0–3 score for salty, sweet, acidic, spicy, umami, fatty, crunchy and creamy |
| `cheese_shop_menu_original.csv` | The Cheese Shop menu as written: name, price, description, notes (add-ons like "make it fancy/stinky +2.5", "bacon +2") |
| `cheese_shop_menu.csv` | The same menu split into our ingredients: protein, cheese, condiments and produce in separate columns (`;` between items), price and allowed add-ons. Row 1 is the surprise sandwich and its rule. Used by `generator.py` and the prototype |
| `sandwich_preference.csv` | Preference survey responses: each person's 3 favorite sandwiches, flavor ratings, likes and dislikes, adventurousness. Read by `scripts/recommend_from_survey.py` |

Files `scripts/process_expert_form.py` creates here (not committed until the employee form is processed): `ingredients_expert.csv`, `expert_descriptions.csv`, `expert_agreement.csv`.
