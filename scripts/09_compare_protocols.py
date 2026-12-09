"""Compare the two clustering approaches under one shared validation protocol.

Input:  data/processed/observations_labeled.csv
Output: results/protocol_comparison.md

Methods (both fit separately within each scope: asn, region, country):
  complete7  Michael's notebooks/IODA-seven-feature-hierarchical-complete.ipynb: complete
             linkage, Euclidean, 7 raw features with log1p durations, standardized within
             scope. k = highest silhouette in 2..8 among cuts whose clusters are all >= 2% of
             the scope ("major clusters cover >= 98%" as fallback), as in his notebook.
  ward11     scripts/05_cluster.py: Ward on the 11 clipped/log shape features, standardized
             within scope. k = highest silhouette in 3..8.

Shared protocol:
  - same rows for both methods: duration <= 72 h, not a duplicate record, complete on both
    feature sets
  - k chosen without labels (rules above); AMI also reported for every k in 2..8
  - external validation on strict `label_shutdown`: AMI, permutation p, 95% CI resampling
    countries, AMI without IR/IQ/SY
  - stability: mean ARI between the full cut and refits on 80% subsamples
"""
import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.cluster.hierarchy import cut_tree, linkage
from scipy.spatial.distance import pdist, squareform
from sklearn.metrics import adjusted_rand_score, silhouette_score
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
SEED = 0
KS = range(2, 9)
SCOPES = ["asn", "region", "country"]

M_DURATION = ["bgp_longest_drop_minutes", "ap_longest_drop_minutes"]
M_FEATURES = ["bgp_relative_drop_pct", "ap_relative_drop_pct", *M_DURATION,
              "bgp_deepest_sustained_drop_pct", "ap_deepest_sustained_drop_pct", "bgp_ap_drop_overlap"]


def _cluster_module():
    spec = importlib.util.spec_from_file_location("cluster", ROOT / "scripts" / "05_cluster.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def complete7_points(d: pd.DataFrame) -> np.ndarray:
    x = d[M_FEATURES].copy()
    x[M_DURATION] = np.log1p(x[M_DURATION])
    return StandardScaler().fit_transform(x.to_numpy(float))


def cuts(X: np.ndarray, method: str) -> dict:
    tree = linkage(pdist(X), method=method)
    return {int(k): labels for k, labels in zip(KS, cut_tree(tree, n_clusters=list(KS)).T)}


def choose_k_complete(parts, sil, n) -> int:
    """Michael's rule: best silhouette among cuts with every cluster >= 2% of the scope,
    else among cuts whose >= 2% clusters (at least two) cover >= 98%, else best overall."""
    floor = np.ceil(0.02 * n)
    def sizes(k):
        return np.bincount(parts[k])
    ok = [k for k in KS if sizes(k).min() >= floor]
    if not ok:
        ok = [k for k in KS if (lambda s: (s >= floor).sum() >= 2 and s[s >= floor].sum() >= 0.98 * n)(sizes(k))]
    if not ok:
        ok = list(KS)
    return max(ok, key=lambda k: sil[k])


def stability(X, method, k, n_boot=10, frac=0.8) -> float:
    full = cuts(X, method)[k]
    rng = np.random.default_rng(SEED)
    out = []
    for _ in range(n_boot):
        idx = rng.choice(len(X), int(frac * len(X)), replace=False)
        sub = cut_tree(linkage(pdist(X[idx]), method=method), n_clusters=k).ravel()
        out.append(adjusted_rand_score(full[idx], sub))
    return float(np.mean(out))


def main():
    cl = _cluster_module()
    df = cl.engineer(pd.read_csv(ROOT / "data" / "processed" / "observations_labeled.csv"))
    df = df[(df["duration_h"] <= cl.MAX_DURATION_H) & ~df["overlaps_earlier_record"]]
    df = df.dropna(subset=M_FEATURES + cl.SHAPE)

    summary, sweeps = [], []
    for scope in SCOPES:
        d = df[df["scope"] == scope].reset_index(drop=True)
        n_lab = int(d["label_shutdown"].notna().sum())
        for name, X, method in [("complete7", complete7_points(d), "complete"),
                                ("ward11", cl.scale(d, cl.SHAPE), "ward")]:
            parts = cuts(X, method)
            D = squareform(pdist(X))
            sil = {k: silhouette_score(D, parts[k], metric="precomputed") for k in KS}
            k = choose_k_complete(parts, sil, len(d)) if name == "complete7" else max(range(3, 9), key=lambda k: sil[k])
            ami_by_k = {k_: cl.external(d, parts[k_], "label_shutdown")["ami"] for k_ in KS}
            ext = cl.external(d, parts[k], "label_shutdown")
            grp = cl.grouped_external(d, parts[k])
            sizes = np.bincount(parts[k])
            summary.append({
                "scope": scope, "method": name, "n": len(d), "n_labeled": n_lab, "k": k,
                "sizes": ", ".join(map(str, sorted(sizes, reverse=True))),
                "silhouette": sil[k], "stability": stability(X, method, k),
                "ami": ext["ami"], "ami_perm_p": ext["ami_perm_p"],
                "ami_ci_lo": grp["ami_ci_lo"], "ami_ci_hi": grp["ami_ci_hi"],
                "ami_excl_top3": grp["ami_excl_top3"],
            })
            sweeps.append({"scope": scope, "method": name, **{f"k={k_}": v for k_, v in ami_by_k.items()}})
            print(scope, name, "k =", k, "AMI", round(ext["ami"], 3))

    s = pd.DataFrame(summary).set_index(["scope", "method"])
    w = pd.DataFrame(sweeps).set_index(["scope", "method"])
    report = [
        "# Clustering protocol comparison\n",
        "Generated by `scripts/09_compare_protocols.py`. Do not edit by hand. "
        "See the script docstring for both methods and the shared protocol.\n",
        f"Population: {len(df)} observations (duration <= {cl.MAX_DURATION_H} h, no duplicate record, "
        f"complete on both feature sets). Strict labels: {df['label_shutdown'].value_counts().to_dict()}.\n",
        "## At the label-free k\n",
        cl.fmt(s, 3) + "\n",
        "## AMI against strict shutdown labels at every k\n",
        "Choosing k by looking at this table would be selecting on the labels; it is here only "
        "to show how much AMI depends on k.\n",
        cl.fmt(w, 3) + "\n",
    ]
    (ROOT / "results" / "protocol_comparison.md").write_text("\n".join(report))
    print("wrote results/protocol_comparison.md")


if __name__ == "__main__":
    main()
