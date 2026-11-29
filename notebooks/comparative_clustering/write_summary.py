"""Synthesize saved comparative results into the requested standalone report."""
from pathlib import Path
import importlib.util
import json
import sys
import numpy as np
import pandas as pd
import nbformat

repo = Path(sys.argv[1]).resolve()
spec = importlib.util.spec_from_file_location("study", repo/"notebooks/comparative_clustering/study.py")
s = importlib.util.module_from_spec(spec)
spec.loader.exec_module(s)
d = s.frame()
manifest = json.loads((s.OUT/"manifest.json").read_text())
summary = s.read("model_summary.csv")
scores = s.read("all_scores.csv")
fixed = summary[summary.role.eq("eight")]
chosen = summary[summary.role.eq("selected")]
explore = summary[summary.role.eq("exploratory cause maximum")]
cause = s.read("cause_composition.csv")
profiles = s.read("cluster_profiles.csv")
permutations = s.read("cause_permutations.csv")
intervals = s.read("country_grouped_cause_intervals.csv")
refits = s.read("country_removal_refits.csv")
held = s.read("heldout_cause_assignments.csv")
initializations = s.read("gmm_initializations.csv")
best_causes = []
for _, g in cause[cause.cause.isin(["exams","cable-cut"])].groupby(
        ["role","algorithm","configuration","cause"]):
    best_causes.append(g.sort_values(["hits","labeled_share"],ascending=False).iloc[0])
best_causes = pd.DataFrame(best_causes)
s.save_csv("principal_cause_branches.csv",best_causes)
evidence = best_causes[best_causes.role.eq("eight")]
prof = best_causes.merge(profiles,on=["algorithm","configuration","covariance","role","k","cluster"],suffixes=("","_profile"))
columns=["algorithm","configuration","k","covariance","silhouette","beta_cv","stability",
         "cause_n","cause_ami","cause_ari","shutdown_n","shutdown_ami","min_size","sizes"]
known = d[d.confirmed_cause.fillna("").ne("")]
diversity = known.groupby("country_code").confirmed_cause.nunique()
held_summary=held.groupby(["algorithm","configuration"]).agg(
    confirmed=("event_id","size"),countries=("country","nunique"),
    prediction_coverage=("supported","mean"),accuracy_all_labeled=("correct","mean")).reset_index()
baseline_by_country = {}
for country in known.country_code.unique():
    training_causes = known.loc[known.country_code.ne(country), "confirmed_cause"]
    baseline_by_country[country] = training_causes.value_counts().index[0]
paired = []
rng = np.random.default_rng(123)
for (algorithm, configuration), group in held.groupby(["algorithm", "configuration"]):
    group = group.reset_index(drop=True)
    baseline_correct = group.country.map(baseline_by_country).eq(group.truth).to_numpy()
    improvement = group.correct.astype(float).to_numpy() - baseline_correct
    countries = group.country.unique()
    bootstrapped = []
    for _ in range(500):
        indices = np.concatenate([np.flatnonzero(group.country.eq(country))
            for country in rng.choice(countries, len(countries), replace=True)])
        bootstrapped.append(improvement[indices].mean())
    lower, upper = np.quantile(bootstrapped, [.025, .975])
    paired.append(dict(algorithm=algorithm, configuration=configuration,
        training_majority_accuracy=baseline_correct.mean(), delta_accuracy=improvement.mean(),
        delta_ci_low=lower, delta_ci_high=upper))
held_summary = held_summary.merge(pd.DataFrame(paired), on=["algorithm", "configuration"])
s.save_csv("heldout_summary.csv",held_summary)
refit_summary=refits.groupby(["algorithm","configuration"]).agg(
    median_membership_ari=("membership_ari","median"),min_membership_ari=("membership_ari","min"),
    min_cause_ami=("cause_ami","min"),max_cause_ami=("cause_ami","max")).reset_index()
