"""Reproducible country-level comparative clustering study.

Called by the seven notebooks in this directory. Original inputs are read-only.
"""
from pathlib import Path
from itertools import combinations
from collections import Counter
import hashlib
import importlib.metadata
import json
import platform
import runpy
import subprocess
import warnings

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.cluster.hierarchy import linkage, cut_tree, dendrogram, to_tree
from scipy.spatial.distance import pdist, squareform
from scipy.stats import fisher_exact, false_discovery_control
from sklearn.decomposition import PCA
from sklearn.metrics import adjusted_mutual_info_score, adjusted_rand_score, silhouette_score
from sklearn.mixture import GaussianMixture
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "results/comparative_clustering"
FIG = OUT / "figures"
MODELS = OUT / "models"
SEED = 17
SEEDS = (17, 41)
KS = range(2, 25)
COVS = ("diag", "tied", "full")
REG = 1e-5
SUBSAMPLES = 5
SIGNAL = [
    "bgp_relative_drop_pct", "ap_relative_drop_pct",
    "bgp_deepest_sustained_drop_pct", "ap_deepest_sustained_drop_pct",
    "bgp_longest_drop_minutes", "ap_longest_drop_minutes", "bgp_ap_drop_overlap",
]
DURATIONS = SIGNAL[4:6]
TEMPORAL = ["hour_sin", "hour_cos", "recurrence_24h", "documented_duration_log"]
CONFIGS = {"signal": SIGNAL, "temporal": TEMPORAL, "combined": SIGNAL + TEMPORAL}
MODEL_FEATURES = ["signal", "temporal", "combined"]
for folder in (OUT, FIG, MODELS):
    folder.mkdir(parents=True, exist_ok=True)


def save_json(name, obj):
    (OUT / name).write_text(json.dumps(obj, indent=2, default=str) + "\n", encoding="utf-8")


def save_csv(name, frame):
    frame.to_csv(OUT / name, index=False)


def read(name):
    return pd.read_csv(OUT / name, converters={"country_code": str, "ioda_entity_code": str})


def table(frame, digits=3):
    """Small Markdown table without an optional tabulate dependency."""
    def cell(value):
        if isinstance(value, (float, np.floating)):
            return f"{value:.{digits}g}" if np.isfinite(value) else ""
        return str(value).replace("|", "/").replace("\n", " ")
    header = list(frame.columns)
    rows = [header, ["---"] * len(header)] + frame.to_numpy().tolist()
    return "\n".join("| " + " | ".join(map(cell, row)) + " |" for row in rows)


def frame():
    return read("cohort.csv")


def raw_inputs(d, configuration):
    result = d[CONFIGS[configuration]].astype(float).copy()
    for name in DURATIONS:
        if name in result:
            result[name] = np.log1p(result[name])
    return result.to_numpy()


def transform(d, configuration, training=None):
    values = raw_inputs(d, configuration)
    continuous = np.array([name != "recurrence_24h" for name in CONFIGS[configuration]])
    scaler = StandardScaler()
    fitted = raw_inputs(training, configuration) if training is not None else values
    scaler.fit(fitted[:, continuous])
    values[:, continuous] = scaler.transform(values[:, continuous])
    return values, scaler


