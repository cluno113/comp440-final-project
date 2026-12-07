"""Profiling sub-question: how closely do Claude's ingredient flavor scores match the Cheese Shop employees'?

Usage:
    python scripts/profiling_analysis.py "path/to/Cheese Shop Ingredient Flavor Profiles (Responses).csv" \
        data/employee_ratings_new_ingredients.csv

Reads:
    one or more employee response CSVs (combined into one row per employee) and data/ingredients_claude.csv.
    Ingredients only one employee rated (the 8 added later: 6 add-on cheeses, balsamic, red wine vinegar) count in the Claude vs. employee-average results
    (figures 2-3, overall numbers) but not in the employee-vs-employee comparisons, which need 2 raters.
Writes (to figures/):
    1_agreement_leave_one_out.png/.svg  Claude vs. each held-out employee, agreement with the other employees
    2_by_dimension.png/.svg             agreement and Claude's bias per flavor dimension
    3_difference_heatmap.png/.svg       Claude minus employee average, per ingredient x dimension
    profiling_summary.txt               the headline numbers
"""
import itertools
import re
import sys
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
matplotlib.rcParams["svg.fonttype"] = "none"  # keep SVG text as text (smaller, searchable)
import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parent))
from responses import read_responses  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
FIG = ROOT / "figures"
DIMS = ["salty", "sweet", "acidic", "spicy", "umami", "fatty", "crunchy", "creamy"]
GREY, ORANGE = "#8a8f98", "#d97a3a"


def spearman(a, b):
    return pd.Series(np.asarray(a)).rank().corr(pd.Series(np.asarray(b)).rank())


def load(paths):
    """Return one row per ingredient x dimension: one column per employee, plus claude and expert (employee mean)."""
    resp = read_responses(paths)
    rows = []
    for col in resp.columns:
        m = re.match(r"(.+) \[(\w+)", col)  # e.g. "brie [Acidic (tangy/sour)]"
        if not m:
            continue
        ing, dim = m.group(1).strip().lower(), m.group(2).lower()
        for rater, v in enumerate(resp[col]):
            rows.append((rater, ing, dim, int(str(v)[0]) if pd.notna(v) else np.nan))  # "2 - Some" -> 2
    long = pd.DataFrame(rows, columns=["rater", "ingredient", "dim", "score"])
    P = long.pivot_table(index=["ingredient", "dim"], columns="rater", values="score")
    raters = list(P.columns)
    claude = pd.read_csv(ROOT / "data" / "ingredients_claude.csv")
    C = claude.melt(id_vars=["ingredient", "category"], value_vars=DIMS, var_name="dim", value_name="claude")
    P = P.join(C.set_index(["ingredient", "dim"]), how="inner")
    P["expert"] = P[raters].mean(axis=1)
    return P, raters