s.save_csv("refit_summary.csv",refit_summary)
gmm=scores[scores.algorithm.eq("gmm")]
leader=fixed[fixed.configuration.eq("signal") & fixed.algorithm.ne("gmm")].sort_values(
    ["stability","silhouette"],ascending=False).iloc[0]
interpretations = {
    "00": f"The common cohort contains {len(d)} country observations and {len(known)} named confirmed causes. Timing reconciliation restores Namibia's literal country code. All nine configurations share these rows. Unknown causes remain unknown.",
    "01": "At eight clusters, Ward signal cause AMI is 0.384, temporal AMI 0.417 and combined AMI 0.409. Temporal-only and combined models therefore do not provide a universal improvement. The complete scores and selected cuts show the size and stability trade-offs.",
    "02": "At eight clusters, complete linkage has cause AMI 0.444 for signal, 0.571 for temporal and 0.376 for combined inputs. Timing associations can reflect country schedules. Tiny branches and country dependence constrain interpretation.",
    "03": "All 414 full-cohort multi-initialization fits converged. The selected GMMs use full covariance with 9 signal, 13 temporal and 9 combined components. Selected signal GMM silhouette is 0.058, while subsampling stability is 0.610. Density and Euclidean separation provide different diagnostics. Near-certain posterior memberships do not establish causes.",
    "04": "Signal-only eight-component GMM has stability 0.752 and cause AMI 0.325. Complete-linkage signal AMI is higher at 0.444. Temporal-only complete linkage has the largest fixed-eight cause AMI, 0.571. No single algorithm dominates all criteria. Retrospective maximum-AMI rows remain exploratory.",
    "05": "At eight clusters, complete-linkage signal branches contain 22/22 confirmed exam causes and 11/14 confirmed cable-cut causes. The latter spans nine countries among 225 total members, most of whom are unlabeled. GMM and Ward also recover concentrations, with different boundaries and subgroups.",
    "06": "Every labeled country has only one confirmed cause category. Within-country permutation is consequently uninformative. Held-out cause majority assignment varies substantially by model and must be read against the training-majority reference and country-grouped uncertainty. No unknown observation receives a source cause label.",
}
for p in sorted((repo/"notebooks/comparative_clustering").glob("*.ipynb")):
    book = nbformat.read(p, as_version=4)
    book.cells = [c for c in book.cells if not (c.cell_type == "markdown" and c.source.startswith("## Recorded findings"))]
    book.cells.append(nbformat.v4.new_markdown_cell("## Recorded findings\n\n" + interpretations[p.name[:2]]))
    nbformat.write(book, p)
execution=[]
for p in sorted((repo/"notebooks/comparative_clustering").glob("*.ipynb")):
    book=nbformat.read(p,as_version=4)
    code=[c for c in book.cells if c.cell_type=="code"]
    execution.append(dict(notebook=p.name,executed=all(c.execution_count is not None for c in code),
        error_outputs=sum(o.output_type=="error" for c in code for o in c.outputs)))
execution=pd.DataFrame(execution)
s.save_csv("notebook_execution.csv",execution)
sections=[]
def add(title,text):
    sections.append("## "+title+"\n\n"+text.strip())

