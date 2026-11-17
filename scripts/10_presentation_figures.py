"""Static slide figures for the final presentation (docs/slides_final_draft.md).

Input:  data/processed/observations_labeled.csv, data/processed/du_2018_2021.csv
Output: results/figures/slides/*.png

Every number is recomputed from the data with the same functions as 05/06/08, so the
figures can't drift from the reports. Colors: the validated two-slot categorical palette
(blue #2a78d6, orange #eb6834; passes CVD and contrast checks on the light surface).
Text uses ink colors, never series colors; every chart with two series has a legend plus
direct labels.
"""
import importlib.util
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.cluster.hierarchy import fcluster, linkage

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "figures" / "slides"

SURFACE, INK, INK_2, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#e4e3df"
BLUE, ORANGE = "#2a78d6", "#eb6834"

plt.rcParams.update({
    "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
    "axes.edgecolor": GRID, "axes.labelcolor": INK_2, "xtick.color": INK_2, "ytick.color": INK_2,
    "text.color": INK, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8, "axes.axisbelow": True,
    "font.size": 11, "axes.titlesize": 13, "axes.titleweight": "bold", "axes.titlelocation": "left",
    "legend.frameon": False,
})


def _load(name, file):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / file)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def population(cl):
    df = cl.engineer(pd.read_csv(ROOT / "data" / "processed" / "observations_labeled.csv"))
    pop = df[(df["duration_h"] <= cl.MAX_DURATION_H) & ~df["overlaps_earlier_record"]]
    return df, pop.dropna(subset=cl.TIMING).reset_index(drop=True)


def save(fig, name):
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / name, dpi=200, bbox_inches="tight")
    plt.close(fig)
    print("wrote", (OUT / name).relative_to(ROOT))


def fig_funnel(df, pop):
    src = pd.read_csv(ROOT / "data" / "raw" / "investigated_ioda" / "Investigated IODA outages - Combined.csv")
    stages = [("Documented outage records", len(src)),
              ("Resolved, deduplicated, with features", len(df)),
              ("Clustered (≤ 72 h, no duplicate, complete)", len(pop)),
              ("Labeled shutdown or ordinary outage", int(pop["label_shutdown"].notna().sum()))]
    fig, ax = plt.subplots(figsize=(8, 3.2))
    y = np.arange(len(stages))[::-1]
    ax.barh(y, [n for _, n in stages], height=0.62, color=BLUE)
    for yi, (label, n) in zip(y, stages):
        ax.text(n + 90, yi, f"{n:,}", va="center", color=INK, fontsize=11, fontweight="bold")
    ax.set_yticks(y, [s for s, _ in stages])
    ax.grid(axis="y", visible=False)
    ax.set_xlim(0, len(src) * 1.12)
    ax.set_xlabel("observations")
    lab = pop["label_shutdown"].dropna().astype(bool)
    ax.set_title(f"From records to labeled outages  ({int(lab.sum())} shutdowns / {int((~lab).sum())} ordinary outages)")
    save(fig, "funnel.png")


def fig_ami_by_k(cl, pop):
    ks = list(range(3, 9))
    series = {}
    for name, d in [("Country-level outages", pop[pop["scope"] == "country"].reset_index(drop=True)),
                    ("All scopes mixed", pop)]:
        Z = linkage(cl.scale(d, cl.SHAPE), method="ward")
        series[name] = [cl.external(d, fcluster(Z, k, criterion="maxclust"), "label_shutdown")["ami"] for k in ks]
    fig, ax = plt.subplots(figsize=(7.5, 3.8))
    for (name, vals), color in zip(series.items(), [BLUE, ORANGE]):
        ax.plot(ks, vals, color=color, lw=2, marker="o", ms=8, mec=SURFACE, mew=2, label=name)
        ax.annotate(name, (ks[-1], vals[-1]), xytext=(10, 0), textcoords="offset points",
                    va="center", color=INK, fontsize=10)
    ax.set_xticks(ks)
    ax.set_xlim(2.7, 8.3)
    ax.set_ylim(0, max(max(v) for v in series.values()) * 1.3)
    ax.set_xlabel("number of clusters (k)")
    ax.set_ylabel("AMI vs. shutdown labels")
    ax.set_title("Agreement with shutdown labels holds at every k, only at country level")
    ax.legend(loc="upper left")
    ax.grid(axis="x", visible=False)
    save(fig, "ami_by_k.png")


