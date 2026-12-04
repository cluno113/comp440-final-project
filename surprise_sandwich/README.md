# 🥪 Surprise Sandwich

COMP 440 (Collective Intelligence) final project, Macalester College. Claire, Dino, Shaylee.

**Research question:** How well can domain expertise in food pairing be captured? We compare expert, crowd-aggregated, and LLM-generated sandwich recommendations for the Cheese Shop (Saint Paul, MN).

## What the app does
- **🤖 vs 🧀 Surprise me:** build a persona, then get two sandwiches. One comes from Claude (the agent). The other is the staff-designed menu sandwich that best matches your taste profile, computed from expert ratings with no AI involved. Rate both blind, then see the reveal: explanations, agreement scores, a radar chart, the experts' own words, and where Claude disagrees with the experts.
- **🥪 Log a real surprise sandwich:** order a real "surprise!" at the shop, log what the employee made, and compare it with what Claude would have made from the same information.

Every result is logged to `outputs/` as research data.

## Run it
```bash
pip install -r requirements.txt
streamlit run app.py
```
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

## Files
| File | What it is |
|---|---|
| `app.py` | Streamlit interface |
| `generator.py` | Data loading, prompt building, Claude calls, rule checking, comparisons, logging |
| `prompts/surprise_v1.txt` | The sandwich-maker prompt (versioned) |
| `data/ingredients_claude.csv` | Claude's 0–3 flavor scores for the 46 ingredients |
| `data/menu_sandwiches.csv` | Staff-designed menu sandwiches |
| `scripts/process_expert_form.py` | Google Form responses → expert data files |
| `scripts/profiling_analysis.py` | Claude vs. employee flavor scores → charts and summary in `figures/` |
| `figures/` | Analysis charts (PNG + SVG) and `profiling_summary.txt` |
| `outputs/*.csv` | Logged results (gitignored) |
