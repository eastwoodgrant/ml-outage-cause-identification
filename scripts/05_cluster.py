"""Hierarchical clustering of documented outages, with internal and external validation.

Input:  data/processed/observations_labeled.csv  (from 04_label_observations.py)
Output: data/processed/clusters.csv
        results/clustering_report.md
        results/figures/*.png

Feature sets (labels are never inputs):
  shape   BGP + Active Probing drop shape: relative drop, deepest sustained drop, longest
          drop (log minutes), persistence, post-event recovery, BGP/AP overlap
  timing  shape + local start hour (sin/cos), 24 h recurrence, log documented duration

Population: observations with every feature present, duration <= 72 h, and not overlapping
an earlier record on the same entity (likely duplicates).

Usage: .venv/bin/python scripts/05_cluster.py [--k K]   (default: best silhouette per run, k in 3..8)
Runs: each feature set on all scopes (`_all`) and on country scope only (`_country`).
"""
import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.cluster.hierarchy import dendrogram, fcluster, linkage
from scipy.spatial.distance import pdist, squareform
from sklearn.cluster import AgglomerativeClustering, KMeans
from sklearn.metrics import (adjusted_mutual_info_score, adjusted_rand_score,
                             calinski_harabasz_score, davies_bouldin_score, silhouette_score)
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
FIGS = RESULTS / "figures"
SEED = 0
K_RANGE = range(2, 11)
K_SENSITIVITY = range(3, 9)
MAX_DURATION_H = 72

SHAPE = [
    "bgp_drop", "bgp_deepest", "bgp_longest_log", "bgp_drop_persistence_fraction", "bgp_recovery",
    "ap_drop", "ap_deepest", "ap_longest_log", "ap_drop_persistence_fraction", "ap_recovery",
    "overlap",
]
TIMING = SHAPE + ["hour_sin", "hour_cos", "recur_24h", "duration_log"]
FEATURE_SETS = {"shape": SHAPE, "timing": TIMING}
BINARY = ["recur_24h"]
TOP_SHUTDOWN_COUNTRIES = ["IR", "IQ", "SY"]