def prepare():
    features_path = ROOT / "data/processed/IODA-outage-features.csv"
    labels_path = ROOT / "data/processed/observations_labeled.csv"
    source = pd.read_csv(features_path, keep_default_na=False)
    for name in SIGNAL:
        source[name] = pd.to_numeric(source[name], errors="coerce")
    assert len(source) == source.event_id.nunique()
    labeled = pd.read_csv(labels_path, keep_default_na=False)
    for name in SIGNAL:
        labeled[name] = pd.to_numeric(labeled[name], errors="coerce")
    pd.testing.assert_frame_equal(
        source.set_index("event_id")[SIGNAL].sort_index(),
        labeled.set_index("event_id")[SIGNAL].sort_index(), check_exact=True,
    )
    module = runpy.run_path(str(ROOT / "scripts/04_label_observations.py"))
    timing = source.copy()
    timing["start_utc"] = pd.to_datetime(timing.start_utc, utc=True, format="mixed")
    timing["end_utc"] = pd.to_datetime(timing.end_utc, utc=True, format="mixed")
    timing = module["recurrence"](module["local_time"](timing))
    timing["duration_h"] = (timing.end_utc - timing.start_utc).dt.total_seconds() / 3600
    timing["hour_sin"] = np.sin(2 * np.pi * timing.local_start_hour / 24)
    timing["hour_cos"] = np.cos(2 * np.pi * timing.local_start_hour / 24)
    timing["recurrence_24h"] = timing.recur_24h.astype(float)
    timing["documented_duration_log"] = np.log1p(timing.duration_h)
    d = timing.merge(labeled[["event_id", "doc_cause", "doc_confirmation", "label_shutdown",
                              "local_start_hour", "recur_24h"]],
                     on="event_id", validate="one_to_one", suffixes=("", "_previous"))
    d["confirmed_cause"] = d.doc_cause.where(
        d.doc_confirmation.str.strip().str.casefold().eq("confirmed")
        & ~d.doc_cause.str.strip().str.casefold().isin(["", "unknown", "unable to find", "unconfirmed"]),
        "",
    )
    # Keep unknown binary labels unknown.
    d["shutdown"] = d.label_shutdown.astype(str).str.casefold().map({"true": 1, "false": 0})
    d["day"] = d.start_utc.dt.strftime("%Y-%m-%d")
    d["country_day_proxy"] = d.country_code + "/" + d.day
    previous_hour = pd.to_numeric(d.local_start_hour_previous, errors="coerce")
    changed_timing = d[(d.local_start_hour != previous_hour) & ~(d.local_start_hour.isna() & previous_hour.isna())]
    save_csv("timing_reconciliation.csv", changed_timing[[
        "event_id", "country", "country_code", "local_start_hour", "local_start_hour_previous"
    ]])
    country = d[d.scope.eq("country")].copy()
    # Inspect exact modeled duplicates, but retain distinct documented events.
    valid_signal = np.isfinite(country[SIGNAL]).all(axis=1)
    valid_time = np.isfinite(country[TEMPORAL]).all(axis=1) & country.local_start_hour.between(0, 23)
    valid_interval = country.duration_h.gt(0)
    excluded = country[~(valid_signal & valid_time & valid_interval)].copy()
    excluded["missing_signal"] = ~valid_signal.loc[excluded.index]
    excluded["missing_temporal"] = ~valid_time.loc[excluded.index]
    excluded["invalid_duration"] = ~valid_interval.loc[excluded.index]
    save_csv("excluded.csv", excluded)
    cohort = country[valid_signal & valid_time & valid_interval].sort_values("event_id").reset_index(drop=True)
    # Reuse the existing same-entity interval-overlap heuristic, retaining its flag.
    cohort["overlap_candidate"] = module["flag_overlaps"](cohort)
    cohort["duplicate_model_vector"] = cohort.duplicated(SIGNAL + TEMPORAL, keep=False)
    assert np.isfinite(cohort[SIGNAL + TEMPORAL]).all().all()
    assert cohort.event_id.is_unique
    save_csv("cohort.csv", cohort)
    cohort[SIGNAL + TEMPORAL].describe(percentiles=[.01, .1, .5, .9, .99]).T.to_csv(OUT / "feature_distributions.csv")
    cohort[SIGNAL + TEMPORAL].corr(method="spearman").to_csv(OUT / "feature_correlations.csv")
    boundaries = []
    for feature in SIGNAL:
        values = cohort[feature]
        boundaries.append(dict(feature=feature, zero=int(values.eq(0).sum()),
                               hundred=int(values.eq(100).sum()), negative=int(values.lt(0).sum()),
                               maximum=float(values.max()), minimum=float(values.min())))
    save_csv("feature_boundaries.csv", pd.DataFrame(boundaries))
    cohort[cohort.confirmed_cause.ne("")].groupby(
        ["confirmed_cause", "country_code"]).size().rename("observations").to_csv(OUT / "cause_country_counts.csv")
    paths = [
        "data/processed/IODA-outage-features.csv", "data/processed/observations_labeled.csv",
        "data/processed/IODA-seven-signal-timing-model.csv", "scripts/04_label_observations.py",
        "scripts/05_cluster.py", "scripts/09_compare_protocols.py",
    ]
    manifest = dict(
        commit=subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        input_hashes={p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in paths},
        dependencies={name: importlib.metadata.version(name) for name in
                      ["numpy", "pandas", "scipy", "scikit-learn", "matplotlib", "nbformat", "nbclient", "pytz"]},
        python=platform.python_version(), seeds=list(SEEDS), n_source=len(source),
        n_country=len(country), n_cohort=len(cohort),
        excluded_signal=int((~valid_signal).sum()), excluded_time=int((~valid_time).sum()),
        excluded_union=len(excluded), confirmed=int(cohort.confirmed_cause.ne("").sum()),
        cause_counts=cohort.loc[cohort.confirmed_cause.ne(""), "confirmed_cause"].value_counts().to_dict(),
        shutdown_counts=cohort.shutdown.value_counts(dropna=False).rename(index={np.nan: "missing"}).to_dict(),
        ambiguous_timezones=int(cohort.tz_ambiguous.sum()),
        overlaps=int(cohort.overlap_candidate.sum()),
        repeated_model_vectors=int(cohort.duplicate_model_vector.sum()),
        local_hour_corrections=len(changed_timing), subsamples=SUBSAMPLES,
        gmm=dict(seeds=list(SEEDS), n_init=3, max_iter=400, reg_covar=REG, covariance_types=COVS),
    )
    save_json("manifest.json", manifest)
    fig, axes = plt.subplots(1, 2, figsize=(13, 5), layout="constrained")
    im = axes[0].imshow(cohort[SIGNAL + TEMPORAL].corr(method="spearman"), vmin=-1, vmax=1, cmap="coolwarm")
    axes[0].set_xticks(range(11), SIGNAL + TEMPORAL, rotation=90, fontsize=6)
    axes[0].set_yticks(range(11), SIGNAL + TEMPORAL, fontsize=6)
    axes[0].set_title("Spearman feature correlations")
    fig.colorbar(im, ax=axes[0], shrink=.7)
    axes[1].hist(cohort.duration_h, bins=35)
    axes[1].set_yscale("log")
    axes[1].set_xlabel("Documented duration (hours)")
    axes[1].set_title("Duration distribution, log count axis")
    fig.savefig(FIG / "feature_analysis.png", dpi=140)
    plt.close(fig)
    return manifest