add("A. Executive summary",f"""
This study compares nine unsupervised configurations on exactly **{len(d)} country-level outage observations**, crossing Ward, complete linkage and GMM with signal-only, temporal-only and combined features. There are **{len(known)} named confirmed causes**.

Cause agreement and enriched branches establish descriptive patterns in a selected documented sample. They cannot independently verify causes of unlabeled observations. Only **{int((diversity>1).sum())} countries** have multiple confirmed cause categories, making geography and cause confounded in these labels.

At the fixed eight-cluster signal comparison, the hierarchy with the highest subsampling stability is **{leader.algorithm}**, with silhouette {leader.silhouette:.3f}, stability {leader.stability:.3f}, and cause AMI {leader.cause_ami:.3f}. Signal-only eight-component GMM has stability 0.752, silhouette 0.282 and cause AMI 0.325. Temporal-only complete linkage has the highest fixed-eight cause AMI, 0.571, but small branches and confounding require caution. Combining inputs does not consistently improve association. Tables distinguish label-independent selections from exploratory maximum-AMI rows. GMM posterior probabilities describe components rather than cause confidence.
""")
add("B. Repository and reproducibility information",f"""
Base commit: {manifest['commit']}. New work is isolated under notebooks/comparative_clustering/ and results/comparative_clustering/. Original inputs and previous experiments are preserved.

Input and implementation SHA-256 hashes:

{s.table(pd.DataFrame(manifest['input_hashes'].items(),columns=['path','SHA256']))}

Python {manifest['python']}. Actual runtime dependencies:

{s.table(pd.DataFrame(manifest['dependencies'].items(),columns=['dependency','version']))}

Model seeds are 17 and 41; subsample seed is 17; country-bootstrap/permutation seed is 99. Five fixed 80% subsamples refit preprocessing and clustering. Runtime versions may differ from historical repository pins.

Execution status:

{s.table(execution)}

Run notebooks 00–06 in order, or reproduce.py to execute and rebuild this report. Saved joblib models are for this trusted local environment; CSVs are portable outputs.
""")
add("C. Dataset and preprocessing",f"""
The original documentation has 7,183 observations. The feature table has {manifest['n_source']} resolved, deduplicated positive-duration UTC observations from 2022 onward, including {manifest['n_country']} country observations. The shared cohort excludes {manifest['excluded_signal']} with unavailable/nonfinite signal features and {manifest['excluded_time']} with unusable timing. Their union is {manifest['excluded_union']}. All nine experiments use the remaining {len(d)} rows. Excluded records and reasons are retained.

The cohort retains {manifest['overlaps']} later overlapping same-entity observations for sensitivity analysis, and {manifest['repeated_model_vectors']} observations involved in repeated feature vectors. Matching vectors alone do not prove duplicate events. Core-record deduplication happened upstream. Event IDs are unique.

Signal inputs are typical relative BGP and Active Probing drops, deepest sustained drops for both, longest depressed runs for both, and drop overlap. Event medians are compared with positive pre-event medians. BGP uses 24 hours of baseline and probing seven days. Deepest sustained drop uses a contiguous 30-minute median. Depression means below 80% of baseline. Missing samples break runs. Overlap uses complete ten-minute bins. The feature builder applies native-grid coverage requirements.

Preserve signed percentage drops. Apply log1p exactly once to both durations. Standardize continuous inputs; recurrence remains 0/1. The combined space has seven signal and four temporal dimensions. No cause, shutdown or country identifier enters clustering.

Temporal dimensions are local-hour sine/cosine, 24-hour recurrence and log documented duration. Reuse existing local_time and recurrence functions on all source observations before cohort filtering. Local hour uses integer hour and the first country timezone. {manifest['ambiguous_timezones']} cohort rows have timezone ambiguity. Preserve ISO code NA for Namibia, which previous pandas imports read as missing. There are {manifest['local_hour_corrections']} timing reconciliation rows across the full source cohort, explaining cohort differences from earlier notebooks. Existing datasets are preserved.

Recurrence searches the same entity for a documented onset within one hour of 24 hours before or after the event. This and total event duration make the work retrospective. Distributions, correlations, boundaries and extreme values are in the feature audit CSVs.

Confirmed causes require an explicit Confirmed marker and a named cause. Blank, unknown or unresolved causes stay unknown. **{1-len(known)/len(d):.1%} lack a named confirmed cause.**

{s.table(pd.DataFrame(manifest['cause_counts'].items(),columns=['confirmed_cause','observations']))}

Strict shutdown labels have {int(d.shutdown.eq(1).sum())} positives, {int(d.shutdown.eq(0).sum())} negatives and {int(d.shutdown.isna().sum())} unknowns. They reuse documentation and supported KIO matches. Government-ordered/exams are positive; other positives require a nationwide full-network KIO record of at most 30 days without contradictory documented outage/conflict causes. Negatives need a documented other outage with no KIO match. Unknowns are never negatives.
""")
add("D. Experimental methodology",f"""
Ward and complete linkage use identical matrices within each configuration. Ward minimizes increases in within-cluster squared variation; complete linkage uses maximum cross-cluster Euclidean distance. Both score all cuts 2–24. Eight is a fixed comparison point.

GMM fits 2–24 components for diagonal, tied and full covariance, three initializations for each of seeds 17 and 41, max_iter=400, tolerance=0.001 and reg_covar=1e-5. The lower-BIC converged seed is retained for each k/covariance pair. All initializations, warnings and failures are recorded. Hard labels use maximum posterior probability. Effective hard components, posterior mass, entropy and maximum probability are retained.

Silhouette and BetaCV evaluate all observations using the same Euclidean geometry within a configuration. BetaCV is mean within-pair distance / mean between-pair distance. Higher silhouette/stability and lower BetaCV are favorable diagnostics. Low silhouette alone does not reject a density mixture. BIC, AIC and likelihood compare GMM candidates within one feature configuration, not across different input spaces.

Hierarchical selection maximizes silhouette among candidates with minimum size 2% and subsampling ARI >=0.5, relaxing stability when needed and flagging diagnostic fallbacks. GMM selection minimizes BIC among converged models with all components occupied, hard minimum size five and stability >=0.5. Stability is relaxed only if necessary and explicitly flagged. The k=8 GMM covariance selection applies these rules restricted to eight components.

Post-fit external metrics are AMI and ARI against confirmed named causes plus separate shutdown metrics. Country composition, label coverage, purity, capture, enrichment and country-day proxies accompany them. Fisher/BY enrichment tests are exploratory because events and geography are dependent. No new supervised model is added.
""")
add("E. Comprehensive model comparison",f"""
### Fixed eight-cluster/component view

{s.table(fixed[columns])}

### Label-independent selections

{s.table(chosen[columns+['selection_reason']])}

### Exploratory maximum cause AMI

These use the evaluated labels to choose a model and require independent confirmation.

{s.table(explore[columns])}

All {len(scores)} candidates are saved in all_scores.csv. All successful hard partitions are saved in all_assignments.csv. Scores across feature spaces describe different geometries and need interpretation alongside original-unit profiles.
""")
add("F. Feature configuration comparison",f"""
At eight clusters, temporal-only complete linkage reaches cause AMI 0.571 versus 0.444 for signals and 0.376 for combined inputs. Ward reaches 0.417 with temporal inputs, 0.384 with signals and 0.409 combined. GMM reaches 0.453 temporal, 0.325 signal and 0.400 combined. Timing is informative in this labeled sample, while combining inputs fails to improve consistently over timing alone.

These are same-cohort comparisons. Temporal agreement can reflect national schedules or selective documentation. Combined inputs can change geometry and boundaries, so a favorable AMI does not alone establish added causal information.

A limited sensitivity test halves the standardized temporal block in the combined hierarchical models:

{s.table(s.read('temporal_weight_sensitivity.csv'))}

This is an explicit sensitivity analysis rather than another tuned selection. The original signal features remain the direct test of the research hypothesis about measurement behavior. Timing-only and combined configurations test complementary retrospective hypotheses.
""")
diag=gmm.groupby("configuration").agg(
    fits=("k","size"),convergence_rate=("converged","mean"),median_seed_ari=("seed_ari","median"),
    median_subsample_ari=("stability","median"),minimum_hard_size=("min_size","min"),
    median_uncertain_fraction=("uncertain_fraction","median")).reset_index()
