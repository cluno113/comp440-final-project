# 🥪 Surprise Sandwich

COMP 440 (Collective Intelligence) final project, Macalester College. Claire, Dino, Shaylee.

**▶️ Try the app:** https://comp440-final-project-3nbeig8isdj5p6wykxgccn.streamlit.app/

**Research question:**\
How well can domain expertise in food pairing be captured? We compare expert, crowd-aggregated, and LLM-generated sandwich recommendations for the Cheese Shop (Saint Paul, MN).

**What we're recreating: the surprise sandwich.**\
"Surprise!" is an item on the Cheese Shop menu. The customer doesn't choose anything. The employee on the line builds it with 1 bread, 1 protein and 1 cheese, plus as many condiments and produce as they think it needs. Every sandwich this project generates, from Claude or from the no-AI method, follows that same rule so it could be ordered as a real surprise.

## What the app does
- **Surprise me:**\
  Type your name, then build your flavor persona the same way as the web prototype: **Build** your favorite sandwich from the Cheese Shop line (only the bread is required), **Rate** each ingredient 0–10 on the 8 flavors and see how your ratings compare with Claude's, then **Shape** the flavor you want on a radar chart. Your first shape becomes your taste profile; after that, each round counts 60% and your saved taste 40%. As in the prototype, your own ratings replace the stored scores for every ingredient you rated: Claude sees them in its prompt, and the menu match, radar chart and similarity score use them instead of Claude's or the experts' scores. Then you get two sandwiches. One comes from Claude (the agent). The other is the staff-designed menu sandwich that best matches your taste profile, computed from expert ratings with no AI involved. Rate both blind, then see the reveal: explanations, agreement scores, a radar chart, the experts' own words, and where Claude disagrees with the experts.
  - **Likes:** on the reveal, tap ♡ Like under either sandwich. Each liked sandwich adds 5% weight to your taste profile, up to 30%, pulling it toward the average flavor of the sandwiches you liked. Claude and the menu match use that blended profile from your next round on. (The prototype uses 10% per like, up to 40%.)
  - **Your name** is what keeps it: your taste profile, ingredient ratings and likes are saved under it on the `gallery-data` branch (`profiles/<name>.json`), so typing the same name on another visit picks them up. Profiles are public and not password-protected. Saving needs the same `GITHUB_TOKEN` as the gallery; without it, a profile lasts only that visit.
  - Claude builds a surprise sandwich from the Cheese Shop ingredient list: exactly 1 bread, 1 protein (a non-meat protein for vegetarians) and 1 cheese, plus any number of condiments and produce. If it breaks a rule, the app sends the errors back and asks once more.
- **Your likes:**\
  The Surprise me sandwiches you liked, as a gallery, with your saved taste next to the same taste with your likes added. Unlike a sandwich to take its weight back off.
- **Log a real surprise sandwich:**\
  Order a real "surprise!" at the shop, log what the employee made, and compare it with what Claude would have made from the same information. Type your Surprise me name to put your saved taste profile on the comparison chart. Tick "Add it to the public Gallery tab" to share it.
- **Gallery:**\
  Real surprise sandwiches that visitors logged and chose to share, newest first: photo, ingredients, rating, notes, and what Claude would have made instead. Posts are opt-in and public. Personas and flavor ratings are never posted.
- **About:**\
  This README, figures included, so visitors can see the research behind the app.

Every result is logged to `outputs/` as research data.

## Run it
The app is hosted on Streamlit Community Cloud at the link above. It redeploys on its own whenever `main` changes, and its Anthropic API key is stored in the app's Secrets on share.streamlit.io, not in this repo. Results it logs to `outputs/` are erased whenever the hosted app restarts.

To run it on your own computer:
```bash
pip install -r requirements.txt
streamlit run app.py
```
The analysis scripts in `scripts/` also need matplotlib (`pip install matplotlib`).

**Claude access** (either works):
- Put `ANTHROPIC_API_KEY=...` in a `.env` file (never commit it), **or**
- Have Claude Code installed and logged in. The app then calls `claude -p` automatically.

**Gallery posts** are saved as files on this repo's [`gallery-data`](https://github.com/cluno113/comp440-final-project/tree/gallery-data) branch, so they survive restarts. That branch is separate from `main`, so a new post doesn't redeploy the app. Anyone can view the gallery, but posting needs a GitHub token:
1. On GitHub, go to Settings → Developer settings → Fine-grained tokens and generate a new token. Under Repository access, choose only this repo. Under Permissions, set Contents to Read and write.
2. Add `GITHUB_TOKEN = "github_pat_..."` to the app's Secrets on share.streamlit.io, or `GITHUB_TOKEN=...` to your local `.env`.