def external(d, labels):
    known = d.confirmed_cause.fillna("").ne("").to_numpy()
    shutdown = d.shutdown.notna().to_numpy()
    result = dict(cause_n=int(known.sum()), shutdown_n=int(shutdown.sum()))
    for name, use, y in [("cause", known, d.confirmed_cause), ("shutdown", shutdown, d.shutdown)]:
        truth = y.loc[use].astype(str)
        result[name + "_ami"] = adjusted_mutual_info_score(truth, labels[use]) if truth.nunique() > 1 else np.nan
        result[name + "_ari"] = adjusted_rand_score(truth, labels[use]) if truth.nunique() > 1 else np.nan
    return result


def internal(points, labels):
    distances = pdist(points)
    left, right = np.triu_indices(len(points), 1)
    same = labels[left] == labels[right]
    unique, sizes = np.unique(labels, return_counts=True)
    valid = 1 < len(unique) < len(points)
    return dict(
        silhouette=silhouette_score(squareform(distances), labels, metric="precomputed") if valid else np.nan,
        beta_cv=distances[same].mean() / distances[~same].mean() if same.any() and (~same).any() else np.nan,
        effective_clusters=len(unique), min_size=int(sizes.min()), max_size=int(sizes.max()),
        small_clusters=int((sizes < 5).sum()), sizes=",".join(map(str, sorted(sizes, reverse=True))),
    )


def subsamples(n):
    rng = np.random.default_rng(SEED)
    return [np.sort(rng.choice(n, int(.8 * n), replace=False)) for _ in range(SUBSAMPLES)]


def assignments_key(algorithm, config, k, covariance="none"):
    return f"{algorithm}_{config}_{k}_{covariance}"


def hierarchy(method):
    d = frame()
    records, assign = [], []
    for config in CONFIGS:
        x, _ = transform(d, config)
        tree = linkage(pdist(x), method=method)
        joblib.dump(tree, MODELS / f"{method}_{config}_tree.joblib")
        full = cut_tree(tree, n_clusters=list(KS))
        stability = np.empty((SUBSAMPLES, len(KS)))
        for i, idx in enumerate(subsamples(len(d))):
            sample, _ = transform(d.iloc[idx], config)
            cuts = cut_tree(linkage(pdist(sample), method=method), n_clusters=list(KS))
            stability[i] = [adjusted_rand_score(full[idx, j], cuts[:, j]) for j in range(len(KS))]
        for j, k in enumerate(KS):
            y = full[:, j]
            record = dict(algorithm=method, configuration=config, k=k, covariance="none",
                          stability=stability[:, j].mean(), stability_sd=stability[:, j].std(),
                          converged=True, **internal(x, y), **external(d, y))
            records.append(record)
            assign.extend(dict(event_id=e, algorithm=method, configuration=config, k=k,
                               covariance="none", cluster=int(c)) for e, c in zip(d.event_id, y))
        fig, ax = plt.subplots(figsize=(12, 4), layout="constrained")
        lower, upper = tree[-8, 2], tree[-7, 2]
        dendrogram(tree, truncate_mode="lastp", p=8, show_leaf_counts=True, ax=ax,
                   color_threshold=(lower + upper) / 2)
        ax.axhline((lower + upper) / 2, color="gray", ls="--")
        ax.set_title(f"{method.title()}, {config}, eight clusters; parentheses show collapsed member counts")
        ax.set_ylabel("Linkage distance")
        fig.savefig(FIG / f"dendrogram_{method}_{config}.png", dpi=140)
        plt.close(fig)
        print(method, config, "finished", flush=True)
    save_csv(f"{method}_scores.csv", pd.DataFrame(records))
    save_csv(f"{method}_assignments.csv", pd.DataFrame(assign))
    return pd.DataFrame(records)


def gmm_fit(points, k, covariance, seed=SEED, n_init=3):
    model = GaussianMixture(n_components=k, covariance_type=covariance, n_init=n_init,
                            max_iter=400, reg_covar=REG, random_state=seed, tol=1e-3)
    with threadpool_limits(limits=1), warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        model.fit(points)
    return model, [str(w.message) for w in caught]


