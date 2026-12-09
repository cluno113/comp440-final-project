# data/

Inputs the app and scripts read.

| File | What it is |
|---|---|
| `ingredients_claude.csv` | The 52 ingredients on the Cheese Shop line, including the 6 add-on cheeses, balsamic and red wine vinegar, each with its category (bread, protein, cheese, condiment, produce) and Claude's 0–3 score for salty, sweet, acidic, spicy, umami, fatty, crunchy and creamy. A `bitter` column is kept as a record of a flavor we tried and dropped; nothing uses it |
| `cheese_shop_menu_original.csv` | The Cheese Shop menu as written: name, price, description, notes (add-ons like "make it fancy/stinky +2.5", "bacon +2") |
| `cheese_addons.csv` | The cheeses behind the menu's add-ons: **make it fancy** (+$2.50) swaps in a triple-cream brie (brillat-savarin, truffle shuffle); **make it stinky** (+$2.50) swaps in a stinky cheese (taleggio, stilton, cambozola, roquefort). Their flavor scores are in `ingredients_claude.csv`, so employees rate them on the ingredient form like any other ingredient, and the prototype picks the one that best fits the customer's flavor profile |
| `employee_ratings_new_ingredients.csv` | Employee 0–3 ratings of the 8 ingredients added after the main form (the 6 add-on cheeses, balsamic, red wine vinegar), in the same column format as the ingredient form's responses (`taleggio [Salty]`, …), so `scripts/process_expert_form.py` can read it. One row per employee |
| `cheese_shop_menu.csv` | The same menu split into our ingredients: protein, cheese, condiments and produce in separate columns (`;` between items), price and allowed add-ons. Row 1 is the surprise sandwich and its rule. Used by `generator.py` and the prototype |
| `sandwich_preference.csv` | Preference survey responses: each person's 3 favorite sandwiches, flavor ratings, likes and dislikes, adventurousness. Read by `scripts/recommend_from_survey.py` |
| `Cheese Shop Ingredient Flavor Profiles (Responses) - Form Responses 1.csv` | The employee ingredient form responses (4 employees, no names). Pass it to the scripts together with `employee_ratings_new_ingredients.csv` |
| `employee_ratings_bitter.csv` | One employee's 0–3 bitter ratings, one row per ingredient, from when bitter was tried as a 9th flavor. Kept as a record; `scripts/process_expert_form.py` copies it into `ingredients_expert.csv`, but nothing uses it (see the main README's Limitations) |
| `Sandwich Preference Survey (Responses) - Form Responses 1.csv` | The preference survey export; same responses as `sandwich_preference.csv` |

Files `scripts/process_expert_form.py` creates here from those two employee files: `ingredients_expert.csv` (averaged 0–3 scores per ingredient, plus the unused bitter column from `employee_ratings_bitter.csv`), `expert_descriptions.csv` (most common describing words) and `expert_agreement.csv` (std dev across raters; blank for the 8 one-rater ingredients).
