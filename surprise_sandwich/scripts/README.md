# scripts/

Run from the `surprise_sandwich/` folder. The Python scripts need matplotlib (`pip install matplotlib`).

| File | What it does | Writes to |
|---|---|---|
| `create_preference_form.gs` | Google Apps Script that builds the preference form (each ingredient rated 0–10 on 7 flavors). Paste it into script.google.com and run `createPreferenceForm` | Google Forms |
| `responses.py` | Shared helper: reads one or more employee response CSVs (the main form plus `data/employee_ratings_new_ingredients.csv`) as one row per employee, merging rows with the same first name. Every script below that takes response files accepts several | — |
| `process_expert_form.py` | Turns the employee Google Form responses (CSV) into expert ingredient scores | `data/` |
| `rate_bitter.py` | How the bitter ratings were entered: an employee rates each ingredient's bitterness 0–3 in the terminal (Claude's score hidden), then it rebuilds the expert file. Bitter was later dropped, so the ratings are a record only | `data/employee_ratings_bitter.csv`, `data/ingredients_expert.csv` |
| `profiling_analysis.py` | Compares Claude's ingredient scores with the employees' | `figures/` 1–3 |
| `flavor_map.py` | Flavor map: PCA flavor plane and k-means flavor classes | `figures/` 4–5 |
| `recommend_from_survey.py` | No-AI surprise sandwich for each survey respondent | `figures/` 6 and `survey_sandwiches_*.csv` |
