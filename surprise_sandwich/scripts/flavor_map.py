"""Flavor map: put similar ingredients close together, the way remote sensing classifies land cover.

The analogy:
    pixel             -> ingredient
    spectral bands    -> the 9 flavor dimensions (salty, sweet, ... creamy, bitter)
    spectral signature-> an ingredient's 0-3 profile across those 9 "bands"
    unsupervised classification (k-means) -> "flavor classes" (like water / urban / vegetation)
    PCA               -> squash 9 bands onto a 2D "flavor plane" we can look at

Usage:
    python scripts/flavor_map.py "path/to/Cheese Shop Ingredient Flavor Profiles (Responses).csv" \
        data/employee_ratings_new_ingredients.csv                                                       # employee averages
    python scripts/flavor_map.py                                                                      # Claude's scores

Writes (to figures/):
    4_flavor_map_<source>.png/.svg         ingredients on the flavor plane, colored by flavor class
    5_flavor_signatures_<source>.png/.svg  "spectral signature" of each flavor class
    flavor_classes_<source>.csv            ingredient, category, flavor class, map x/y, 9 scores
"""
import re
import sys
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
matplotlib.rcParams["svg.fonttype"] = "none"
import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parent))
from responses import read_responses  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
FIG = ROOT / "figures"
FORM_DIMS = ["salty", "sweet", "acidic", "spicy", "umami", "fatty", "crunchy", "creamy"]   # on the employee form
DIMS = FORM_DIMS + ["bitter"]   # bitter was rated later by one employee: data/employee_ratings_bitter.csv
PALETTE = ["#d97a3a", "#3a7bd5", "#4caf50", "#c2185b", "#8e6bbf", "#e0b000", "#00897b", "#6d4c41"]
MARKERS = {"bread": "s", "protein": "o", "cheese": "D", "condiment": "^", "produce": "P"}
SEED = 440


def load_profiles(responses=None):
    """responses: None for Claude's scores, or one or more employee response CSV paths."""
    claude = pd.read_csv(ROOT / "data" / "ingredients_claude.csv")
    if not responses:
        return claude.set_index("ingredient"), "claude"
    resp = read_responses(responses)
    rows = []
    for col in resp.columns:
        m = re.match(r"(.+) \[(\w+)", col)  # "brie [Acidic (tangy/sour)]"
        if m:
            vals = resp[col].dropna().astype(str).str[0].astype(int)  # "2 - Some" -> 2
            rows.append((m.group(1).strip().lower(), m.group(2).lower(), vals.mean()))
    avg = pd.DataFrame(rows, columns=["ingredient", "dim", "score"]).pivot(index="ingredient", columns="dim", values="score")
    avg = avg[FORM_DIMS].join(claude.set_index("ingredient")[["category"]], how="inner")
    bitter = pd.read_csv(ROOT / "data" / "employee_ratings_bitter.csv").set_index("ingredient")["bitter"]
    avg["bitter"] = bitter.reindex(avg.index)
    if avg["bitter"].isna().any():
        sys.exit(f"No employee bitter rating for: {list(avg.index[avg['bitter'].isna()])} "
                 "(run scripts/rate_bitter.py --unrated)")
    return avg, "employees"


def pca(X):
    Xc = X - X.mean(axis=0)
    U, S, Vt = np.linalg.svd(Xc, full_matrices=False)
    explained = S ** 2 / (S ** 2).sum()
    return Xc @ Vt[:2].T, Vt[:2], explained[:2]


def kmeans(X, k, n_init=50, iters=100):
    rng = np.random.default_rng(SEED)
    best = None
    for _ in range(n_init):
        C = X[rng.choice(len(X), k, replace=False)]
        for _ in range(iters):
            lab = ((X[:, None] - C[None]) ** 2).sum(-1).argmin(1)
            newC = np.array([X[lab == j].mean(0) if (lab == j).any() else C[j] for j in range(k)])
            if np.allclose(newC, C):
                break
            C = newC
        inertia = ((X - C[lab]) ** 2).sum()
        if best is None or inertia < best[0]:
            best = (inertia, lab, C)
    return best[1], best[2]


def silhouette(X, lab):
    D = np.sqrt(((X[:, None] - X[None]) ** 2).sum(-1))
    s = []
    for i in range(len(X)):
        same = lab == lab[i]
        if same.sum() == 1:
            s.append(0)
            continue
        a = D[i, same].sum() / (same.sum() - 1)
        b = min(D[i, lab == j].mean() for j in set(lab) if j != lab[i])
        s.append((b - a) / max(a, b))
    return float(np.mean(s))