def mixture():
    d = frame()
    records, assign, diagnostics, failures = [], [], [], []
    for config in CONFIGS:
        x, scaler = transform(d, config)
        for k in KS:
            for covariance in COVS:
                runs = []
                for seed in SEEDS:
                    try:
                        model, messages = gmm_fit(x, k, covariance, seed)
                        diagnostics.append(dict(configuration=config, k=k, covariance=covariance,
                            seed=seed, bic=model.bic(x), aic=model.aic(x), converged=model.converged_,
                            iterations=model.n_iter_, warnings=" | ".join(messages)))
                        runs.append((model.bic(x), model, seed))
                    except (ValueError, np.linalg.LinAlgError) as exc:
                        failures.append(dict(configuration=config, k=k, covariance=covariance,
                                             seed=seed, error=str(exc)))
                if not runs:
                    continue
                converged = [r for r in runs if r[1].converged_]
                _, model, seed = min(converged or runs, key=lambda item: item[0])
                y = model.predict(x)
                probs = model.predict_proba(x)
                entropy = -(probs * np.log(np.maximum(probs, 1e-300))).sum(axis=1) / np.log(k)
                random_ari = adjusted_rand_score(runs[0][1].predict(x), runs[-1][1].predict(x))
                stability = []
                for idx in subsamples(len(d)):
                    sample, _ = transform(d.iloc[idx], config)
                    fitted, _ = gmm_fit(sample, k, covariance)
                    stability.append(adjusted_rand_score(y[idx], fitted.predict(sample)))
                row = dict(algorithm="gmm", configuration=config, k=k, covariance=covariance,
                           seed=seed, converged=bool(model.converged_), bic=model.bic(x), aic=model.aic(x),
                           log_likelihood=model.score(x), iterations=model.n_iter_,
                           seed_ari=random_ari, stability=np.mean(stability), stability_sd=np.std(stability),
                           max_probability_median=np.median(probs.max(axis=1)),
                           uncertain_fraction=np.mean(probs.max(axis=1) < .8),
                           entropy_mean=entropy.mean(), min_effective_mass=probs.sum(axis=0).min(),
                           **internal(x, y), **external(d, y))
                records.append(row)
                key = assignments_key("gmm", config, k, covariance)
                joblib.dump(model, MODELS / f"{key}.joblib")
                assign.extend(dict(event_id=e, algorithm="gmm", configuration=config, k=k,
                                   covariance=covariance, cluster=int(c)) for e, c in zip(d.event_id, y))
            # Checkpoint the whole completed grid so a failed kernel can be diagnosed.
            save_csv("gmm_scores.csv", pd.DataFrame(records))
            save_csv("gmm_initializations.csv", pd.DataFrame(diagnostics))
            save_json("gmm_failures.json", failures)
            print("gmm", config, k, flush=True)
        save_csv("gmm_assignments.csv", pd.DataFrame(assign))
    return pd.DataFrame(records)


def all_results():
    scores = pd.concat([read(f"{a}_scores.csv") for a in ("ward", "complete", "gmm")], ignore_index=True)
    assignments = pd.concat([read(f"{a}_assignments.csv") for a in ("ward", "complete", "gmm")], ignore_index=True)
    assignments["covariance"] = assignments.covariance.fillna("none")
    return scores, assignments


def select_hierarchy(g):
    # Common label-independent selection for both linkages.
    size = g[g.min_size >= np.ceil(.02 * len(frame()))]
    stable = size[size.stability >= .5]
    candidates = stable if len(stable) else size
    reason = "size and stability" if len(stable) else "size preference only"
    if not len(candidates):
        candidates = g
        reason = "diagnostic fallback"
    chosen = candidates.sort_values(["silhouette", "k"], ascending=[False, True]).iloc[0].copy()
    chosen["selection_reason"] = reason
    return chosen


def select_gmm(g):
    ok = g[g.converged & g.effective_clusters.eq(g.k) & g.min_size.ge(5)]
    stable = ok[ok.stability.ge(.5)]
    candidates = stable if len(stable) else ok
    reason = "BIC, size and stability" if len(stable) else "BIC and size; stability below preference"
    if not len(candidates):
        candidates = g[g.converged]
        reason = "converged BIC diagnostic fallback"
    chosen = candidates.sort_values("bic").iloc[0].copy()
    chosen["selection_reason"] = reason
    return chosen


def membership(assignments, row, d=None):
    d = frame() if d is None else d
    subset = assignments[
        assignments.algorithm.eq(row.algorithm) & assignments.configuration.eq(row.configuration)
        & assignments.k.eq(row.k) & assignments.covariance.eq(row.covariance)
    ].set_index("event_id")
    return subset.reindex(d.event_id).cluster.to_numpy(dtype=int)


