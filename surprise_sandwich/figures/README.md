# figures/

Results the analysis scripts write. The number at the front of each chart is its order in the README.

| File | Made by | What it shows |
|---|---|---|
| `1_agreement_leave_one_out.png` | `profiling_analysis.py` | Claude vs. each held-out employee, agreement with the other employees |
| `2_by_dimension.png` | `profiling_analysis.py` | Agreement and Claude's bias per flavor |
| `3_difference_heatmap.png` | `profiling_analysis.py` | Claude minus the employee average, per ingredient and flavor |
| `profiling_summary.txt` | `profiling_analysis.py` | The numbers behind charts 1–3 |
| `4_flavor_map_employees.png`, `4_flavor_map_claude.png` | `flavor_map.py` | Ingredients on a 2D flavor plane, grouped into 4 flavor classes |
| `6_survey_sandwiches_employees.png` | `recommend_from_survey.py` | Each survey respondent's taste target vs. their no-AI surprise sandwich |
| `survey_sandwiches_employees.csv`, `survey_sandwiches_claude.csv` | `recommend_from_survey.py` | Top 3 no-AI surprise sandwiches per respondent, using employee or Claude ingredient scores |
| `workflows/` | hand-made diagrams | Three workflow diagrams (inputs and scoring, web prototype, math), plus `workflow_3_math_slides/` with the math as 5 step-by-step slides. Each is a PNG with an SVG source |

Chart 5 (`5_flavor_signatures_*.png`) is made by `flavor_map.py` but hasn't been committed. The scripts also save SVG copies, which aren't committed.