def main(paths):
    FIG.mkdir(exist_ok=True)
    P_all, R_all = load(paths)
    # Employee-vs-employee comparisons need 2+ raters per rating; Claude vs. the employee average uses everything.
    P = P_all[P_all[R_all].notna().sum(axis=1) >= 2]
    R = [r for r in R_all if P[r].notna().any()]
    single = sorted(set(P_all.index.get_level_values("ingredient")) - set(P.index.get_level_values("ingredient")))
    plt.rcParams.update({"font.size": 13, "axes.spines.top": False, "axes.spines.right": False})

    def save(fig, name):
        fig.tight_layout()
        for ext in ("png", "svg"):
            fig.savefig(FIG / f"{name}.{ext}", dpi=200)

    # 1. Leave-one-out: does Claude agree with the other employees as well as the held-out employee does?
    held, cl = [], []
    for r in R:
        others = P[[x for x in R if x != r]].mean(axis=1)
        held.append(spearman(P[r], others))
        cl.append(spearman(P.claude, others))
    x = np.arange(len(R))
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.bar(x - .2, held, .4, color=GREY, label="Held-out employee")
    ax.bar(x + .2, cl, .4, color=ORANGE, label="Claude")
    ax.set_xticks(x, [f"Employee {i + 1}\nheld out" for i in range(len(R))])
    ax.set_ylim(0, 1)
    ax.set_ylabel(f"Agreement with the other {len(R) - 1} employees\n(Spearman ρ over {len(P)} ratings)")
    ax.set_title("Claude matches the employee consensus better\nthan any single employee does")
    for i in range(len(R)):
        ax.text(i - .2, held[i] + .02, f"{held[i]:.2f}", ha="center")
        ax.text(i + .2, cl[i] + .02, f"{cl[i]:.2f}", ha="center")
    ax.legend(frameon=False, loc="lower right")
    save(fig, "1_agreement_leave_one_out")

    # 2. Per dimension: agreement and bias
    rho, bias, hum = [], [], []
    for d in DIMS:
        s = P_all.xs(d, level="dim")
        rho.append(spearman(s.claude, s.expert))
        bias.append((s.claude - s.expert).mean())
        s2 = P.xs(d, level="dim")
        hum.append(np.nanmean([spearman(s2[a], s2[b]) for a, b in itertools.combinations(R, 2)]))
    x = np.arange(len(DIMS))
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(13, 5))
    a1.bar(x - .2, hum, .4, color=GREY, label="Employee vs employee (avg pair)")
    a1.bar(x + .2, rho, .4, color=ORANGE, label="Claude vs employee average")
    a1.set_xticks(x, DIMS, rotation=30)
    a1.set_ylim(0, 1)
    a1.set_ylabel(f"Spearman ρ ({P_all.index.get_level_values('ingredient').nunique()} ingredients)")
    a1.set_title("Agreement by flavor dimension")
    a1.legend(frameon=False, fontsize=10, loc="upper left")
    a2.bar(x, bias, color=[ORANGE if b > 0 else GREY for b in bias])
    a2.axhline(0, color="k", lw=.8)
    a2.set_ylim(-.3, .72)
    a2.set_xticks(x, DIMS, rotation=30)
    a2.set_ylabel("Claude score − employee avg (0–3 scale)")
    a2.set_title('Claude scores higher overall, esp. "fatty"')
    for i, b in enumerate(bias):
        a2.text(i, b + (.02 if b > 0 else -.02), f"{b:+.2f}", va="bottom" if b > 0 else "top", ha="center", fontsize=11)
    save(fig, "2_by_dimension")

    # 3. Heatmap of differences, ingredients sorted by profile similarity (cosine)
    cos = P_all.groupby(level="ingredient").apply(
        lambda s: s.claude @ s.expert / np.linalg.norm(s.claude) / np.linalg.norm(s.expert))
    D = (P_all.claude - P_all.expert).unstack()[DIMS].loc[cos.sort_values().index]
    fig, ax = plt.subplots(figsize=(8, 15))
    im = ax.imshow(D.values, cmap="RdBu_r", vmin=-2.5, vmax=2.5, aspect="auto")
    ax.set_xticks(range(len(DIMS)), DIMS, rotation=40)
    ax.set_yticks(range(len(D)), [f"{i}  ({cos[i]:.2f})" for i in D.index], fontsize=10)
    for (i, j), v in np.ndenumerate(D.values):
        if abs(v) >= 1:
            ax.text(j, i, f"{v:+.1f}", ha="center", va="center", fontsize=8)
    ax.set_title("Claude − employee average, per ingredient\n(sorted by profile similarity, cosine in parentheses)", fontsize=12)
    fig.colorbar(im, ax=ax, shrink=.4, label="red = Claude higher, blue = employees higher")
    save(fig, "3_difference_heatmap")

    pairwise = np.mean([spearman(P[a], P[b]) for a, b in itertools.combinations(R, 2)])
    summary = "\n".join([
        f"raters: {len(R_all)}, ratings: {len(P_all)} ({len(P)} rated by 2+ employees)",
        f"rated by one employee only (left out of employee-vs-employee results): {', '.join(single) or 'none'}",
        f"Claude vs employee average: Spearman {spearman(P_all.claude, P_all.expert):.3f}, "
        f"MAE {(P_all.claude - P_all.expert).abs().mean():.3f} (0-3 scale)",
        f"employee vs employee (avg pair): Spearman {pairwise:.3f}",
        "leave-one-out (held-out employee / Claude vs the other employees): "
        + ", ".join(f"{h:.2f}/{c:.2f}" for h, c in zip(held, cl)),
        f"mean score: Claude {P_all.claude.mean():.3f}, employees {P_all.expert.mean():.3f}",
        "per-dimension bias (Claude - employees): " + ", ".join(f"{d} {b:+.2f}" for d, b in zip(DIMS, bias)),
    ])
    (FIG / "profiling_summary.txt").write_text(summary + "\n")
    print(summary)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1:])
