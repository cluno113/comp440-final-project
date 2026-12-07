# 🥪 Surprise Sandwich

COMP 440 (Collective Intelligence) final project, Macalester College. Claire, Dino, Shaylee.

**Research question:** How well can domain expertise in food pairing be captured? We compare expert, crowd-aggregated, and LLM-generated sandwich recommendations for the Cheese Shop (Saint Paul, MN).

**What we're recreating: the surprise sandwich.** "Surprise!" is an item on the Cheese Shop menu. The customer doesn't choose anything. The employee on the line builds it with 1 bread, 1 protein and 1 cheese, plus as many condiments and produce as they think it needs. Every sandwich this project generates, from Claude or from the no-AI method, follows that same rule so it could be ordered as a real surprise.

## What the app does
- **🤖 vs 🧀 Surprise me:** build a persona, then get two sandwiches. One comes from Claude (the agent). The other is the staff-designed menu sandwich that best matches your taste profile, computed from expert ratings with no AI involved. Rate both blind, then see the reveal: explanations, agreement scores, a radar chart, the experts' own words, and where Claude disagrees with the experts.
  - Claude builds a surprise sandwich from the Cheese Shop ingredient list: exactly 1 bread, 1 protein (a non-meat protein for vegetarians) and 1 cheese, plus any number of condiments and produce. If it breaks a rule, the app sends the errors back and asks once more.
- **🥪 Log a real surprise sandwich:** order a real "surprise!" at the shop, log what the employee made, and compare it with what Claude would have made from the same information.

Every result is logged to `outputs/` as research data.

## Run it
```bash
pip install -r requirements.txt
streamlit run app.py
```
The analysis scripts in `scripts/` also need matplotlib (`pip install matplotlib`).

**Claude access** (either works):
- Put `ANTHROPIC_API_KEY=...` in a `.env` file (never commit it), **or**
- Have Claude Code installed and logged in. The app then calls `claude -p` automatically.

To open the app on your phone during the presentation: run `streamlit run app.py --server.address 0.0.0.0` and open the "Network URL" it prints (your phone must be on the same Wi-Fi).

## Adding the expert data
1. Download the Google Form responses as a CSV.
2. Run `python scripts/process_expert_form.py "path/to/responses.csv"`.
3. Restart the app. The expert side now uses the employees' real scores and descriptive words.

## Results: profiling (Claude vs. employee flavor scores)
Run `python scripts/profiling_analysis.py "path/to/responses.csv"` to regenerate these charts in `figures/`.

- Claude's scores track the employee average closely (Spearman ρ = 0.78, mean absolute error 0.43 on the 0–3 scale).
- Claude agrees with the employee consensus more than any single employee does (leave-one-out ρ 0.74–0.79 for Claude vs. 0.50–0.71 for employees).
- Claude scores higher overall, most of all on "fatty" (+0.60).
- Caveat: only 4 raters.

![Leave-one-out agreement](figures/1_agreement_leave_one_out.png)
![Agreement and bias by dimension](figures/2_by_dimension.png)
![Claude minus employees, per ingredient](figures/3_difference_heatmap.png)