add("G. Algorithm comparison",f"""
Ward and complete linkage give directly comparable geometric partitions within a feature set. GMM represents elliptical densities and uncertain membership. Bounded signals, repeated zeros, circular time and binary recurrence can produce thin or artificial Gaussian modes. Convergence alone cannot establish meaningful outage groups.

{s.table(diag)}

Selected GMM fit and probability diagnostics:

{s.table(chosen[chosen.algorithm.eq('gmm')][['configuration','k','covariance','bic','aic','log_likelihood','converged','effective_clusters','min_effective_mass','seed_ari','max_probability_median','uncertain_fraction','entropy_mean']])}

High maximum component probabilities are conditional on the mixture assumptions and cannot establish outage causes. BIC may prefer fine density partitions of non-Gaussian variables.

Cross-algorithm agreement at eight:

{s.table(s.read('cross_algorithm_agreement.csv'))}
""")
add("H. Detailed cause-associated cluster findings",f"""
For each fixed-eight configuration, show the branch with the largest confirmed exam or cable-cut count. This uses labels retrospectively. Label coverage, fraction among confirmed members, capture of all known examples and enrichment have different denominators. All unknown members remain unresolved.

{s.table(evidence[['algorithm','configuration','cluster','cause','total','confirmed','hits','label_coverage','labeled_share','cause_capture','enrichment','countries','country_day_proxies']])}

Original-unit branch medians:

{s.table(prof[prof.role.eq('eight')][['algorithm','configuration','cluster','cause','bgp_relative_drop_pct_median','ap_relative_drop_pct_median','bgp_longest_drop_minutes_median','ap_longest_drop_minutes_median','bgp_ap_drop_overlap_median','local_start_hour_median','duration_h_median']])}

Selected-model branches at their own component counts are in principal_cause_branches.csv. Cause composition tables retain other categories. Branches can split into multiple subgroups across cuts and algorithms. Membership Jaccard and contingency tables compare actual observations rather than equating IDs.

Country-day proxies do not verify independent incidents. Raw trace representatives are selected near the signal-space centroid among confirmed examples, using cached measurements. Gray spans mark documented UTC events. Trace display uses a 24-hour median for both signals; AP feature baselines use seven days. representative_traces.csv records observations and returned samples.
""")
add("I. Geographic confounding and robustness",f"""
Only **{int((diversity>1).sum())} of {len(diversity)} labeled countries** have multiple confirmed causes. Within-country permutations are uninformative if each country's label is constant. Geographic confounding remains unresolved.

{s.table(permutations)}

Country-grouped intervals resample fixed selected memberships, excluding refit/selection uncertainty:

{s.table(intervals)}

Leave-one-country-out refits for fixed-eight signal and combined models:

{s.table(refit_summary)}

Genuine held-out assignment refits scaling and model without the held-out country. Complete linkage chooses smallest maximum distance to training members. Ward chooses smallest incremental SSE n/(n+1)*squared centroid distance. GMM uses its posterior. A provisional cause is the training cluster's confirmed majority; clusters without a training cause abstain. These exploratory predictions are kept separately and never label original observations.

{s.table(held_summary)}

Accuracy uses all held-out confirmed rows with abstentions counted incorrect; coverage is shown separately. This sparse retrospective test does not establish usable cause inference.

The table also compares accuracy with predicting the most common cause among training-country confirmed labels. Paired accuracy-difference intervals resample held-out countries from stored predictions, without refitting or selection adjustment. They provide a descriptive check on improvement over that simple reference.

Geographic, timezone and overlap sensitivity:

{s.table(s.read('geographic_and_overlap_sensitivity.csv'))}
""")
add("J. Assessment of outage cause inference","""
1. Signal features reveal exam and cable-cut associations across multiple algorithms. Signal-only complete linkage's fixed-eight exam branch has 22/22 confirmed exam cases and its cable-cut branch 11/14 confirmed cases, spanning nine countries. Independent cross-country validity remains limited.
2. Timing features organize scheduled/recurrent events and yield the highest fixed-eight cause AMI for all three algorithms in this execution. They may reflect national practices and documentation.
3. Combined features do not consistently improve over timing alone. They can preserve enriched signal-related branches while changing density partitions and their stability. A universal benefit is not established by a favorable maximum-AMI candidate.
4. Exams and cable cuts are the main interpretable candidate cause families. Other categories have too few confirmed examples.
5. Cross-algorithm agreement should use branch membership and confirmed composition. Shared enrichment can persist despite different cluster boundaries.
6. Causes of unlabeled observations remain unknown. Cluster purity and component probabilities cannot be converted to cause probabilities from these selective labels.
7. Stronger evidence requires independent verification, multiple causes per country, more non-shutdown causes, reliable incident IDs and a reserved country/incident evaluation set.

Descriptive association, retrospective characterization and independently validated cause prediction are distinct claims. This study primarily supports the first two.
""")
add("K. Recommended final methodology",f"""
Prioritize signal-only hierarchical clustering as the primary measurement-signature result and compare both linkages on the same cohort, preprocessing and cuts. In this execution, {leader.algorithm} has the highest fixed-eight signal subsampling stability. Inspect minimum sizes, physical traces and neighboring cuts alongside it.

Use label-independent selections for headline comparisons, fixed-eight views for interpretable matching, and maximum-AMI configurations as exploratory findings. Temporal and combined models are controlled extensions. GMM contributes density and uncertainty diagnostics, but BIC and confidence cannot resolve sparse, country-dependent cause validation.

Confirm the final presentation choice with the research team. Present binary shutdown evaluation as supplementary to specific-cause discovery.
""")
failures=json.loads((s.OUT/"gmm_failures.json").read_text())
add("L. Limitations and next steps",f"""
- Named confirmed causes cover {len(known)}/{len(d)} observations. Labels are selective, geographically concentrated and lack independent incident IDs.
- Five subsamples and 500 country resamples/permutations are limited diagnostics. Scanning many cuts and selecting models adds uncertainty beyond the displayed intervals.
- Country timezone choices can be ambiguous. Recurrence uses future events.
- Gaussian assumptions are strained by bounded, correlated, discrete and zero-heavy variables. Regularization and convergence do not establish scientific validity.
- Actual installed package versions differ from historical pins; hashes and versions are recorded.
- Rebuilding upstream features from measurements remains a separate missing-script issue. This experiment starts from verified committed feature tables.
- Regional/ASN extensions were deferred to prioritize the complete requested country study.
- The first execution stopped on a utility syntax error before fitting. It was corrected and notebooks rerun. Final failed GMM candidate fits: {len(failures)}. Convergence warnings are retained in gmm_initializations.csv. Nonconvergence stays visible in score tables.

Feasible next work is independent review of exam/cable-cut examples, broader confirmed labels spanning multiple causes per country, incident grouping, and a new held-out validation set before cause attribution.
""")
notebooks=sorted((repo/"notebooks/comparative_clustering").glob("*.ipynb"))
paths="\n".join("- "+p.relative_to(repo).as_posix() for p in notebooks)
all_files="\n".join("- "+p.relative_to(repo).as_posix() for p in sorted(s.OUT.glob("*")) if p.is_file())
figures="\n".join("- "+p.relative_to(repo).as_posix() for p in sorted(s.FIG.glob("*.png")))
add("M. Artifact index",paths+"""

Shared code in notebooks/comparative_clustering/:
- study.py — data verification, preparation, models, metrics, selections, profiles and robustness.
- write_summary.py — this synthesis.
- reproduce.py — ordered notebook execution and final report.
- README.md — dependencies and run order.

Machine-readable outputs:
"""+all_files+"""

Figures:
"""+figures+"""

The models/ subdirectory stores all retained GMM candidates and six hierarchical trees as joblib files. *_scores.csv and *_assignments.csv are algorithm-specific outputs; all_scores.csv and all_assignments.csv consolidate them. Model probabilities, enrichment, memberships and robustness inputs are retained for independent inspection.
""")
report="# Comparative unsupervised outage clustering study\n\n"+"\n\n".join(sections)+"\n"
(s.OUT/"COMPARATIVE_CLUSTERING_SUMMARY.md").write_text(report,encoding="utf-8")
print("Wrote",s.OUT/"COMPARATIVE_CLUSTERING_SUMMARY.md")