def compare():
    scores, assignments = all_results()
    selections = []
    for (algorithm, config), g in scores.groupby(["algorithm", "configuration"]):
        chosen = select_gmm(g) if algorithm == "gmm" else select_hierarchy(g)
        selections.append(dict(chosen, role="selected"))
        eight = g[g.k.eq(8)]
        fixed = select_gmm(eight) if algorithm == "gmm" else eight.iloc[0]
        selections.append(dict(fixed, role="eight"))
        best = g.sort_values("cause_ami", ascending=False).iloc[0]
        selections.append(dict(best, role="exploratory cause maximum"))
    selected = pd.DataFrame(selections)
    save_csv("all_scores.csv", scores)
    save_csv("all_assignments.csv", assignments)
    save_csv("model_summary.csv", selected)
    d = frame()
    probabilities = []
    for row in selected[selected.algorithm.eq("gmm") & selected.role.isin(["selected", "eight"])].itertuples():
        model = joblib.load(MODELS / f"{assignments_key('gmm', row.configuration, row.k, row.covariance)}.joblib")
        x, _ = transform(d, row.configuration)
        p = model.predict_proba(x)
        for i, event in enumerate(d.event_id):
            for c in range(row.k):
                probabilities.append(dict(event_id=event, configuration=row.configuration, role=row.role,
                                          k=row.k, covariance=row.covariance, component=c, probability=p[i, c]))
    save_csv("gmm_probabilities.csv", pd.DataFrame(probabilities))
    fig, axes = plt.subplots(3, 3, figsize=(14, 10), layout="constrained")
    for i, config in enumerate(CONFIGS):
        for a in ("ward", "complete", "gmm"):
            g = scores[scores.configuration.eq(config) & scores.algorithm.eq(a)]
            if a == "gmm":
                g = g.loc[g.groupby("k").bic.idxmin()].sort_values("k")
            for j, metric in enumerate(["silhouette", "stability", "cause_ami"]):
                axes[i, j].plot(g.k, g[metric], marker=".", label=a)
                axes[i, j].set_title(f"{config} / {metric}")
                axes[i, j].set_xlabel("Clusters or components")
        axes[i, 0].legend()
    fig.savefig(FIG / "metric_curves.png", dpi=140)
    plt.close(fig)
    fig, axes = plt.subplots(3, 2, figsize=(12, 9), layout="constrained")
    for i, config in enumerate(CONFIGS):
        for cov, g in scores[scores.algorithm.eq("gmm") & scores.configuration.eq(config)].groupby("covariance"):
            for j, metric in enumerate(["bic", "aic"]):
                axes[i, j].plot(g.k, g[metric], label=cov)
                axes[i, j].set_title(f"GMM {config} / {metric.upper()}")
        axes[i, 0].legend()
    fig.savefig(FIG / "gmm_information_criteria.png", dpi=140)
    plt.close(fig)
    fixed = selected[selected.role.eq("eight")].copy()
    columns = ["algorithm", "configuration", "k", "covariance", "silhouette", "beta_cv", "stability",
               "cause_ami", "shutdown_ami", "min_size"]
    save_csv("eight_comparison.csv", fixed[columns])
    fig, ax = plt.subplots(figsize=(9, 5), layout="constrained")
    values = fixed[["silhouette", "stability", "cause_ami", "shutdown_ami"]].to_numpy()
    ax.imshow(values, vmin=0, vmax=1, cmap="Blues")
    ax.set_yticks(range(len(fixed)), fixed.algorithm + " / " + fixed.configuration)
    ax.set_xticks(range(4), ["Silhouette", "Stability", "Cause AMI", "Shutdown AMI"])
    for i in range(len(fixed)):
        for j in range(4):
            ax.text(j, i, f"{values[i,j]:.2f}", ha="center", va="center", color="black")
    fig.savefig(FIG / "eight_metric_heatmap.png", dpi=150)
    plt.close(fig)
    comparisons = []
    for config in CONFIGS:
        choices = fixed[fixed.configuration.eq(config)]
        for a, b in combinations(choices.itertuples(), 2):
            y, z = membership(assignments, a), membership(assignments, b)
            comparisons.append(dict(configuration=config, left=a.algorithm, right=b.algorithm,
                                    ari=adjusted_rand_score(y, z),
                                    ami=adjusted_mutual_info_score(y, z)))
            pd.crosstab(y, z).to_csv(OUT / f"contingency_{config}_{a.algorithm}_{b.algorithm}.csv")
    save_csv("cross_algorithm_agreement.csv", pd.DataFrame(comparisons))
    # A bounded weighting check gives the temporal block half its original weight.
    weighted = []
    for method in ("ward", "complete"):
        x, _ = transform(d, "combined")
        x[:, 7:] *= .5
        y = cut_tree(linkage(pdist(x), method=method), n_clusters=8).ravel()
        weighted.append(dict(algorithm=method, temporal_weight=.5, k=8, **internal(x, y), **external(d, y)))
    save_csv("temporal_weight_sensitivity.csv", pd.DataFrame(weighted))
    return selected[columns + ["role"]]


def cluster_details(d, y, row):
    base = dict(algorithm=row.algorithm, configuration=row.configuration, k=row.k,
                covariance=row.covariance, role=row.role)
    profiles, causes, shutdowns, geography = [], [], [], []
    for cluster in np.unique(y):
        g = d.iloc[np.flatnonzero(y == cluster)]
        known = g[g.confirmed_cause.fillna("").ne("")]
        label_counts = known.confirmed_cause.value_counts()
        purity = label_counts.max() / len(known) if len(known) else np.nan
        profile = dict(base, cluster=int(cluster), n=len(g), confirmed=len(known),
                       confirmed_coverage=len(known) / len(g), purity=purity,
                       countries=g.country_code.nunique(), country_day_proxies=g.country_day_proxy.nunique())
        for name in SIGNAL + ["local_start_hour", "duration_h", "recurrence_24h"]:
            profile[name + "_median"] = g[name].median()
            profile[name + "_mean"] = g[name].mean()
            profile[name + "_q25"] = g[name].quantile(.25)
            profile[name + "_q75"] = g[name].quantile(.75)
        profiles.append(profile)
        for cause, hits in label_counts.items():
            all_count = int(d.confirmed_cause.eq(cause).sum())
            all_known = int(d.confirmed_cause.fillna("").ne("").sum())
            match = known[known.confirmed_cause.eq(cause)]
            p = fisher_exact([[hits, len(known) - hits],
                              [all_count - hits, all_known - len(known) - all_count + hits]],
                             alternative="greater").pvalue
            causes.append(dict(base, cluster=int(cluster), cause=cause, hits=int(hits),
                confirmed=len(known), total=len(g), labeled_share=hits / len(known),
                label_coverage=len(known) / len(g), cause_capture=hits / all_count,
                baseline_share=all_count / all_known,
                enrichment=(hits / len(known)) / (all_count / all_known), p=p,
                countries=match.country_code.nunique(),
                country_day_proxies=match.country_day_proxy.nunique()))
        shutdown = g.shutdown.dropna()
        shutdowns.append(dict(base, cluster=int(cluster), total=len(g), labeled=len(shutdown),
                              shutdowns=int(shutdown.sum()), other_outages=int((shutdown == 0).sum())))
        for country, num in g.country_code.value_counts().items():
            geography.append(dict(base, cluster=int(cluster), country_code=country, observations=int(num)))
    return profiles, causes, shutdowns, geography