## Results: flavor map (ingredient "land cover")
Run `python scripts/flavor_map.py "path/to/responses.csv"` (employee scores) or `python scripts/flavor_map.py` (Claude's scores).

We borrow the method remote sensing uses to classify land cover. Each ingredient is a "pixel," and its 8 flavor scores are its "spectral bands." K-means groups the ingredients into 4 flavor classes, and PCA flattens the 8 flavors onto a 2D "flavor plane." The shaded background works like a classified land-cover map, and the compass shows which way each flavor pulls.

| Employee classes | Claude classes |
|---|---|
| **umami + fatty (23):** meats, all cheeses, mayo, butter, avocado | **umami + fatty (16):** meats and hard cheeses |
| | **fatty + creamy (10):** soft cheeses, mayo, butter, avocado, egg |
| **acidic + salty (9):** mustards, harissa, sriracha, pickled onion, giardiniera, chèvre | |
| **crunchy (9):** breads and greens | **crunchy + spicy (15):** breads, greens, mustards, hot sauces, pickles |
| **sweet + acidic (5):** jams, honey, chutney, quince | **sweet + acidic (5):** same 5 |

Both agree on the sweet and crunchy groups. Employees put creamy and savory items in one group but give the sharp condiments their own. Claude does the reverse. Bacon is an outlier in both because it's the only item that is crunchy, fatty and umami at once.

![Flavor map, employee scores](figures/4_flavor_map_employees.png)
![Flavor map, Claude scores](figures/4_flavor_map_claude.png)

## Results: surprise sandwiches from the preference survey (no AI)
Run `python scripts/recommend_from_survey.py "path/to/responses.csv"` (employee scores) or with no argument (Claude's scores). It reads `data/sandwich_preference.csv`.

How it builds each person's sandwich:
1. **Taste target:** average the 0–3 flavor ratings the person gave their 3 favorite sandwiches.
2. **Likes and dislikes:** find Cheese Shop ingredients named in their favorites or in "Likes and dislikes." Up to 2 familiar ingredients get a small bonus, which is smaller for more adventurous people. Ingredients they say they love get a bigger bonus. Anything in a "hate" sentence is excluded, and "too spicy" limits the sandwich's spicy score to 1.
3. **Search:** score every sandwich with exactly 1 bread, 1 protein, 1 cheese, 1 condiment and 1 produce (2 × 11 × 8 × 14 × 10 = 24,640 sandwiches). A sandwich's profile is the highest score among its ingredients on each flavor, the same way `generator.py` does it.
4. **Score:** closeness to the taste target (1 − mean gap ÷ 3) plus the familiarity bonus. The script keeps the top 3, each differing from the others by at least 2 ingredients.

Top picks using the employees' ingredient scores:

| Person | Bread | Protein | Cheese | Condiment | Produce | Closeness |
|---|---|---|---|---|---|---|
| Shaylee | ciabatta | soppressata | comté | mayonnaise | arugula | 0.91 |
| Claire | baguette | soppressata | mozzarella | dijon mustard | avocado | 0.92 |
| Dino | baguette | soppressata | sharp cheddar | olive oil | cucumber | 0.93 |
| Oscar | ciabatta | roast beef | manchego | mayonnaise | greens | 0.81 |

- Soppressata tops 3 of the 4 sandwiches because employees rated it high on salty, umami and fatty at once.
- With Claude's ingredient scores, the proteins shift to house smoked ham or prosciutto, and tomato-garlic confit shows up often. Which scores you use changes the recommendation.
- Matching flavor scores isn't the same as making a good sandwich. This method has no sense of which ingredients go well together, which is what we compare against Claude and the employees.
- Bread limits the fit. Oscar's favorites have almost no crunch, but both breads are crunchy.

![Surprise sandwiches from the survey](figures/6_survey_sandwiches_employees.png)

## Files
| File | What it is |
|---|---|
| `app.py` | Streamlit interface |
| `prototype.html` | Web prototype (pixel-style game): build your favorite, rate each ingredient 0–10, shape the flavor on a radar, then compare Claude's surprise sandwich with the closest menu sandwich. Open it in a browser, or use the published version at https://claude.ai/artifact/4k9Fh1BTCBfjpCyoC3uzVs |
| `generator.py` | Data loading, prompt building, Claude calls, rule checking, comparisons, logging |
| `prompts/surprise_v3.txt` | The sandwich-maker prompt (current): the surprise sandwich rule, exactly 1 bread, 1 protein and 1 cheese plus any number of condiments and produce |
| `prompts/surprise_v2.txt` | Earlier prompt: exactly 1 bread, 1 protein, 1 cheese, 1 condiment, 1-2 produce |
| `prompts/surprise_v1.txt` | Earlier prompt: 0-2 proteins, 1-2 condiments |
| `data/ingredients_claude.csv` | Claude's 0–3 flavor scores for the 45 ingredients |
| `data/menu.csv` | The Cheese Shop's menu as written: name, price, description and notes (add-ons like "make it fancy/stinky +2.5" and "bacon +2"). |
| `data/cheese_shop_menu.csv` | The same menu split into ingredients from our list, with protein, cheese, condiments and produce in separate columns (`;` between items), plus price and allowed add-ons. The first row is the surprise sandwich and its rule. The app scores the fixed sandwiches to find the one closest to a person's taste; the surprise and the cheese of the week (CSOTW) are skipped because they change. The `notes` column records each substitution, like smoked cheddar scored as cheddar. |
| `data/survey_sandwiches_employees.csv`, `data/survey_sandwiches_claude.csv` | Top 3 surprise sandwiches per survey respondent, from `recommend_from_survey.py` using employee or Claude ingredient scores. The script writes them to `figures/`; these are committed copies. |
| `data/sandwich_preference.csv` | Preference survey: each person's 3 favorite sandwiches with flavor ratings, likes and dislikes, and adventurousness |
| `scripts/create_preference_form.gs` | Google Apps Script that builds the new preference form: 3 favorite sandwiches, each ingredient rated 0–10 on salty, sweet, acidic, savory, fatty, crunchy and creamy. Run it at script.google.com (steps at the top of the file). |
| `scripts/process_expert_form.py` | Google Form responses → expert data files |
| `scripts/profiling_analysis.py` | Claude vs. employee flavor scores → charts and summary in `figures/` |
| `scripts/flavor_map.py` | Flavor map: PCA "flavor plane" + k-means flavor classes (remote-sensing style), for employee or Claude scores |
| `scripts/recommend_from_survey.py` | Surprise sandwich (no AI) for each `sandwich_preference.csv` respondent, one bread, protein, cheese, condiment and produce each (24,640 combos) |
| `figures/` | Analysis charts (PNG) and `profiling_summary.txt`. The scripts also write SVG copies, which aren't committed. |
| `outputs/*.csv` | Logged results (gitignored) |
