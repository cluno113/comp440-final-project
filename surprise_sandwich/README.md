# 🥪 Surprise Sandwich

COMP 440 (Collective Intelligence) final project, Macalester College. Claire, Dino, Shaylee.

**Research question:**\
How well can domain expertise in food pairing be captured? We compare expert, crowd-aggregated, and LLM-generated sandwich recommendations for the Cheese Shop (Saint Paul, MN).

**What we're recreating: the surprise sandwich.**\
"Surprise!" is an item on the Cheese Shop menu. The customer doesn't choose anything. The employee on the line builds it with 1 bread, 1 protein and 1 cheese, plus as many condiments and produce as they think it needs. Every sandwich this project generates, from Claude or from the no-AI method, follows that same rule so it could be ordered as a real surprise.

## What the app does
- **Surprise me:**\
  Build your flavor persona the same way as the web prototype: **Build** your favorite sandwich from the Cheese Shop line (only the bread is required), **Rate** each ingredient 0–10 on the 9 flavors and see how your ratings compare with Claude's, then **Shape** the flavor you want on a radar chart. That shape becomes your taste profile. Then you get two sandwiches. One comes from Claude (the agent). The other is the staff-designed menu sandwich that best matches your taste profile, computed from expert ratings with no AI involved. Rate both blind, then see the reveal: explanations, agreement scores, a radar chart, the experts' own words, and where Claude disagrees with the experts.
  - Claude builds a surprise sandwich from the Cheese Shop ingredient list: exactly 1 bread, 1 protein (a non-meat protein for vegetarians) and 1 cheese, plus any number of condiments and produce. If it breaks a rule, the app sends the errors back and asks once more.
- **Log a real surprise sandwich:**\
  Order a real "surprise!" at the shop, log what the employee made, and compare it with what Claude would have made from the same information.
- **About:**\
  This README, figures included, so visitors can see the research behind the app.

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
2. Run `python scripts/process_expert_form.py "path/to/responses.csv" data/employee_ratings_new_ingredients.csv`.
   The second file holds the ratings for the 8 ingredients added later: the 6 add-on cheeses, balsamic and red wine vinegar (see Limitations).
   Bitter scores come from `data/employee_ratings_bitter.csv`, which the script reads automatically. The easiest way to fill it in is `.venv/bin/python scripts/rate_bitter.py`, which asks for each ingredient's bitterness (0–3) one at a time and rebuilds the expert file at the end.
3. Restart the app. The expert side now uses the employees' real scores and descriptive words.

## Results: profiling (Claude vs. employee flavor scores)
Run `python scripts/profiling_analysis.py "path/to/responses.csv" data/employee_ratings_new_ingredients.csv` to regenerate these charts in `figures/`.

- Claude's scores track the employee average closely (Spearman ρ = 0.78, mean absolute error 0.43 on the 0–3 scale).
- Claude agrees with the employee consensus more than any single employee does (leave-one-out ρ 0.74–0.79 for Claude vs. 0.51–0.71 for employees).
- Claude scores higher overall, most of all on "fatty" (+0.58).
- Caveat: only 4 raters. The 8 ingredients added later were rated by one employee, so they count toward the Claude vs. employee-average numbers but not the employee-vs-employee ones (see Limitations).

![Leave-one-out agreement](figures/1_agreement_leave_one_out.png)
![Agreement and bias by dimension](figures/2_by_dimension.png)
![Claude minus employees, per ingredient](figures/3_difference_heatmap.png)