def name_class(centroid, third=False):
    """Name a class after its two strongest 'bands', e.g. 'fatty + umami'. third=True also adds a third band
    when it's tied with the second, to tell apart two classes that would otherwise share a name."""
    top = np.argsort(centroid)[::-1]
    if centroid[top[0]] < 1:
        return "mild / neutral"
    names = [DIMS[top[0]]] + ([DIMS[top[1]]] if centroid[top[1]] >= 1 else [])
    if third and len(names) == 2 and centroid[top[2]] >= 1 and centroid[top[1]] - centroid[top[2]] < .1:
        names.append(DIMS[top[2]])  # a third band tied with the second (e.g. fatty 2.16, umami 2.16, creamy 2.12)
    return " + ".join(names)


def main(responses=None, k=4):
    """k = number of flavor classes. 4 keeps classes interpretable; see the silhouette printout for alternatives."""
    FIG.mkdir(exist_ok=True)
    df, source = load_profiles(responses)
    X = df[DIMS].values.astype(float)

    # how well-separated the classes are for different k (higher = cleaner classes)
    scores = {kk: silhouette(X, kmeans(X, kk)[0]) for kk in range(3, 9)}
    print("silhouette by k:", {kk: round(v, 2) for kk, v in scores.items()}, "| using k =", k)
    lab, C = kmeans(X, k)
    # give each class a stable color from its standout "band", so maps from different sources line up
    band_color = {"umami": 0, "fatty": 0, "salty": 0, "creamy": 1, "crunchy": 2, "sweet": 3, "acidic": 4, "spicy": 4, "bitter": 5}
    standout = [DIMS[int(np.argmax(C[c] - np.delete(C, c, axis=0).mean(0)))] for c in range(k)]
    order, used = [], set()
    for c in sorted(range(k), key=lambda c: -np.max(C[c] - np.delete(C, c, axis=0).mean(0))):
        slot = band_color[standout[c]]
        if slot in used:
            slot = min(set(range(len(PALETTE))) - used)
        used.add(slot)
        order.append((slot, c))
    order = [c for _, c in sorted(order)]
    slots = sorted(used)
    remap = {old: new for new, old in enumerate(order)}
    lab = np.array([remap[l] for l in lab])
    C = C[order]
    colors = [PALETTE[sl] for sl in slots]
    names = [name_class(c) for c in C]
    key = lambda n: frozenset(n.split(" + "))
    names = [name_class(c, third=[key(m) for m in names].count(key(n)) > 1) for c, n in zip(C, names)]

    XY, loadings, expl = pca(X)
    df = df.assign(flavor_class=[names[l] for l in lab], x=XY[:, 0], y=XY[:, 1])
    df[["category", "flavor_class", "x", "y"] + DIMS].round(3).to_csv(FIG / f"flavor_classes_{source}.csv")

    plt.rcParams.update({"font.size": 12, "axes.spines.top": False, "axes.spines.right": False})
    who = "Cheese Shop employees (avg of raters)" if source == "employees" else "Claude"

    # ---- Figure 4: the flavor map ----
    fig, ax = plt.subplots(figsize=(15, 10))
    fig.subplots_adjust(left=.06, right=.79, top=.92, bottom=.07)
    # classified "land cover" background: each spot on the plane takes the class of its nearest ingredients
    pad = .35
    gx, gy = np.meshgrid(np.linspace(XY[:, 0].min() - pad, XY[:, 0].max() + pad, 400),
                         np.linspace(XY[:, 1].min() - pad, XY[:, 1].max() + pad, 400))
    G = np.c_[gx.ravel(), gy.ravel()]
    d2 = ((G[:, None] - XY[None]) ** 2).sum(-1)
    nn = np.argsort(d2, axis=1)[:, :3]
    votes = np.apply_along_axis(lambda r: np.bincount(r, minlength=k), 1, lab[nn])
    grid_lab = votes.argmax(1).reshape(gx.shape)
    near = np.sqrt(d2.min(1)).reshape(gx.shape) < .55  # only shade near real ingredients
    rgb = np.array([matplotlib.colors.to_rgb(colors[j]) for j in range(k)])
    img = np.ones(gx.shape + (4,))
    img[..., :3] = rgb[grid_lab]
    img[..., 3] = np.where(near, .16, 0)
    ax.imshow(img, origin="lower", extent=(gx.min(), gx.max(), gy.min(), gy.max()), aspect="auto", zorder=0)
    for j in range(k):
        col = colors[j]
        for cat, mk in MARKERS.items():
            sel = (lab == j) & (df["category"].values == cat)
            ax.scatter(XY[sel, 0], XY[sel, 1], c=col, marker=mk, s=90, edgecolor="white", lw=.8, zorder=3)
    for name, (x, y), (tx, ty) in zip(df.index, XY, _repel(XY)):
        ax.annotate(name, (x, y), xytext=(tx, ty), fontsize=9, zorder=4, va="center",
                    arrowprops=dict(arrowstyle="-", color="#999", lw=.5) if np.hypot(tx - x, ty - y) > .12 else None)
    # "band compass" inset: which way each flavor dimension pulls on the map
    ins = fig.add_axes([.81, .07, .16, .24])
    for d, (lx, ly) in zip(DIMS, loadings.T / np.abs(loadings).max()):
        ins.annotate("", xy=(lx, ly), xytext=(0, 0), arrowprops=dict(arrowstyle="->", color="#555", lw=1))
        ins.text(lx * 1.25, ly * 1.25, d, fontsize=8, ha="center", va="center", color="#333")
    ins.set_xlim(-1.5, 1.5)
    ins.set_ylim(-1.5, 1.5)
    ins.set_xticks([])
    ins.set_yticks([])
    ins.set_aspect("equal")
    ins.set_title("flavor compass", fontsize=9, color="#555")
    for sp in ins.spines.values():
        sp.set_visible(True)
        sp.set_color("#ccc")
    ax.axhline(0, color="#ccc", lw=.6, zorder=0)
    ax.axvline(0, color="#ccc", lw=.6, zorder=0)
    ax.set_xlabel(f"Flavor plane axis 1 ({expl[0]:.0%} of variation)")
    ax.set_ylabel(f"Flavor plane axis 2 ({expl[1]:.0%} of variation)")
    ax.set_title(f"Flavor map of Cheese Shop ingredients — scores from {who}\n"
                 "Close together = similar flavor. Colors = flavor classes (k-means on all 9 flavors). Compass = which way each flavor pulls.")
    class_handles = [plt.Line2D([], [], marker="o", ls="", color=colors[j], markersize=10,
                                label=f"{names[j]} ({(lab == j).sum()})") for j in range(k)]
    cat_handles = [plt.Line2D([], [], marker=mk, ls="", color="#777", markersize=9, label=cat) for cat, mk in MARKERS.items()]
    leg = ax.legend(handles=class_handles, title="Flavor class", loc="upper left", bbox_to_anchor=(1.01, 1), frameon=False)
    ax.add_artist(leg)
    ax.legend(handles=cat_handles, title="Category", loc="upper left", bbox_to_anchor=(1.01, .62), frameon=False)
    for ext in ("png", "svg"):
        fig.savefig(FIG / f"4_flavor_map_{source}.{ext}", dpi=200)

    # ---- Figure 5: spectral signatures of each class ----
    fig, ax = plt.subplots(figsize=(10, 5.5))
    for j in range(k):
        members = X[lab == j]
        col = colors[j]
        ax.plot(range(len(DIMS)), C[j], marker="o", color=col, lw=2.5, label=f"{names[j]} ({len(members)})")
    ax.set_xticks(range(len(DIMS)), DIMS)
    ax.set_ylim(0, 3.05)
    ax.set_yticks([0, 1, 2, 3], ["0 none", "1 a little", "2 noticeable", "3 dominant"])
    ax.set_ylabel("Average score")
    ax.set_xlabel('Flavor dimension (the "bands")')
    ax.set_title(f"Flavor signature of each class — like spectral signatures for land cover\nclass averages; scores from {who}")
    ax.legend(frameon=False, loc="upper left", bbox_to_anchor=(1.01, 1))
    fig.tight_layout()
    for ext in ("png", "svg"):
        fig.savefig(FIG / f"5_flavor_signatures_{source}.{ext}", dpi=200, bbox_inches="tight")

    for j in range(k):
        print(f"{names[j]:>22}: {', '.join(df.index[lab == j])}")


def _repel(XY, iters=800):
    """Nudge labels apart so they don't overlap (simple force layout; no extra packages)."""
    span = XY.max(0) - XY.min(0)
    P = XY / span  # work in normalized units
    T = P + np.array([.012, .0])
    w, h = .085, .022  # approx label box in normalized units
    for _ in range(iters):
        moved = False
        for i in range(len(T)):
            f = (P[i] + [.012, 0] - T[i]) * .05  # spring back to own point
            for j in range(len(T)):
                if i == j:
                    continue
                dx, dy = T[i] - T[j]
                if abs(dx) < w and abs(dy) < h:
                    f += [np.sign(dx) * (w - abs(dx)) * .1, (np.sign(dy) or 1) * (h - abs(dy)) * .5]
                    moved = True
            for j in range(len(P)):  # keep off other points
                dx, dy = T[i] - P[j]
                if j != i and abs(dx) < .02 and abs(dy) < .02:
                    f += [0, (np.sign(dy) or 1) * .004]
            T[i] += f
        if not moved:
            break
    return T * span


if __name__ == "__main__":
    main(sys.argv[1:] or None)