def characterize():
    d = frame()
    scores, assignments = all_results()
    chosen = read("model_summary.csv")
    chosen = chosen[chosen.role.isin(["eight", "selected"])]
    collections = [[], [], [], []]
    for row in chosen.itertuples():
        y = membership(assignments, row)
        details = cluster_details(d, y, row)
        for collection, part in zip(collections, details):
            collection.extend(part)
    names = ["cluster_profiles.csv", "cause_composition.csv", "shutdown_composition.csv", "geographic_composition.csv"]
    for name, rows in zip(names, collections):
        result = pd.DataFrame(rows)
        if name == "cause_composition.csv":
            result["q_exploratory"] = false_discovery_control(result.p, method="by")
        save_csv(name, result)
    # Correlate cause branches across methods by overlap in actual members.
    cause_rows = read("cause_composition.csv")
    matches = []
    fixed = chosen[chosen.role.eq("eight")]
    for cause in ("exams", "cable-cut"):
        branches = cause_rows[cause_rows.role.eq("eight") & cause_rows.cause.eq(cause)]
        for row in fixed.itertuples():
            candidate = branches[branches.algorithm.eq(row.algorithm) & branches.configuration.eq(row.configuration)]
            if candidate.empty:
                continue
            c = candidate.sort_values(["hits", "labeled_share"], ascending=False).iloc[0]
            left = membership(assignments, row) == c.cluster
            for other in fixed.itertuples():
                if row.Index >= other.Index:
                    continue
                labels = membership(assignments, other)
                best = max((np.sum(left & (labels == k)) / np.sum(left | (labels == k)), int(k))
                           for k in np.unique(labels))
                matches.append(dict(cause=cause, left=row.algorithm + "/" + row.configuration,
                                    left_cluster=int(c.cluster), right=other.algorithm + "/" + other.configuration,
                                    right_cluster=best[1], jaccard=best[0]))
    save_csv("cause_branch_matches.csv", pd.DataFrame(matches))
    # Plot selected models in PCA and standardized feature-profile views.
    for row in chosen[chosen.role.eq("selected")].itertuples():
        x, _ = transform(d, row.configuration)
        y = membership(assignments, row)
        projection = PCA(n_components=2).fit_transform(x)
        fig, axes = plt.subplots(1, 2, figsize=(13, 4), layout="constrained")
        axes[0].scatter(projection[:, 0], projection[:, 1], c=y, cmap="tab20", s=12, alpha=.7)
        axes[0].set_title("Exploratory PCA projection")
        axes[0].set_xlabel("PC1")
        axes[0].set_ylabel("PC2")
        means = pd.DataFrame(x).groupby(y).mean()
        image = axes[1].imshow(means, aspect="auto", cmap="coolwarm", vmin=-2, vmax=2)
        axes[1].set_xticks(range(x.shape[1]), CONFIGS[row.configuration], rotation=90, fontsize=6)
        axes[1].set_yticks(range(len(means)), means.index)
        axes[1].set_title("Cluster profiles in model space")
        fig.colorbar(image, ax=axes[1], shrink=.7)
        fig.suptitle(f"{row.algorithm} / {row.configuration} / k={row.k}")
        fig.savefig(FIG / f"profile_{row.algorithm}_{row.configuration}.png", dpi=140)
        plt.close(fig)
    counts = cause_rows[cause_rows.role.eq("eight")]
    fig, axes = plt.subplots(3, 3, figsize=(15, 11), layout="constrained")
    for i, algorithm in enumerate(("ward", "complete", "gmm")):
        for j, config in enumerate(CONFIGS):
            g = counts[counts.algorithm.eq(algorithm) & counts.configuration.eq(config)]
            tab = g.pivot_table(index="cluster", columns="cause", values="hits", aggfunc="sum", fill_value=0)
            profiles = read("cluster_profiles.csv")
            pr = profiles[profiles.role.eq("eight") & profiles.algorithm.eq(algorithm) & profiles.configuration.eq(config)]
            tab = tab.reindex(pr.cluster, fill_value=0)
            tab.plot.bar(stacked=True, ax=axes[i, j], legend=False)
            axes[i, j].set_title(f"{algorithm} / {config}\nconfirmed {int(pr.confirmed.sum())}/{len(d)}")
            axes[i, j].set_ylabel("Confirmed labels")
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="outside lower center", ncol=3)
    fig.savefig(FIG / "cause_composition.png", dpi=140)
    plt.close(fig)
    probs = read("gmm_probabilities.csv")
    selected_probs = probs[probs.role.eq("selected")]
    confidence = []
    for (config, event), g in selected_probs.groupby(["configuration", "event_id"]):
        p = g.probability.to_numpy()
        confidence.append(dict(configuration=config, event_id=event,
                               max_probability=p.max(),
                               entropy=-(p * np.log(np.maximum(p, 1e-300))).sum() / np.log(len(p))))
    confidence = pd.DataFrame(confidence)
    save_csv("gmm_uncertainty.csv", confidence)
    fig, axes = plt.subplots(1, 2, figsize=(10, 4), layout="constrained")
    for config, g in confidence.groupby("configuration"):
        axes[0].hist(g.max_probability, bins=np.linspace(0, 1, 21), histtype="step", label=config)
        axes[1].hist(g.entropy, bins=np.linspace(0, 1, 21), histtype="step", label=config)
    axes[0].set_title("GMM maximum membership probability")
    axes[1].set_title("Normalized membership entropy")
    axes[0].legend()
    fig.savefig(FIG / "gmm_uncertainty.png", dpi=140)
    plt.close(fig)
    traces(d, chosen, assignments)
    return cause_rows[cause_rows.role.eq("eight") & cause_rows.hits.ge(3)]


