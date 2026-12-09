> **Preserved executed research report.** The [current workflow and interpretation](../../docs/MODELING.md) distinguish descriptive clustering from corrected country-held-out cause assignment. Fixed-eight and branch-rule choices followed exploratory development, not an independent preregistered external selection. Historical provenance and numerical report contents below remain unchanged. Superseded standalone notebooks are recoverable from the [cleanup snapshot](../../docs/REORGANIZATION.md). Use the [final evaluation](../final_clustering_evaluation/FINAL_CLUSTERING_EVALUATION_SUMMARY.md) for corrected holdouts and agreement tests. The original feature-builder and UTC/IBR caches have since been recovered; see the [verified feature rebuild](../../docs/REPRODUCIBILITY.md#offline-feature-rebuild).

# Comparative unsupervised outage clustering study

## A. Executive summary

This study compares nine unsupervised configurations on exactly **512 country-level outage observations**, crossing Ward, complete linkage and GMM with signal-only, temporal-only and combined features. There are **71 named confirmed causes**.

Cause agreement and enriched branches establish descriptive patterns in a selected documented sample. They cannot independently verify causes of unlabeled observations. Only **0 countries** have multiple confirmed cause categories, making geography and cause confounded in these labels.

At the fixed eight-cluster signal comparison, the hierarchy with the highest subsampling stability is **ward**, with silhouette 0.329, stability 0.596, and cause AMI 0.384. Signal-only eight-component GMM has stability 0.752, silhouette 0.282 and cause AMI 0.325. Temporal-only complete linkage has the highest fixed-eight cause AMI, 0.571, but small branches and confounding require caution. Combining inputs does not consistently improve association. Tables distinguish label-independent selections from exploratory maximum-AMI rows. GMM posterior probabilities describe components rather than cause confidence.

## B. Repository and reproducibility information

Base commit: 00d845112e357fb7d82c0b8492180a03c4dda35f. New work is isolated under notebooks/comparative_clustering/ and results/comparative_clustering/. Original inputs and previous experiments are preserved.

Input and implementation SHA-256 hashes:

| path | SHA256 |
| --- | --- |
| data/processed/IODA-outage-features.csv | 57b32ed36326d1e3b14f8628030c2c129891c5a7b12b01824a1efaa7b9acccd2 |
| data/processed/observations_labeled.csv | 8cfd6f5e9b1a76d0e73f02c7945a6ba7eb496a4d818a2d046e1d80b9611f8043 |
| data/processed/IODA-seven-signal-timing-model.csv | 77983cc204c2a0ab4f3c580cbf125ff4cfa40d9b77492a22c6bbce701c3783f7 |
| scripts/04_label_observations.py | 7a0c394102610d77c29f05d0df641f6e80a579b262e0507f428b62fd96290e49 |
| scripts/05_cluster.py | a72392eb55ae06e3176be5933bd421a84ba203fd245737b3da6e846576b790a3 |
| scripts/09_compare_protocols.py | 6eedb233cf1440dc4c12741c25a99892e311f0dc1bc9c51fbd6147f1b8a2bbec |

Python 3.13.5. Actual runtime dependencies:

| dependency | version |
| --- | --- |
| numpy | 2.1.3 |
| pandas | 2.3.1 |
| scipy | 1.15.3 |
| scikit-learn | 1.6.1 |
| matplotlib | 3.10.0 |
| nbformat | 5.10.4 |
| nbclient | 0.10.2 |
| pytz | 2024.1 |

Model seeds are 17 and 41; subsample seed is 17; country-bootstrap/permutation seed is 99. Five fixed 80% subsamples refit preprocessing and clustering. Runtime versions may differ from historical repository pins.

Execution status:

| notebook | executed | error_outputs |
| --- | --- | --- |
| 00_data_preparation_and_feature_analysis.ipynb | True | 0 |
| 01_ward_clustering.ipynb | True | 0 |
| 02_complete_linkage_clustering.ipynb | True | 0 |
| 03_gaussian_mixture_clustering.ipynb | True | 0 |
| 04_cross_model_and_feature_comparison.ipynb | True | 0 |
| 05_cluster_interpretation_and_cause_associations.ipynb | True | 0 |
| 06_robustness_and_geographic_validation.ipynb | True | 0 |

Run notebooks 00–06 in order, or reproduce.py to execute and rebuild this report. Saved joblib models are for this trusted local environment; CSVs are portable outputs.

## C. Dataset and preprocessing

The original documentation has 7,183 observations. The feature table has 4915 resolved, deduplicated positive-duration UTC observations from 2022 onward, including 632 country observations. The shared cohort excludes 119 with unavailable/nonfinite signal features and 1 with unusable timing. Their union is 120. All nine experiments use the remaining 512 rows. Excluded records and reasons are retained.

The cohort retains 25 later overlapping same-entity observations for sensitivity analysis, and 8 observations involved in repeated feature vectors. Matching vectors alone do not prove duplicate events. Core-record deduplication happened upstream. Event IDs are unique.

Signal inputs are typical relative BGP and Active Probing drops, deepest sustained drops for both, longest depressed runs for both, and drop overlap. Event medians are compared with positive pre-event medians. BGP uses 24 hours of baseline and probing seven days. Deepest sustained drop uses a contiguous 30-minute median. Depression means below 80% of baseline. Missing samples break runs. Overlap uses complete ten-minute bins. The feature builder applies native-grid coverage requirements.

Preserve signed percentage drops. Apply log1p exactly once to both durations. Standardize continuous inputs; recurrence remains 0/1. The combined space has seven signal and four temporal dimensions. No cause, shutdown or country identifier enters clustering.

Temporal dimensions are local-hour sine/cosine, 24-hour recurrence and log documented duration. Reuse existing local_time and recurrence functions on all source observations before cohort filtering. Local hour uses integer hour and the first country timezone. 12 cohort rows have timezone ambiguity. Preserve ISO code NA for Namibia, which previous pandas imports read as missing. There are 4 timing reconciliation rows across the full source cohort, explaining cohort differences from earlier notebooks. Existing datasets are preserved.

Recurrence searches the same entity for a documented onset within one hour of 24 hours before or after the event. This and total event duration make the work retrospective. Distributions, correlations, boundaries and extreme values are in the feature audit CSVs.

Confirmed causes require an explicit Confirmed marker and a named cause. Blank, unknown or unresolved causes stay unknown. **86.1% lack a named confirmed cause.**

| confirmed_cause | observations |
| --- | --- |
| exams | 39 |
| cable-cut | 14 |
| generic-technical | 9 |
| government-ordered | 4 |
| maintenance | 3 |
| power-outage | 2 |

Strict shutdown labels have 92 positives, 31 negatives and 389 unknowns. They reuse documentation and supported KIO matches. Government-ordered/exams are positive; other positives require a nationwide full-network KIO record of at most 30 days without contradictory documented outage/conflict causes. Negatives need a documented other outage with no KIO match. Unknowns are never negatives.

## D. Experimental methodology

Ward and complete linkage use identical matrices within each configuration. Ward minimizes increases in within-cluster squared variation; complete linkage uses maximum cross-cluster Euclidean distance. Both score all cuts 2–24. Eight is a fixed comparison point.

GMM fits 2–24 components for diagonal, tied and full covariance, three initializations for each of seeds 17 and 41, max_iter=400, tolerance=0.001 and reg_covar=1e-5. The lower-BIC converged seed is retained for each k/covariance pair. All initializations, warnings and failures are recorded. Hard labels use maximum posterior probability. Effective hard components, posterior mass, entropy and maximum probability are retained.

Silhouette and BetaCV evaluate all observations using the same Euclidean geometry within a configuration. BetaCV is mean within-pair distance / mean between-pair distance. Higher silhouette/stability and lower BetaCV are favorable diagnostics. Low silhouette alone does not reject a density mixture. BIC, AIC and likelihood compare GMM candidates within one feature configuration, not across different input spaces.

Hierarchical selection maximizes silhouette among candidates with minimum size 2% and subsampling ARI >=0.5, relaxing stability when needed and flagging diagnostic fallbacks. GMM selection minimizes BIC among converged models with all components occupied, hard minimum size five and stability >=0.5. Stability is relaxed only if necessary and explicitly flagged. The k=8 GMM covariance selection applies these rules restricted to eight components.

Post-fit external metrics are AMI and ARI against confirmed named causes plus separate shutdown metrics. Country composition, label coverage, purity, capture, enrichment and country-day proxies accompany them. Fisher/BY enrichment tests are exploratory because events and geography are dependent. No new supervised model is added.

## E. Comprehensive model comparison

### Fixed eight-cluster/component view

| algorithm | configuration | k | covariance | silhouette | beta_cv | stability | cause_n | cause_ami | cause_ari | shutdown_n | shutdown_ami | min_size | sizes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| complete | combined | 8 | none | 0.179 | 0.575 | 0.553 | 71 | 0.376 | 0.335 | 123 | 0.182 | 4 | 205,82,71,66,52,25,7,4 |
| complete | signal | 8 | none | 0.353 | 0.368 | 0.566 | 71 | 0.444 | 0.399 | 123 | 0.212 | 4 | 225,92,76,54,50,7,4,4 |
| complete | temporal | 8 | none | 0.289 | 0.503 | 0.43 | 71 | 0.571 | 0.758 | 123 | 0.308 | 3 | 166,134,87,79,30,7,6,3 |
| gmm | combined | 8 | full | 0.0916 | 0.615 | 0.842 | 71 | 0.4 | 0.38 | 123 | 0.291 | 9 | 238,123,44,43,33,13,9,9 |
| gmm | signal | 8 | diag | 0.282 | 0.364 | 0.752 | 71 | 0.325 | 0.298 | 123 | 0.232 | 10 | 183,96,60,56,40,37,30,10 |
| gmm | temporal | 8 | full | 0.14 | 0.572 | 0.621 | 71 | 0.453 | 0.408 | 123 | 0.27 | 5 | 123,113,110,83,51,21,6,5 |
| ward | combined | 8 | none | 0.213 | 0.541 | 0.522 | 71 | 0.409 | 0.398 | 123 | 0.231 | 20 | 114,92,79,70,54,44,39,20 |
| ward | signal | 8 | none | 0.329 | 0.328 | 0.596 | 71 | 0.384 | 0.404 | 123 | 0.217 | 22 | 149,85,75,58,53,47,23,22 |
| ward | temporal | 8 | none | 0.301 | 0.434 | 0.609 | 71 | 0.417 | 0.531 | 123 | 0.268 | 19 | 136,105,73,70,50,34,25,19 |

### Label-independent selections

| algorithm | configuration | k | covariance | silhouette | beta_cv | stability | cause_n | cause_ami | cause_ari | shutdown_n | shutdown_ami | min_size | sizes | selection_reason |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| complete | combined | 2 | none | 0.392 | 0.583 | 0.533 | 71 | 0.0924 | 0.0571 | 123 | -0.000613 | 7 | 505,7 | diagnostic fallback |
| complete | signal | 2 | none | 0.466 | 0.497 | 0.817 | 71 | 0.352 | 0.504 | 123 | 0.26 | 150 | 362,150 | size and stability |
| complete | temporal | 2 | none | 0.406 | 0.572 | 0.5 | 71 | 0.0924 | 0.0571 | 123 | 0.0133 | 16 | 496,16 | size preference only |
| gmm | combined | 9 | full | 0.0516 | 0.622 | 0.763 | 71 | 0.387 | 0.379 | 123 | 0.305 | 8 | 233,104,53,44,42,12,8,8,8 | BIC, size and stability |
| gmm | signal | 9 | full | 0.0584 | 0.447 | 0.61 | 71 | 0.335 | 0.32 | 123 | 0.254 | 6 | 140,113,67,61,43,40,35,7,6 | BIC, size and stability |
| gmm | temporal | 13 | full | 0.225 | 0.421 | 0.644 | 71 | 0.451 | 0.438 | 123 | 0.288 | 5 | 83,69,66,60,55,47,30,29,21,21,17,9,5 | BIC, size and stability |
| ward | combined | 13 | none | 0.227 | 0.468 | 0.609 | 71 | 0.456 | 0.423 | 123 | 0.241 | 18 | 70,54,54,48,44,44,42,39,31,28,20,20,18 | size and stability |
| ward | signal | 2 | none | 0.471 | 0.502 | 0.805 | 71 | 0.267 | 0.422 | 123 | 0.337 | 240 | 272,240 | size and stability |
| ward | temporal | 11 | none | 0.345 | 0.361 | 0.655 | 71 | 0.426 | 0.433 | 123 | 0.236 | 19 | 73,70,57,55,53,52,50,34,25,24,19 | size and stability |

### Exploratory maximum cause AMI

These use the evaluated labels to choose a model and require independent confirmation.

| algorithm | configuration | k | covariance | silhouette | beta_cv | stability | cause_n | cause_ami | cause_ari | shutdown_n | shutdown_ami | min_size | sizes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| complete | combined | 13 | none | 0.176 | 0.56 | 0.552 | 71 | 0.537 | 0.451 | 123 | 0.28 | 2 | 205,60,52,52,47,24,23,22,14,4,4,3,2 |
| complete | signal | 5 | none | 0.233 | 0.507 | 0.492 | 71 | 0.496 | 0.644 | 123 | 0.207 | 4 | 308,146,50,4,4 |
| complete | temporal | 10 | none | 0.321 | 0.43 | 0.541 | 71 | 0.62 | 0.792 | 123 | 0.302 | 3 | 166,79,73,61,58,30,29,7,6,3 |
| gmm | combined | 21 | full | 0.065 | 0.543 | 0.431 | 71 | 0.51 | 0.443 | 123 | 0.264 | 3 | 157,53,41,41,39,22,18,18,17,15,13,13,10,9,8,8,8,7,7,5,3 |
| gmm | signal | 23 | tied | 0.307 | 0.237 | 0.691 | 71 | 0.441 | 0.407 | 123 | 0.204 | 3 | 112,49,47,41,34,31,24,22,22,16,15,14,13,12,12,12,11,5,5,4,4,4,3 |
| gmm | temporal | 19 | tied | 0.318 | 0.317 | 0.62 | 71 | 0.548 | 0.511 | 123 | 0.272 | 3 | 84,58,50,42,42,33,28,26,24,24,21,19,15,14,10,8,6,5,3 |
| ward | combined | 15 | none | 0.238 | 0.449 | 0.604 | 71 | 0.477 | 0.43 | 123 | 0.25 | 7 | 70,54,48,44,44,42,39,33,31,28,21,20,18,13,7 |
| ward | signal | 18 | none | 0.339 | 0.245 | 0.734 | 71 | 0.417 | 0.385 | 123 | 0.217 | 3 | 130,54,47,38,37,31,24,22,21,20,19,19,15,14,9,5,4,3 |
| ward | temporal | 23 | none | 0.368 | 0.249 | 0.746 | 71 | 0.507 | 0.466 | 123 | 0.241 | 4 | 55,39,38,32,31,30,29,28,27,23,22,22,22,20,17,17,14,12,9,8,7,6,4 |

All 345 candidates are saved in all_scores.csv. All successful hard partitions are saved in all_assignments.csv. Scores across feature spaces describe different geometries and need interpretation alongside original-unit profiles.

## F. Feature configuration comparison

At eight clusters, temporal-only complete linkage reaches cause AMI 0.571 versus 0.444 for signals and 0.376 for combined inputs. Ward reaches 0.417 with temporal inputs, 0.384 with signals and 0.409 combined. GMM reaches 0.453 temporal, 0.325 signal and 0.400 combined. Timing is informative in this labeled sample, while combining inputs fails to improve consistently over timing alone.

These are same-cohort comparisons. Temporal agreement can reflect national schedules or selective documentation. Combined inputs can change geometry and boundaries, so a favorable AMI does not alone establish added causal information.

A limited sensitivity test halves the standardized temporal block in the combined hierarchical models:

| algorithm | temporal_weight | k | silhouette | beta_cv | effective_clusters | min_size | max_size | small_clusters | sizes | cause_n | shutdown_n | cause_ami | cause_ari | shutdown_ami | shutdown_ari |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ward | 0.5 | 8 | 0.243 | 0.448 | 8 | 22 | 153 | 0 | 153,105,60,57,40,38,37,22 | 71 | 123 | 0.409 | 0.373 | 0.235 | 0.204 |
| complete | 0.5 | 8 | 0.225 | 0.48 | 8 | 3 | 224 | 2 | 224,127,84,46,14,10,4,3 | 71 | 123 | 0.496 | 0.715 | 0.288 | 0.458 |

This is an explicit sensitivity analysis rather than another tuned selection. The original signal features remain the direct test of the research hypothesis about measurement behavior. Timing-only and combined configurations test complementary retrospective hypotheses.

## G. Algorithm comparison

Ward and complete linkage give directly comparable geometric partitions within a feature set. GMM represents elliptical densities and uncertain membership. Bounded signals, repeated zeros, circular time and binary recurrence can produce thin or artificial Gaussian modes. Convergence alone cannot establish meaningful outage groups.

| configuration | fits | convergence_rate | median_seed_ari | median_subsample_ari | minimum_hard_size | median_uncertain_fraction |
| --- | --- | --- | --- | --- | --- | --- |
| combined | 69 | 1 | 0.651 | 0.678 | 2 | 0.0312 |
| signal | 69 | 1 | 0.723 | 0.717 | 1 | 0.0508 |
| temporal | 69 | 1 | 0.73 | 0.694 | 1 | 0.0156 |

Selected GMM fit and probability diagnostics:

| configuration | k | covariance | bic | aic | log_likelihood | converged | effective_clusters | min_effective_mass | seed_ari | max_probability_median | uncertain_fraction | entropy_mean |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| combined | 9 | full | -1.77e+03 | -4.74e+03 | 6 | True | 9 | 8 | 0.834 | 1 | 0 | 0.00232 |
| signal | 9 | full | -3.01e+03 | -4.38e+03 | 4.91 | True | 9 | 6 | 0.65 | 0.998 | 0.0605 | 0.043 |
| temporal | 13 | full | -2.57e+03 | -3.4e+03 | 3.7 | True | 13 | 5 | 0.574 | 1 | 0.00586 | 0.00271 |

High maximum component probabilities are conditional on the mixture assumptions and cannot establish outage causes. BIC may prefer fine density partitions of non-Gaussian variables.

Cross-algorithm agreement at eight:

| configuration | left | right | ari | ami |
| --- | --- | --- | --- | --- |
| signal | complete | gmm | 0.605 | 0.636 |
| signal | complete | ward | 0.624 | 0.745 |
| signal | gmm | ward | 0.519 | 0.606 |
| temporal | complete | gmm | 0.402 | 0.52 |
| temporal | complete | ward | 0.456 | 0.597 |
| temporal | gmm | ward | 0.361 | 0.51 |
| combined | complete | gmm | 0.406 | 0.488 |
| combined | complete | ward | 0.287 | 0.478 |
| combined | gmm | ward | 0.338 | 0.524 |

## H. Detailed cause-associated cluster findings

For each fixed-eight configuration, show the branch with the largest confirmed exam or cable-cut count. This uses labels retrospectively. Label coverage, fraction among confirmed members, capture of all known examples and enrichment have different denominators. All unknown members remain unresolved.

| algorithm | configuration | cluster | cause | total | confirmed | hits | label_coverage | labeled_share | cause_capture | enrichment | countries | country_day_proxies |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| complete | combined | 2 | cable-cut | 205 | 12 | 11 | 0.0585 | 0.917 | 0.786 | 4.65 | 9 | 11 |
| complete | combined | 0 | exams | 66 | 25 | 22 | 0.379 | 0.88 | 0.564 | 1.6 | 2 | 22 |
| complete | signal | 2 | cable-cut | 225 | 14 | 11 | 0.0622 | 0.786 | 0.786 | 3.98 | 9 | 11 |
| complete | signal | 0 | exams | 54 | 22 | 22 | 0.407 | 1 | 0.564 | 1.82 | 2 | 22 |
| complete | temporal | 1 | cable-cut | 87 | 14 | 8 | 0.161 | 0.571 | 0.571 | 2.9 | 8 | 8 |
| complete | temporal | 0 | exams | 166 | 40 | 38 | 0.241 | 0.95 | 0.974 | 1.73 | 2 | 38 |
| gmm | combined | 3 | cable-cut | 238 | 18 | 9 | 0.0756 | 0.5 | 0.643 | 2.54 | 7 | 9 |
| gmm | combined | 1 | exams | 44 | 21 | 21 | 0.477 | 1 | 0.538 | 1.82 | 2 | 21 |
| gmm | signal | 3 | cable-cut | 183 | 10 | 8 | 0.0546 | 0.8 | 0.571 | 4.06 | 7 | 8 |
| gmm | signal | 1 | exams | 37 | 20 | 20 | 0.541 | 1 | 0.513 | 1.82 | 1 | 20 |
| gmm | temporal | 0 | cable-cut | 123 | 11 | 8 | 0.0894 | 0.727 | 0.571 | 3.69 | 8 | 8 |
| gmm | temporal | 4 | exams | 51 | 23 | 23 | 0.451 | 1 | 0.59 | 1.82 | 2 | 23 |
| ward | combined | 4 | cable-cut | 70 | 3 | 3 | 0.0429 | 1 | 0.214 | 5.07 | 3 | 3 |
| ward | combined | 0 | exams | 39 | 21 | 21 | 0.538 | 1 | 0.538 | 1.82 | 1 | 21 |
| ward | signal | 3 | cable-cut | 149 | 5 | 4 | 0.0336 | 0.8 | 0.286 | 4.06 | 4 | 4 |
| ward | signal | 0 | exams | 58 | 23 | 22 | 0.397 | 0.957 | 0.564 | 1.74 | 2 | 22 |
| ward | temporal | 2 | cable-cut | 70 | 11 | 9 | 0.157 | 0.818 | 0.643 | 4.15 | 8 | 9 |
| ward | temporal | 0 | exams | 136 | 36 | 32 | 0.265 | 0.889 | 0.821 | 1.62 | 2 | 32 |

Original-unit branch medians:

| algorithm | configuration | cluster | cause | bgp_relative_drop_pct_median | ap_relative_drop_pct_median | bgp_longest_drop_minutes_median | ap_longest_drop_minutes_median | bgp_ap_drop_overlap_median | local_start_hour_median | duration_h_median |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| complete | combined | 2 | cable-cut | 4.86 | 23.6 | 0 | 40 | 0 | 12 | 1.5 |
| complete | combined | 0 | exams | 95.3 | 97.3 | 205 | 210 | 1 | 6 | 3.5 |
| complete | signal | 2 | cable-cut | 3.85 | 22.7 | 0 | 50 | 0 | 11 | 2.17 |
| complete | signal | 0 | exams | 95.4 | 97.3 | 205 | 208 | 1 | 5 | 3.5 |
| complete | temporal | 1 | cable-cut | 7.12 | 31.5 | 0 | 230 | 0 | 13 | 5.17 |
| complete | temporal | 0 | exams | 22.9 | 63.9 | 120 | 130 | 0.917 | 5 | 2.46 |
| gmm | combined | 3 | cable-cut | 3.08 | 25.5 | 0 | 60 | 0 | 11 | 2.17 |
| gmm | combined | 1 | exams | 95.8 | 97.5 | 205 | 210 | 1 | 5 | 3.5 |
| gmm | signal | 3 | cable-cut | 4.57 | 22.6 | 0 | 45 | 0 | 11 | 1.92 |
| gmm | signal | 1 | exams | 95.9 | 97.5 | 210 | 210 | 1 | 5 | 3.5 |
| gmm | temporal | 0 | cable-cut | 6.68 | 28.8 | 0 | 70 | 0 | 14 | 3 |
| gmm | temporal | 4 | exams | 95.3 | 96.4 | 190 | 205 | 1 | 6 | 3.42 |
| ward | combined | 4 | cable-cut | 4.95 | 24.3 | 0 | 40 | 0 | 15 | 1.12 |
| ward | combined | 0 | exams | 95.8 | 97.5 | 210 | 210 | 1 | 6 | 3.5 |
| ward | signal | 3 | cable-cut | 4.1 | 22 | 0 | 40 | 0 | 10 | 1.67 |
| ward | signal | 0 | exams | 95.4 | 97.3 | 205 | 210 | 1 | 6 | 3.5 |
| ward | temporal | 2 | cable-cut | 6.46 | 28.3 | 0 | 138 | 0 | 16 | 4.75 |
| ward | temporal | 0 | exams | 24.1 | 66.5 | 120 | 130 | 0.932 | 6 | 2.83 |

Selected-model branches at their own component counts are in principal_cause_branches.csv. Cause composition tables retain other categories. Branches can split into multiple subgroups across cuts and algorithms. Membership Jaccard and contingency tables compare actual observations rather than equating IDs.

Country-day proxies do not verify independent incidents. Raw trace representatives are selected near the signal-space centroid among confirmed examples, using cached measurements. Gray spans mark documented UTC events. Trace display uses a 24-hour median for both signals; AP feature baselines use seven days. representative_traces.csv records observations and returned samples.

## I. Geographic confounding and robustness

Only **0 of 30 labeled countries** have multiple confirmed causes. Within-country permutations are uninformative if each country's label is constant. Geographic confounding remains unresolved.

| algorithm | configuration | cause_ami | global_p | within_country_p | countries_with_cause_diversity |
| --- | --- | --- | --- | --- | --- |
| complete | combined | 0.0924 | 0.002 | 1 | 0 |
| complete | signal | 0.352 | 0.002 | 1 | 0 |
| complete | temporal | 0.0924 | 0.002 | 1 | 0 |
| gmm | combined | 0.387 | 0.002 | 1 | 0 |
| gmm | signal | 0.335 | 0.002 | 1 | 0 |
| gmm | temporal | 0.451 | 0.002 | 1 | 0 |
| ward | combined | 0.456 | 0.002 | 1 | 0 |
| ward | signal | 0.267 | 0.002 | 1 | 0 |
| ward | temporal | 0.426 | 0.002 | 1 | 0 |

Country-grouped intervals resample fixed selected memberships, excluding refit/selection uncertainty:

| algorithm | configuration | k | ci_low | ci_high |
| --- | --- | --- | --- | --- |
| complete | combined | 2 | 0 | 0.285 |
| complete | signal | 2 | 0.0687 | 0.559 |
| complete | temporal | 2 | 0 | 0.289 |
| gmm | combined | 9 | 0.107 | 0.645 |
| gmm | signal | 9 | 0.233 | 0.611 |
| gmm | temporal | 13 | 0.327 | 0.602 |
| ward | combined | 13 | 0.201 | 0.701 |
| ward | signal | 2 | 0.0198 | 0.461 |
| ward | temporal | 11 | 0.33 | 0.605 |

Leave-one-country-out refits for fixed-eight signal and combined models:

| algorithm | configuration | median_membership_ari | min_membership_ari | min_cause_ami | max_cause_ami |
| --- | --- | --- | --- | --- | --- |
| complete | combined | 0.688 | 0.387 | 0.292 | 0.551 |
| complete | signal | 0.785 | 0.606 | 0.297 | 0.534 |
| gmm | combined | 0.83 | 0.591 | 0.294 | 0.492 |
| gmm | signal | 0.866 | 0.545 | 0.237 | 0.408 |
| ward | combined | 0.693 | 0.379 | 0.36 | 0.46 |
| ward | signal | 0.888 | 0.463 | 0.298 | 0.424 |

Genuine held-out assignment refits scaling and model without the held-out country. Complete linkage chooses smallest maximum distance to training members. Ward chooses smallest incremental SSE n/(n+1)*squared centroid distance. GMM uses its posterior. A provisional cause is the training cluster's confirmed majority; clusters without a training cause abstain. These exploratory predictions are kept separately and never label original observations.

| algorithm | configuration | confirmed | countries | prediction_coverage | accuracy_all_labeled | training_majority_accuracy | delta_accuracy | delta_ci_low | delta_ci_high |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| complete | combined | 71 | 29 | 0.972 | 0.225 | 0.549 | -0.324 | -0.621 | 0.375 |
| complete | signal | 71 | 29 | 0.986 | 0.197 | 0.549 | -0.352 | -0.676 | 0.441 |
| gmm | combined | 71 | 29 | 1 | 0.408 | 0.549 | -0.141 | -0.515 | 0.425 |
| gmm | signal | 71 | 29 | 1 | 0.465 | 0.549 | -0.0845 | -0.266 | 0.389 |
| ward | combined | 71 | 29 | 1 | 0.634 | 0.549 | 0.0845 | -0.0875 | 0.419 |
| ward | signal | 71 | 29 | 1 | 0.141 | 0.549 | -0.408 | -0.72 | 0.342 |

Accuracy uses all held-out confirmed rows with abstentions counted incorrect; coverage is shown separately. This sparse retrospective test does not establish usable cause inference.

The table also compares accuracy with predicting the most common cause among training-country confirmed labels. Paired accuracy-difference intervals resample held-out countries from stored predictions, without refitting or selection adjustment. They provide a descriptive check on improvement over that simple reference.

Geographic, timezone and overlap sensitivity:

| algorithm | configuration | variant | n | cause_n | shutdown_n | cause_ami | cause_ari | shutdown_ami | shutdown_ari |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| complete | combined | without_IR_IQ_SY | 414 | 33 | 44 | 0.257 | 0.267 | 0.111 | 0.0258 |
| complete | combined | unambiguous_timezone | 500 | 71 | 123 | 0.367 | 0.333 | 0.181 | 0.189 |
| complete | combined | without_overlap_candidates | 487 | 66 | 114 | 0.366 | 0.341 | 0.201 | 0.194 |
| complete | signal | without_IR_IQ_SY | 414 | 33 | 44 | 0.156 | 0.119 | 0.1 | 0.048 |
| complete | signal | unambiguous_timezone | 500 | 71 | 123 | 0.394 | 0.362 | 0.206 | 0.173 |
| complete | signal | without_overlap_candidates | 487 | 66 | 114 | 0.357 | 0.334 | 0.2 | 0.207 |
| gmm | combined | without_IR_IQ_SY | 414 | 33 | 44 | -0.0407 | -0.00779 | 0.0988 | 0.0716 |
| gmm | combined | unambiguous_timezone | 500 | 71 | 123 | 0.338 | 0.339 | 0.295 | 0.227 |
| gmm | combined | without_overlap_candidates | 487 | 66 | 114 | 0.254 | 0.273 | 0.242 | 0.179 |
| gmm | signal | without_IR_IQ_SY | 414 | 33 | 44 | 0.0451 | 0.0109 | 0.0359 | 0.00533 |
| gmm | signal | unambiguous_timezone | 500 | 71 | 123 | 0.318 | 0.286 | 0.222 | 0.173 |
| gmm | signal | without_overlap_candidates | 487 | 66 | 114 | 0.364 | 0.365 | 0.228 | 0.197 |
| ward | combined | without_IR_IQ_SY | 414 | 33 | 44 | 0.0675 | -0.015 | 0.0456 | -0.00095 |
| ward | combined | unambiguous_timezone | 500 | 71 | 123 | 0.446 | 0.421 | 0.277 | 0.235 |
| ward | combined | without_overlap_candidates | 487 | 66 | 114 | 0.385 | 0.393 | 0.218 | 0.214 |
| ward | signal | without_IR_IQ_SY | 414 | 33 | 44 | 0.136 | 0.11 | 0.1 | 0.0325 |
| ward | signal | unambiguous_timezone | 500 | 71 | 123 | 0.417 | 0.423 | 0.219 | 0.213 |
| ward | signal | without_overlap_candidates | 487 | 66 | 114 | 0.292 | 0.307 | 0.175 | 0.175 |

## J. Assessment of outage cause inference

1. Signal features reveal exam and cable-cut associations across multiple algorithms. Signal-only complete linkage's fixed-eight exam branch has 22/22 confirmed exam cases and its cable-cut branch 11/14 confirmed cases, spanning nine countries. Independent cross-country validity remains limited.
2. Timing features organize scheduled/recurrent events and yield the highest fixed-eight cause AMI for all three algorithms in this execution. They may reflect national practices and documentation.
3. Combined features do not consistently improve over timing alone. They can preserve enriched signal-related branches while changing density partitions and their stability. A universal benefit is not established by a favorable maximum-AMI candidate.
4. Exams and cable cuts are the main interpretable candidate cause families. Other categories have too few confirmed examples.
5. Cross-algorithm agreement should use branch membership and confirmed composition. Shared enrichment can persist despite different cluster boundaries.
6. Causes of unlabeled observations remain unknown. Cluster purity and component probabilities cannot be converted to cause probabilities from these selective labels.
7. Stronger evidence requires independent verification, multiple causes per country, more non-shutdown causes, reliable incident IDs and a reserved country/incident evaluation set.

Descriptive association, retrospective characterization and independently validated cause prediction are distinct claims. This study primarily supports the first two.

## K. Recommended final methodology

Prioritize signal-only hierarchical clustering as the primary measurement-signature result and compare both linkages on the same cohort, preprocessing and cuts. In this execution, ward has the highest fixed-eight signal subsampling stability. Inspect minimum sizes, physical traces and neighboring cuts alongside it.

Use label-independent selections for headline comparisons, fixed-eight views for interpretable matching, and maximum-AMI configurations as exploratory findings. Temporal and combined models are controlled extensions. GMM contributes density and uncertainty diagnostics, but BIC and confidence cannot resolve sparse, country-dependent cause validation.

Confirm the final presentation choice with the research team. Present binary shutdown evaluation as supplementary to specific-cause discovery.

## L. Limitations and next steps

- Named confirmed causes cover 71/512 observations. Labels are selective, geographically concentrated and lack independent incident IDs.
- Five subsamples and 500 country resamples/permutations are limited diagnostics. Scanning many cuts and selecting models adds uncertainty beyond the displayed intervals.
- Country timezone choices can be ambiguous. Recurrence uses future events.
- Gaussian assumptions are strained by bounded, correlated, discrete and zero-heavy variables. Regularization and convergence do not establish scientific validity.
- Actual installed package versions differ from historical pins; hashes and versions are recorded.
- Rebuilding upstream features from measurements remains a separate missing-script issue. This experiment starts from verified committed feature tables.
- Regional/ASN extensions were deferred to prioritize the complete requested country study.
- The first execution stopped on a utility syntax error before fitting. It was corrected and notebooks rerun. Final failed GMM candidate fits: 0. Convergence warnings are retained in gmm_initializations.csv. Nonconvergence stays visible in score tables.

Feasible next work is independent review of exam/cable-cut examples, broader confirmed labels spanning multiple causes per country, incident grouping, and a new held-out validation set before cause attribution.

## M. Artifact index

- notebooks/comparative_clustering/00_data_preparation_and_feature_analysis.ipynb
- notebooks/comparative_clustering/01_ward_clustering.ipynb
- notebooks/comparative_clustering/02_complete_linkage_clustering.ipynb
- notebooks/comparative_clustering/03_gaussian_mixture_clustering.ipynb
- notebooks/comparative_clustering/04_cross_model_and_feature_comparison.ipynb
- notebooks/comparative_clustering/05_cluster_interpretation_and_cause_associations.ipynb
- notebooks/comparative_clustering/06_robustness_and_geographic_validation.ipynb

Shared code in notebooks/comparative_clustering/:
- study.py — data verification, preparation, models, metrics, selections, profiles and robustness.
- write_summary.py — this synthesis.
- reproduce.py — ordered notebook execution and final report.
- README.md — dependencies and run order.

Machine-readable outputs:
- results/comparative_clustering/all_assignments.csv
- results/comparative_clustering/all_scores.csv
- results/comparative_clustering/cause_branch_matches.csv
- results/comparative_clustering/cause_composition.csv
- results/comparative_clustering/cause_country_counts.csv
- results/comparative_clustering/cause_permutations.csv
- results/comparative_clustering/cluster_profiles.csv
- results/comparative_clustering/cohort.csv
- results/comparative_clustering/COMPARATIVE_CLUSTERING_SUMMARY.md
- results/comparative_clustering/complete_assignments.csv
- results/comparative_clustering/complete_scores.csv
- results/comparative_clustering/contingency_combined_complete_gmm.csv
- results/comparative_clustering/contingency_combined_complete_ward.csv
- results/comparative_clustering/contingency_combined_gmm_ward.csv
- results/comparative_clustering/contingency_signal_complete_gmm.csv
- results/comparative_clustering/contingency_signal_complete_ward.csv
- results/comparative_clustering/contingency_signal_gmm_ward.csv
- results/comparative_clustering/contingency_temporal_complete_gmm.csv
- results/comparative_clustering/contingency_temporal_complete_ward.csv
- results/comparative_clustering/contingency_temporal_gmm_ward.csv
- results/comparative_clustering/country_grouped_cause_intervals.csv
- results/comparative_clustering/country_removal_refits.csv
- results/comparative_clustering/cross_algorithm_agreement.csv
- results/comparative_clustering/eight_comparison.csv
- results/comparative_clustering/excluded.csv
- results/comparative_clustering/feature_boundaries.csv
- results/comparative_clustering/feature_correlations.csv
- results/comparative_clustering/feature_distributions.csv
- results/comparative_clustering/geographic_and_overlap_sensitivity.csv
- results/comparative_clustering/geographic_composition.csv
- results/comparative_clustering/gmm_assignments.csv
- results/comparative_clustering/gmm_failures.json
- results/comparative_clustering/gmm_initializations.csv
- results/comparative_clustering/gmm_probabilities.csv
- results/comparative_clustering/gmm_scores.csv
- results/comparative_clustering/gmm_uncertainty.csv
- results/comparative_clustering/heldout_cause_assignments.csv
- results/comparative_clustering/heldout_summary.csv
- results/comparative_clustering/manifest.json
- results/comparative_clustering/model_summary.csv
- results/comparative_clustering/notebook_execution.csv
- results/comparative_clustering/principal_cause_branches.csv
- results/comparative_clustering/refit_summary.csv
- results/comparative_clustering/representative_traces.csv
- results/comparative_clustering/shutdown_composition.csv
- results/comparative_clustering/temporal_weight_sensitivity.csv
- results/comparative_clustering/timing_reconciliation.csv
- results/comparative_clustering/ward_assignments.csv
- results/comparative_clustering/ward_scores.csv

Figures:
- results/comparative_clustering/figures/cause_composition.png
- results/comparative_clustering/figures/dendrogram_complete_combined.png
- results/comparative_clustering/figures/dendrogram_complete_signal.png
- results/comparative_clustering/figures/dendrogram_complete_temporal.png
- results/comparative_clustering/figures/dendrogram_ward_combined.png
- results/comparative_clustering/figures/dendrogram_ward_signal.png
- results/comparative_clustering/figures/dendrogram_ward_temporal.png
- results/comparative_clustering/figures/eight_metric_heatmap.png
- results/comparative_clustering/figures/feature_analysis.png
- results/comparative_clustering/figures/gmm_information_criteria.png
- results/comparative_clustering/figures/gmm_uncertainty.png
- results/comparative_clustering/figures/metric_curves.png
- results/comparative_clustering/figures/profile_complete_combined.png
- results/comparative_clustering/figures/profile_complete_signal.png
- results/comparative_clustering/figures/profile_complete_temporal.png
- results/comparative_clustering/figures/profile_gmm_combined.png
- results/comparative_clustering/figures/profile_gmm_signal.png
- results/comparative_clustering/figures/profile_gmm_temporal.png
- results/comparative_clustering/figures/profile_ward_combined.png
- results/comparative_clustering/figures/profile_ward_signal.png
- results/comparative_clustering/figures/profile_ward_temporal.png
- results/comparative_clustering/figures/representative_traces.png

The models/ subdirectory stores all retained GMM candidates and six hierarchical trees as joblib files. *_scores.csv and *_assignments.csv are algorithm-specific outputs; all_scores.csv and all_assignments.csv consolidate them. Model probabilities, enrichment, memberships and robustness inputs are retained for independent inspection.