## Results: flavor map (ingredient "land cover")
Run `python scripts/flavor_map.py "path/to/responses.csv" data/employee_ratings_new_ingredients.csv` (employee scores) or `python scripts/flavor_map.py` (Claude's scores).

We borrow the method remote sensing uses to classify land cover. Each ingredient is a "pixel," and its 9 flavor scores (including bitter) are its "spectral bands." K-means groups the ingredients into 4 flavor classes, and PCA flattens the 8 flavors onto a 2D "flavor plane." The shaded background works like a classified land-cover map, and the compass shows which way each flavor pulls.

| Employee classes | Claude classes |
|---|---|
| **umami + fatty (19):** meats (except bacon), the original cheeses (except chèvre and brie), mayo, butter, olive oil, avocado, egg | **umami + fatty (17):** meats, hard cheeses, taleggio, stilton, roquefort, tomato-garlic confit |
| **fatty + umami + creamy (8):** the add-on cheeses (brillat-savarin, truffle shuffle, taleggio, stilton, cambozola, roquefort), double-cream brie, bacon | **fatty + creamy (13):** soft cheeses (brie, chèvre, mozzarella, the triple-creams, cambozola), mayo, butter, avocado, egg |
| **crunchy (11):** breads, greens, giardiniera, house mustard | **crunchy + acidic (16):** breads, greens, mustards, hot sauces, pickles, red wine vinegar |
| **acidic + sweet (14):** jams, honey, chutney, quince, balsamic, dijon mustard, dijonnaise, hot sauces, tomato-garlic confit, pickled onion, chèvre, red wine vinegar | **sweet + acidic (6):** jams, honey, chutney, quince, balsamic |

Both agree on a crunchy group of breads and greens, and both lump meats with savory cheeses. Employees put most of the sharp condiments in with the sweet ones, while Claude groups them with the crunchy pickles and greens. Bitter changes the employee map the most: taleggio (bitter 2) and bacon (bitter 1) join the bries and blue cheeses in a rich, bitter-leaning group, and giardiniera and house mustard move to the crunchy group. Most of that rich group are add-on cheeses only one employee rated, and all the bitter scores come from one employee (see Limitations). Claude gives few ingredients much bitterness, so its classes are the same as with 8 flavors. Bacon is an outlier on Claude's map because it's the only item that is crunchy, fatty and umami at once.

![Flavor map, employee scores](figures/4_flavor_map_employees.png)
![Flavor map, Claude scores](figures/4_flavor_map_claude.png)

## Results: surprise sandwiches from the preference survey (no AI)
Run `python scripts/recommend_from_survey.py "path/to/responses.csv" data/employee_ratings_new_ingredients.csv` (employee scores) or with no argument (Claude's scores). It reads `data/sandwich_preference.csv`.

The survey asked respondents to rate their favorite sandwiches on 8 flavors, not bitter, so these sandwiches are matched on those 8. Bitter doesn't change them.

How it builds each person's sandwich:
1. **Taste target:**\
   Average the 0–3 flavor ratings the person gave their 3 favorite sandwiches.
2. **Likes and dislikes:**\
   Find Cheese Shop ingredients named in their favorites or in "Likes and dislikes." Up to 2 familiar ingredients get a small bonus, which is smaller for more adventurous people. Ingredients they say they love get a bigger bonus. Anything in a "hate" sentence is excluded, and "too spicy" limits the sandwich's spicy score to 1.
3. **Search:**\
   Try every base of exactly 1 bread, 1 protein and 1 cheese (2 × 11 × 15 = 330). For each base, add condiments and produce one at a time, each time taking the one that improves the score most, and stop when nothing improves it (at most 3 of each). That way every condiment and produce on the sandwich is there because it brings the flavor closer to the target, and a sandwich can end up with none. This is the same rule the web prototype uses for its no-AI sandwich. A sandwich's profile is the highest score among its ingredients on each flavor, the same way `generator.py` does it.
4. **Score:**\
   Closeness to the taste target (1 − mean gap ÷ 3) plus the familiarity bonus. The script keeps the top 3, each differing from the others by at least 2 ingredients.

Top picks using the employees' ingredient scores:

| Person | Bread | Protein | Cheese | Condiments | Produce | Closeness |
|---|---|---|---|---|---|---|
| Shaylee | ciabatta | soppressata | cheddar | mayonnaise | arugula, pickled onion | 0.88 |
| Claire | baguette | pecan chicken salad | taleggio | dijon mustard, olive oil, tomato jam | arugula | 0.95 |
| Dino | baguette | soppressata | manchego | olive oil | cucumber | 0.93 |
| Oscar | ciabatta | sous vide egg | manchego | mayonnaise | avocado, greens | 0.81 |

- Soppressata tops 2 of the 4 sandwiches because employees rated it high on salty, umami and fatty at once.
- Most sandwiches stop at 1–2 condiments and 1–2 produce: once those cover the flavors the base is missing, adding more only overshoots. Claire's target is the broadest, so hers takes 3 condiments.
- Shaylee's pickled onion is there because she said she loves it. It pushes her sandwich's acidity well past her target, but the love bonus outweighs that.
- Claire's top pick uses taleggio, one of the add-on cheeses rated by one employee only.
- With Claude's ingredient scores, the proteins shift to prosciutto, sesame tuna salad, turkey or roast beef, tomato-garlic confit shows up often, and two top picks (Shaylee's #3, Oscar's #1) have no condiment at all. Which scores you use changes the recommendation.
- Matching flavor scores isn't the same as making a good sandwich. This method has no sense of which ingredients go well together, which is what we compare against Claude and the employees.
- Bread limits the fit. Oscar's favorites have almost no crunch, but both breads are crunchy.

![Surprise sandwiches from the survey](figures/6_survey_sandwiches_employees.png)

## Limitations
- **Bitter was rated by one employee.** Bitter was added after the employee ingredient form and the preference survey. One employee rated all 52 ingredients' bitterness afterwards (`data/employee_ratings_bitter.csv`, made with `scripts/rate_bitter.py`), so the experts' bitter scores are one person's ratings with no rater-agreement values, and the survey respondents' taste targets have no bitter. The flavor maps include bitter. The agreement analysis and the survey sandwiches use only the 8 flavors everyone rated: agreement needs more than one rater, and the survey never asked about bitterness.
- **8 ingredients were rated by one employee.** The add-on cheeses (brillat-savarin and truffle shuffle for "make it fancy"; taleggio, stilton, cambozola and roquefort for "make it stinky") and two condiments (balsamic, red wine vinegar) were added after the other employees had filled out the ingredient form, and there wasn't time for them to rate the new ingredients. Their employee scores are one person's ratings (`data/employee_ratings_new_ingredients.csv`), not an average. They have no rater-agreement values, and the comparison with Claude for these ingredients reflects one person's palate. Anything built from the employee scores, like the employee flavor map and the no-AI survey sandwiches, carries the same caveat for these ingredients.

## Files
Each folder has its own README listing what every file in it is.

```
surprise_sandwich/
├── app.py              Streamlit app (run: streamlit run app.py)
├── generator.py        Data loading, prompt building, Claude calls, rule checking, comparisons, logging
├── requirements.txt    Packages for the app
├── data/               Inputs: ingredient flavor scores, the Cheese Shop menu, the preference survey
├── prompts/            Claude's sandwich-maker prompts (surprise_v3.txt is current; old/ keeps earlier versions)
├── scripts/            Analysis scripts and the Google Form builder
├── figures/            Charts and result tables the scripts write
├── web/                Web prototype (prototype.html)
└── outputs/            Results the app logs while it runs (not committed)
```

Key files:

| File | What it is |
|---|---|
| `data/ingredients_claude.csv` | Claude's 0–3 flavor scores for the 52 ingredients on the line |
| `data/cheese_addons.csv` | Which cheeses "make it fancy" (triple-cream brie) and "make it stinky" swap in |
| `data/cheese_shop_menu_original.csv` | The Cheese Shop menu as written, with prices and add-ons |
| `data/cheese_shop_menu.csv` | That menu split into our ingredients, used for menu matching. Row 1 is the surprise sandwich and its rule |
| `data/sandwich_preference.csv` | Preference survey responses |
| `prompts/surprise_v3.txt` | Current prompt: the surprise sandwich rule |
| `scripts/create_preference_form.gs` | Builds the new preference form in Google Forms |
| `web/prototype.html` | Web prototype; published at https://claude.ai/artifact/4k9Fh1BTCBfjpCyoC3uzVs |