def traces(d, selected, assignments):
    """Use committed cached chunks only; record retrieval gaps explicitly."""
    cache = ROOT / "data/raw/ioda_api/bulk_v1"
    result_file = ROOT / "data/processed/bulk_signals_v1/request_results.jsonl"
    latest = {}
    for line in result_file.read_text(encoding="utf-8").splitlines():
        record = json.loads(line)
        latest[record["request_id"]] = record
    representatives = []
    signal_selections = selected[selected.configuration.eq("signal") & selected.role.eq("eight")]
    fig, axes = plt.subplots(3, 2, figsize=(13, 10), layout="constrained")
    for i, row in enumerate(signal_selections.itertuples()):
        y = membership(assignments, row)
        x, _ = transform(d, "signal")
        for j, cause in enumerate(("exams", "cable-cut")):
            cluster = max(np.unique(y), key=lambda c: int(((y == c) & d.confirmed_cause.eq(cause)).sum()))
            indices = np.flatnonzero((y == cluster) & d.confirmed_cause.eq(cause))
            if not len(indices):
                continue
            mean = x[y == cluster].mean(axis=0)
            idx = min(indices, key=lambda k: np.linalg.norm(x[k] - mean))
            e = d.iloc[idx]
            start, end = pd.Timestamp(e.start_utc).timestamp(), pd.Timestamp(e.end_utc).timestamp()
            ax = axes[i, j]
            for source, color in [("bgp", "#2a78d6"), ("ping-slash24", "#e47b25")]:
                values = {}
                for r in latest.values():
                    if (r["datasource"] != source or r["entity_type"] != "country"
                            or str(r["entity_code"]) != e.ioda_entity_code
                            or r["request_from"] >= end + 7200 or r["request_until"] <= start - 86400
                            or not r.get("numeric_samples")):
                        continue
                    key = hashlib.sha256(r["request_url"].encode()).hexdigest()
                    body = (cache / f"{key}.json").read_bytes()
                    assert hashlib.sha256(body).hexdigest() == r["raw_sha256"]
                    for group in json.loads(body)["data"]:
                        for s in group:
                            if s["datasource"] == source and str(s["entityCode"]) == e.ioda_entity_code:
                                values.update((s["from"] + k * s["step"], v) for k, v in enumerate(s["values"]))
                before = [v for t, v in values.items() if start - 86400 <= t < start and v is not None]
                baseline = np.median(before) if before else np.nan
                stamps = sorted(t for t in values if start - 7200 <= t < end + 7200)
                plot = [np.nan if values[t] is None else values[t] / baseline * 100 for t in stamps]
                ax.plot([(t - start) / 3600 for t in stamps], plot, label=source, color=color, linewidth=.9)
                representatives.append(dict(algorithm=row.algorithm, event_id=e.event_id, cause=cause,
                                             country=e.country_code, signal=source, returned_samples=len(stamps)))
            ax.axvspan(0, (end - start) / 3600, color="gray", alpha=.15)
            ax.set_title(f"{row.algorithm}: {cause}, {e.country_code}, {e.day}")
            ax.set_ylabel("% pre-event median")
            ax.set_xlabel("Hours from documented start")
            ax.legend(fontsize=8)
    fig.savefig(FIG / "representative_traces.png", dpi=140)
    plt.close(fig)
    save_csv("representative_traces.csv", pd.DataFrame(representatives))


def fit_partition(d, row):
    x, scaler = transform(d, row.configuration)
    if row.algorithm == "gmm":
        model, _ = gmm_fit(x, int(row.k), row.covariance)
        y = model.predict(x)
    else:
        model = linkage(pdist(x), method=row.algorithm)
        y = cut_tree(model, n_clusters=int(row.k)).ravel()
    return x, model, y