def fig_ablation(cl, sup, pop):
    sets = [("Timing only", sup.TIMING_ONLY), ("Signal shape only", cl.SHAPE), ("Timing + shape", cl.TIMING)]
    lab = pop[pop["label_shutdown"].notna()]
    res = {}
    for pname, d in [("Country-level outages", lab[lab["scope"] == "country"]), ("All scopes", lab)]:
        y = d["label_shutdown"].astype(bool).to_numpy()
        g = d["country_code"].to_numpy()
        res[pname] = [sup.loco_auc_ci(sup.models()["random_forest"], d[f].to_numpy(float), y, g) for _, f in sets]
    fig, ax = plt.subplots(figsize=(8, 4))
    x = np.arange(len(sets))
    w = 0.36
    for i, ((pname, vals), color) in enumerate(zip(res.items(), [BLUE, ORANGE])):
        xs = x + (i - 0.5) * (w + 0.02)  # 2-point surface gap between adjacent bars
        auc = np.array([v[0] for v in vals])
        err = np.array([[v[0] - v[1] for v in vals], [v[2] - v[0] for v in vals]])
        ax.bar(xs, auc, width=w, color=color, label=pname)
        ax.errorbar(xs, auc, yerr=err, fmt="none", ecolor=INK_2, elinewidth=1.2, capsize=4)
        for xi, a in zip(xs, auc):
            ax.text(xi, 0.04, f"{a:.2f}", ha="center", va="bottom", color=SURFACE, fontsize=10, fontweight="bold")
    ax.axhline(0.5, color=INK_2, lw=1, ls="--")
    ax.set_xticks(x, [s for s, _ in sets])
    ax.set_ylim(0, 1.2)
    ax.set_yticks(np.arange(0, 1.01, 0.2))
    ax.set_ylabel("ROC AUC, leave-one-country-out")
    ax.set_title("Timing predicts shutdowns in unseen countries; signal shape does not")
    ax.legend(loc="upper left", ncols=2)
    ax.grid(axis="x", visible=False)
    ax.text(0, -0.17, "Random forest. Whiskers: 95% CI resampling countries. Dashed line: chance (0.5).",
            transform=ax.transAxes, color=INK_2, fontsize=9)
    save(fig, "ablation_auc.png")


def fig_eras(cl, pop):
    du = pd.read_csv(ROOT / "data" / "processed" / "du_2018_2021.csv")
    du = du[(du["duration_h"] <= cl.MAX_DURATION_H) & ~du["overlaps_earlier_record"]
            & du["label_shutdown"].notna()].dropna(subset=["local_start_hour", "recur_24h"])
    new = pop[pop["label_shutdown"].notna()]
    eras = [("2018–21", du), ("2022–24", new)]
    metrics = [("Start 04:00–08:00 local", lambda d: d["local_start_hour"].between(4, 7).mean()),
               ("Recurs at 24 h", lambda d: d["recur_24h"].astype(bool).mean())]
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.8), sharey=True)
    for ax, (mname, fn) in zip(axes, metrics):
        x = np.arange(len(eras))
        w = 0.36
        for i, (label, color) in enumerate([(True, BLUE), (False, ORANGE)]):
            vals = [fn(d[d["label_shutdown"].astype(str) == str(label)]) for _, d in eras]
            ns = [int((d["label_shutdown"].astype(str) == str(label)).sum()) for _, d in eras]
            xs = x + (i - 0.5) * (w + 0.02)
            ax.bar(xs, vals, width=w, color=color, label="Shutdowns" if label else "Ordinary outages")
            for xi, v, n in zip(xs, vals, ns):
                ax.text(xi, v + 0.015, f"{v:.0%}", ha="center", va="bottom", color=INK, fontsize=10)
        ax.set_xticks(x, [e for e, _ in eras])
        ax.set_title(mname, fontsize=12)
        ax.grid(axis="x", visible=False)
        ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0, decimals=0))
    axes[0].set_ylim(0, 0.7)
    axes[0].set_ylabel("share of labeled outages")
    axes[1].legend(loc="upper right")
    fig.suptitle("The timing signature is stable across eras", x=0.06, ha="left", fontsize=13, fontweight="bold")
    fig.tight_layout()
    save(fig, "timing_by_era.png")


def main():
    cl = _load("cluster", "05_cluster.py")
    sup = _load("supervised", "06_supervised_baseline.py")
    df, pop = population(cl)
    fig_funnel(df, pop)
    fig_ami_by_k(cl, pop)
    fig_ablation(cl, sup, pop)
    fig_eras(cl, pop)


if __name__ == "__main__":
    main()