def engineer(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    for s in ["bgp", "ap"]:
        # Declines as % of baseline. Negative values are rises; clip to [0, 100].
        out[f"{s}_drop"] = df[f"{s}_relative_drop_pct"].clip(0, 100)
        out[f"{s}_deepest"] = df[f"{s}_deepest_sustained_drop_pct"].clip(0, 100)
        out[f"{s}_longest_log"] = np.log1p(df[f"{s}_longest_drop_minutes"])
        # Post-event level as % of baseline. Clip the long upper tail (max ~17,000%).
        out[f"{s}_recovery"] = df[f"{s}_post_event_recovery_pct_of_baseline"].clip(0, 150)
    # Overlap is undefined when neither signal dropped: that is "no joint drop", so 0.
    neither = (df["bgp_longest_drop_minutes"] == 0) & (df["ap_longest_drop_minutes"] == 0)
    out["overlap"] = df["bgp_ap_drop_overlap"].where(~neither, 0.0)
    hour = df["local_start_hour"]
    out["hour_sin"] = np.sin(2 * np.pi * hour / 24)
    out["hour_cos"] = np.cos(2 * np.pi * hour / 24)
    out["recur_24h"] = df["recur_24h"].astype(float)
    out["duration_log"] = np.log1p(df["duration_h"])
    return out


def beta_cv(X: np.ndarray, labels: np.ndarray) -> float:
    """Mean intra-cluster distance / mean inter-cluster distance (lower is better)."""
    d = squareform(pdist(X))
    same = labels[:, None] == labels[None, :]
    iu = np.triu_indices_from(d, k=1)
    return d[iu][same[iu]].mean() / d[iu][~same[iu]].mean()


def internal_scores(X, labels) -> dict:
    return {
        "silhouette": silhouette_score(X, labels),
        "davies_bouldin": davies_bouldin_score(X, labels),
        "calinski_harabasz": calinski_harabasz_score(X, labels),
        "beta_cv": beta_cv(X, labels),
    }


def stability(X, k, n_boot=20, frac=0.8) -> float:
    """Mean ARI between the full Ward solution and Ward refit on 80% subsamples."""
    full = AgglomerativeClustering(n_clusters=k, linkage="ward").fit_predict(X)
    rng = np.random.default_rng(SEED)
    aris = []
    for _ in range(n_boot):
        idx = rng.choice(len(X), int(frac * len(X)), replace=False)
        sub = AgglomerativeClustering(n_clusters=k, linkage="ward").fit_predict(X[idx])
        aris.append(adjusted_rand_score(full[idx], sub))
    return float(np.mean(aris))


def permutation_p(labels, truth, stat, n=500) -> float:
    rng = np.random.default_rng(SEED)
    obs = stat(truth, labels)
    null = [stat(rng.permutation(truth), labels) for _ in range(n)]
    return (1 + sum(v >= obs for v in null)) / (n + 1)


def external(df, clusters, label_col) -> dict:
    lab = df[label_col].notna().to_numpy()
    y = df.loc[lab, label_col].astype(bool).to_numpy()
    c = clusters[lab]
    return {
        "n_labeled": int(lab.sum()),
        "ari": adjusted_rand_score(y, c),
        "ami": adjusted_mutual_info_score(y, c),
        "ami_perm_p": permutation_p(c, y, adjusted_mutual_info_score),
    }


def cluster_table(df, clusters, feats) -> pd.DataFrame:
    d = df.assign(cluster=clusters)
    g = d.groupby("cluster")
    lab = d[d["label_shutdown"].notna()]
    shut = lab[lab["label_shutdown"].astype(bool)]
    t = pd.DataFrame({
        "n": g.size(),
        "share_country": g["scope"].apply(lambda s: (s == "country").mean()),
        "share_asn": g["scope"].apply(lambda s: (s == "asn").mean()),
        "labeled": lab.groupby("cluster").size(),
        "shutdowns": shut.groupby("cluster").size(),
        "shutdown_countries": shut.groupby("cluster")["country_code"].nunique(),
        "kio_loose": g["label_shutdown_loose"].apply(lambda s: (s == True).sum()),
    }).fillna(0)
    t["shutdown_rate_labeled"] = t["shutdowns"] / t["labeled"].replace(0, np.nan)
    med = g[["bgp_drop", "ap_drop", "bgp_longest_log", "ap_longest_log", "overlap",
             "bgp_recovery", "ap_recovery", "duration_h", "local_start_hour"]].median()
    med["bgp_longest_min"] = np.expm1(med.pop("bgp_longest_log"))
    med["ap_longest_min"] = np.expm1(med.pop("ap_longest_log"))
    med["recur_24h_share"] = g["recur_24h"].mean()
    return t.join(med.add_prefix("med_"))


def fmt(df: pd.DataFrame, digits=2) -> str:
    """Markdown table without the optional tabulate dependency."""
    def cell(v):
        if isinstance(v, (float, np.floating)):
            return "" if np.isnan(v) else (f"{v:.0f}" if float(v).is_integer() and abs(v) >= 1 else f"{v:.{digits}f}")
        return str(v)
    idx = df.index.name or ""
    lines = ["| " + " | ".join([idx] + [str(c) for c in df.columns]) + " |",
             "|" + "---|" * (len(df.columns) + 1)]
    lines += ["| " + " | ".join([str(i)] + [cell(v) for v in row]) + " |"
              for i, row in zip(df.index, df.itertuples(index=False))]
    return "\n".join(lines)


def scale(data: pd.DataFrame, feats) -> np.ndarray:
    """z-score continuous features; keep binary features as 0/1.

    A rare binary feature z-scores to a large value (recur_24h: ~4.9 for the 1s), which let
    it dominate Ward distances on its own. Left as 0/1 it counts at most one unit.
    """
    X = data[feats].to_numpy(float).copy()
    cont = [i for i, f in enumerate(feats) if f not in BINARY]
    X[:, cont] = StandardScaler().fit_transform(X[:, cont])
    return X


def grouped_external(data, clusters, label_col="label_shutdown", n_boot=500) -> dict:
    """Country-grouped checks: bootstrap over countries, and AMI without the top 3 countries."""
    lab = data[label_col].notna().to_numpy()
    d = pd.DataFrame({"cc": data.loc[lab, "country_code"].to_numpy(),
                      "y": data.loc[lab, label_col].astype(bool).to_numpy(),
                      "c": clusters[lab]})
    groups = {cc: g for cc, g in d.groupby("cc")}
    keys = list(groups)
    rng = np.random.default_rng(SEED)
    boots = []
    for _ in range(n_boot):
        s = pd.concat([groups[keys[i]] for i in rng.integers(0, len(keys), len(keys))])
        if s["y"].nunique() == 2:
            boots.append(adjusted_mutual_info_score(s["y"], s["c"]))
    rest = d[~d["cc"].isin(TOP_SHUTDOWN_COUNTRIES)]
    return {
        "labeled_countries": len(keys),
        "ami_ci_lo": float(np.percentile(boots, 2.5)),
        "ami_ci_hi": float(np.percentile(boots, 97.5)),
        "ami_excl_top3": adjusted_mutual_info_score(rest["y"], rest["c"]) if rest["y"].nunique() == 2 else np.nan,
        "n_excl_top3": len(rest),
    }


def run(name, feats, data, k_override, report):
    X = scale(data, feats)
    Z = linkage(X, method="ward")

    rows = []
    for k in K_RANGE:
        labels = fcluster(Z, k, criterion="maxclust")
        row = {"k": k, **internal_scores(X, labels)}
        if k in K_SENSITIVITY:  # is the external result an artifact of the chosen k?
            row["stability"] = stability(X, k, n_boot=10)
            row["ami_strict"] = external(data, labels, "label_shutdown")["ami"]
        rows.append(row)
    sweep = pd.DataFrame(rows).set_index("k")
    k = k_override or int(sweep.loc[3:8, "silhouette"].idxmax())

    ward = fcluster(Z, k, criterion="maxclust")
    comps = {"ward": ward}
    for link in ["average", "complete"]:
        comps[link] = AgglomerativeClustering(n_clusters=k, linkage=link).fit_predict(X)
    comps["kmeans"] = KMeans(n_clusters=k, n_init=20, random_state=SEED).fit_predict(X)

    comp_rows = []
    for m, lab in comps.items():
        sizes = np.bincount(pd.factorize(lab)[0])
        comp_rows.append({
            "method": m, **internal_scores(X, lab),
            "largest_cluster_share": sizes.max() / len(lab),
            "ari_vs_ward": adjusted_rand_score(ward, lab),
            **{f"{lbl}_{k_}": v for lbl in ["strict", "loose"]
               for k_, v in external(data, lab, "label_shutdown" if lbl == "strict" else "label_shutdown_loose").items()
               if k_ != "n_labeled"},
        })
    comp = pd.DataFrame(comp_rows).set_index("method")
    stab = stability(X, k)
    table = cluster_table(data, ward, feats)
    ext = external(data, ward, "label_shutdown")
    grp = grouped_external(data, ward)
    summary = {"run": name, "n": len(X), "k": k, "silhouette": sweep.loc[k, "silhouette"],
               "stability": stab, "n_labeled": ext["n_labeled"], "ami": ext["ami"],
               "ami_perm_p": ext["ami_perm_p"], **grp}

    # Figures
    fig, ax = plt.subplots(figsize=(10, 4))
    dendrogram(Z, truncate_mode="lastp", p=30, color_threshold=Z[-(k - 1), 2], ax=ax, no_labels=True)
    ax.set_title(f"Ward dendrogram ({name} features, n={len(X)}), cut at k={k}")
    ax.set_ylabel("Ward distance")
    fig.tight_layout()
    fig.savefig(FIGS / f"dendrogram_{name}.png", dpi=150)
    plt.close(fig)

    prof = pd.DataFrame(X, columns=feats).assign(cluster=ward).groupby("cluster").mean()
    fig, ax = plt.subplots(figsize=(1 + 0.6 * len(feats), 0.6 * k + 1.5))
    im = ax.imshow(prof.to_numpy(), cmap="RdBu_r", vmin=-2, vmax=2, aspect="auto")
    ax.set_xticks(range(len(feats)), feats, rotation=60, ha="right")
    ax.set_yticks(range(k), [f"C{c} (n={(ward == c).sum()})" for c in prof.index])
    fig.colorbar(im, ax=ax, label="mean z-score (binary: share of 1s)")
    ax.set_title(f"Cluster profiles ({name})")
    fig.tight_layout()
    fig.savefig(FIGS / f"profiles_{name}.png", dpi=150)
    plt.close(fig)

    report += [
        f"## Run: `{name}` ({len(feats)} features, n = {len(X)})\n",
        f"Features: {', '.join(f'`{f}`' for f in feats)}\n",
        "### Ward k sweep (internal validation)\n",
        "Silhouette and Calinski-Harabasz: higher is better. Davies-Bouldin and BetaCV: lower is better. "
        f"`stability` (10 subsamples) and `ami_strict` are computed for k in {K_SENSITIVITY.start}..{K_SENSITIVITY.stop - 1} "
        "to show whether the external result depends on the chosen k.\n",
        fmt(sweep, 3) + "\n",
        f"**Chosen k = {k}** ({'set on the command line' if k_override else 'best silhouette for k in 3..8'}). "
        f"Bootstrap stability (mean ARI, 20 × 80% subsamples): **{stab:.2f}**.\n",
        "### Method comparison at the chosen k\n",
        "External scores compare clusters with `label_shutdown` (strict) and `label_shutdown_loose`; "
        "`*_ami_perm_p` is a permutation p-value (500 shuffles).\n",
        fmt(comp, 3) + "\n",
        "### Ward clusters\n",
        f"External (strict labels, n = {ext['n_labeled']}): ARI {ext['ari']:.3f}, AMI {ext['ami']:.3f}, "
        f"permutation p = {ext['ami_perm_p']:.3f}. Country-bootstrap 95% CI for AMI "
        f"({grp['labeled_countries']} labeled countries): [{grp['ami_ci_lo']:.3f}, {grp['ami_ci_hi']:.3f}]. "
        f"AMI without {'/'.join(TOP_SHUTDOWN_COUNTRIES)} (n = {grp['n_excl_top3']}): {grp['ami_excl_top3']:.3f}.\n",
        fmt(table) + "\n",
        f"![dendrogram](figures/dendrogram_{name}.png)\n",
        f"![profiles](figures/profiles_{name}.png)\n",
        "Documented cause group by cluster:\n",
        fmt(pd.crosstab(pd.Series(ward, name="cluster"), data["doc_cause_group"])) + "\n",
    ]
    return ward, summary


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--k", type=int, default=None)
    args = ap.parse_args()
    FIGS.mkdir(parents=True, exist_ok=True)

    df = engineer(pd.read_csv(ROOT / "data" / "processed" / "observations_labeled.csv"))
    df = df[(df["duration_h"] <= MAX_DURATION_H) & ~df["overlaps_earlier_record"]]
    data = df.dropna(subset=TIMING).reset_index(drop=True)

    report = [
        "# Clustering report\n",
        "Generated by `scripts/05_cluster.py`. Do not edit by hand.\n",
        "## Population\n",
        f"- {len(df)} documented observations with duration <= {MAX_DURATION_H} h and no overlapping duplicate record; "
        f"**{len(data)}** have every feature (dropped {len(df) - len(data)} with missing BGP/AP features).\n",
        f"- Scope: {data['scope'].value_counts().to_dict()}\n",
        f"- Strict shutdown labels: {data['label_shutdown'].value_counts().to_dict()}; "
        f"loose: {data['label_shutdown_loose'].value_counts().to_dict()}\n",
        f"- Documented cause group: {data['doc_cause_group'].value_counts().to_dict()}\n",
        "- The `_all` runs use the same rows, so their results can be compared directly. "
        "The `_country` runs keep only country-scope observations, since a country-wide drop "
        "and one ISP's drop aren't directly comparable.\n",
        f"- Binary features ({', '.join(BINARY)}) are left as 0/1; the rest are z-scored.\n",
    ]
    out = data[["event_id", "scope", "country_code", "start_utc", "label_shutdown",
                "label_shutdown_loose", "doc_cause_group"]].copy()
    details, summaries = [], []
    for fs_name, feats in FEATURE_SETS.items():
        for pop in ["all", "country"]:
            name = f"{fs_name}_{pop}"
            sub = data if pop == "all" else data[data["scope"] == "country"]
            clusters, summary = run(name, feats, sub.reset_index(drop=True), args.k, details)
            out.loc[sub.index, f"cluster_{name}"] = clusters
            summaries.append(summary)
            print(f"{name}: done")

    report += [
        "## Summary\n",
        "`ami` is against strict shutdown labels; `ami_ci_*` is a 95% bootstrap interval that "
        "resamples countries; `ami_excl_top3` drops "
        f"{'/'.join(TOP_SHUTDOWN_COUNTRIES)}, which supply most shutdown labels.\n",
        fmt(pd.DataFrame(summaries).set_index("run"), 3) + "\n",
    ] + details

    out.to_csv(ROOT / "data" / "processed" / "clusters.csv", index=False)
    (RESULTS / "clustering_report.md").write_text("\n".join(report))
    print("wrote results/clustering_report.md and data/processed/clusters.csv")


if __name__ == "__main__":
    main()