def robustness():
    d = frame()
    scores, assignments = all_results()
    selected = read("model_summary.csv")
    chosen = selected[selected.role.eq("selected")]
    # Country-grouped descriptive intervals on fixed memberships, without refitting.
    rng = np.random.default_rng(99)
    known = d.confirmed_cause.fillna("").ne("")
    countries = d.loc[known, "country_code"].unique()
    boots = []
    for row in chosen.itertuples():
        y = membership(assignments, row)
        samples = []
        for _ in range(500):
            idx = np.concatenate([np.flatnonzero(known & d.country_code.eq(c))
                                  for c in rng.choice(countries, len(countries), replace=True)])
            if d.iloc[idx].confirmed_cause.nunique() > 1:
                samples.append(adjusted_mutual_info_score(d.iloc[idx].confirmed_cause, y[idx]))
        boots.append(dict(algorithm=row.algorithm, configuration=row.configuration, k=row.k,
                          ci_low=np.quantile(samples, .025), ci_high=np.quantile(samples, .975)))
    save_csv("country_grouped_cause_intervals.csv", pd.DataFrame(boots))
    # Eight-cluster signal and combined models retain interpretable branches.
    checks = selected[selected.role.eq("eight") & selected.configuration.isin(["signal", "combined"])]
    refits, heldout, ablations, weighting = [], [], [], []
    for row in checks.itertuples():
        original = membership(assignments, row)
        for country in countries:
            train_mask = d.country_code.ne(country).to_numpy()
            train, test = d.loc[train_mask].copy(), d.loc[~train_mask].copy()
            x, model, y = fit_partition(train, row)
            refits.append(dict(algorithm=row.algorithm, configuration=row.configuration, removed=country,
                               membership_ari=adjusted_rand_score(original[train_mask], y),
                               **external(train.reset_index(drop=True), y)))
            # Genuine held-out assignment; refit scaling without the country.
            test_x, _ = transform(test, row.configuration, training=train)
            if row.algorithm == "gmm":
                # Select covariance using training countries only for this genuine holdout.
                candidates = []
                for covariance in COVS:
                    fitted, _ = gmm_fit(x, int(row.k), covariance)
                    fitted_labels = fitted.predict(x)
                    _, sizes = np.unique(fitted_labels, return_counts=True)
                    good_size = len(sizes) == row.k and sizes.min() >= 5
                    candidates.append((not fitted.converged_, not good_size, fitted.bic(x), fitted))
                model = min(candidates, key=lambda item: item[:3])[3]
                y = model.predict(x)
                predicted = model.predict(test_x)
            elif row.algorithm == "ward":
                # Ward incremental SSE when a new observation joins each fixed training cluster.
                values = []
                for c in np.unique(y):
                    group = x[y == c]
                    values.append(len(group) / (len(group) + 1) * ((test_x - group.mean(axis=0)) ** 2).sum(axis=1))
                predicted = np.unique(y)[np.argmin(np.column_stack(values), axis=1)]
            else:
                values = [np.sqrt(((test_x[:, None] - x[y == c][None, :]) ** 2).sum(axis=2)).max(axis=1)
                          for c in np.unique(y)]
                predicted = np.unique(y)[np.argmin(np.column_stack(values), axis=1)]
            # Use only training-confirmed labels to derive a descriptive cluster majority.
            training = train.copy()
            training["cluster"] = y
            labeled = training[training.confirmed_cause.fillna("").ne("")]
            majorities = labeled.groupby("cluster").confirmed_cause.agg(lambda s: s.value_counts().index[0])
            for i, e in enumerate(test.itertuples()):
                if pd.notna(e.confirmed_cause) and e.confirmed_cause != "":
                    pred_cause = majorities.get(predicted[i], "")
                    heldout.append(dict(algorithm=row.algorithm, configuration=row.configuration,
                                        event_id=e.event_id, country=e.country_code,
                                        truth=e.confirmed_cause, predicted=pred_cause,
                                        supported=bool(pred_cause), correct=pred_cause == e.confirmed_cause))
        variants = {
            "without_IR_IQ_SY": ~d.country_code.isin(["IR", "IQ", "SY"]),
            "unambiguous_timezone": ~d.tz_ambiguous,
            "without_overlap_candidates": ~d.overlap_candidate,
        }
        for name, use in variants.items():
            sub = d.loc[use].reset_index(drop=True)
            _, _, y = fit_partition(sub, row)
            ablations.append(dict(algorithm=row.algorithm, configuration=row.configuration,
                                  variant=name, n=len(sub), **external(sub, y)))
    save_csv("country_removal_refits.csv", pd.DataFrame(refits))
    save_csv("heldout_cause_assignments.csv", pd.DataFrame(heldout))
    save_csv("geographic_and_overlap_sensitivity.csv", pd.DataFrame(ablations))
    # Selected-model global and within-country permutations.
    permutation = []
    labeled = d[known]
    cause = labeled.confirmed_cause.to_numpy()
    country_indices = [np.flatnonzero(labeled.country_code.eq(c)) for c in countries]
    diversity = int((labeled.groupby("country_code").confirmed_cause.nunique() > 1).sum())
    for row in chosen.itertuples():
        y = membership(assignments, row)[known.to_numpy()]
        observed = adjusted_mutual_info_score(cause, y)
        null_global, null_country = [], []
        for _ in range(500):
            null_global.append(adjusted_mutual_info_score(rng.permutation(cause), y))
            perm = cause.copy()
            for idx in country_indices:
                perm[idx] = rng.permutation(cause[idx])
            null_country.append(adjusted_mutual_info_score(perm, y))
        permutation.append(dict(algorithm=row.algorithm, configuration=row.configuration,
                                cause_ami=observed,
                                global_p=(1 + sum(v >= observed for v in null_global)) / 501,
                                within_country_p=(1 + sum(v >= observed for v in null_country)) / 501,
                                countries_with_cause_diversity=diversity))
    save_csv("cause_permutations.csv", pd.DataFrame(permutation))
    return pd.DataFrame(boots)