Without a token, the gallery still shows posts, but the "Add it to the public Gallery tab" box is greyed out.

**Deleting posts:** add `GALLERY_ADMIN_PASSWORD = "..."` to the Secrets too. Then open **Moderator** at the bottom of the Gallery tab and sign in with that password, and each post gets a Delete button. Deleting takes a post off the `gallery-data` branch, but it stays in that branch's git history. You can also delete a post's files in `entries/` and `photos/` on GitHub.

To open the app on your phone during the presentation: run `streamlit run app.py --server.address 0.0.0.0` and open the "Network URL" it prints (your phone must be on the same Wi-Fi).

## Adding the expert data
1. Download the Google Form responses as a CSV.
2. Run `python scripts/process_expert_form.py "path/to/responses.csv" data/employee_ratings_new_ingredients.csv`.
   The second file holds the ratings for the 8 ingredients added later: the 6 add-on cheeses, balsamic and red wine vinegar (see Limitations).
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

We borrow the method remote sensing uses to classify land cover. Each ingredient is a "pixel," and its 8 flavor scores are its "spectral bands." K-means groups the ingredients into 4 flavor classes, and PCA flattens the 8 flavors onto a 2D "flavor plane." The shaded background works like a classified land-cover map, and the compass shows which way each flavor pulls.

| Employee classes | Claude classes |
|---|---|
| **umami + fatty (21):** meats, the original cheeses (except chèvre and brie), taleggio, mayo, butter, olive oil, avocado, egg | **umami + fatty (17):** meats, hard cheeses, taleggio, stilton, roquefort, tomato-garlic confit |
| **creamy + fatty (6):** brillat-savarin, truffle shuffle, cambozola, stilton, roquefort, double-cream brie | **fatty + creamy (13):** soft cheeses (brie, chèvre, mozzarella, the triple-creams, cambozola), mayo, butter, avocado, egg |
| **crunchy (9):** breads and greens | **crunchy + acidic (16):** breads, greens, mustards, hot sauces, pickles, red wine vinegar |
| **acidic + sweet (16):** jams, honey, chutney, quince, balsamic, mustards, hot sauces, pickled onion, giardiniera, chèvre, red wine vinegar | **sweet + acidic (6):** jams, honey, chutney, quince, balsamic |

Both agree on a crunchy group of breads and greens, and both lump meats with savory cheeses. Employees put the sharp condiments in with the sweet ones, while Claude groups them with the crunchy pickles and greens. The employees' creamy + fatty group is mostly the add-on bries and blues, which only one employee rated (see Limitations). Bacon is an outlier in both because it's the only item that is crunchy, fatty and umami at once.

![Flavor map, employee scores](figures/4_flavor_map_employees.png)
![Flavor map, Claude scores](figures/4_flavor_map_claude.png)

## Results: surprise sandwiches from the preference survey (no AI)
Run `python scripts/recommend_from_survey.py "path/to/responses.csv" data/employee_ratings_new_ingredients.csv` (employee scores) or with no argument (Claude's scores). It reads `data/sandwich_preference.csv`.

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

## Workflow diagrams
How the project fits together, in three views (all in `figures/workflows/`).

**1. Inputs and scoring**
![Workflow 1: inputs and scoring](figures/workflows/workflow_1_inputs_and_scoring.png)

**2. Web prototype**
![Workflow 2: web prototype](figures/workflows/workflow_2_web_prototype.png)

**3. The math** (overview, then step-by-step slides)
![Workflow 3: the math](figures/workflows/workflow_3_math.png)

| Step | Slide |
|---|---|
| 1. Taste target | ![](figures/workflows/workflow_3_math_slides/1_taste_target.png) |
| 2. Sandwich profile | ![](figures/workflows/workflow_3_math_slides/2_sandwich_profile.png) |
| 3. Closeness | ![](figures/workflows/workflow_3_math_slides/3_closeness.png) |
| 4. Surprise search | ![](figures/workflows/workflow_3_math_slides/4_surprise_search.png) |
| 5. Result and variants | ![](figures/workflows/workflow_3_math_slides/5_result_and_variants.png) |

## Limitations
- **Bitter was tried and dropped.** We added bitter as a 9th flavor after the employee ingredient form and the preference survey, then removed it. Only one employee could rate it (`data/employee_ratings_bitter.csv`, entered with `scripts/rate_bitter.py`), so it had no rater agreement. The survey never asked about bitterness, so it couldn't be part of anyone's taste target. And most ingredients aren't bitter: the employee rated 42 of the 52 at 0, and Claude rated 31 at 0. Both sets of bitter scores stay in the data files (`ingredients_claude.csv`, `ingredients_expert.csv`) as a record, but the app, the prototype and the analyses use the 8 flavors.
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
