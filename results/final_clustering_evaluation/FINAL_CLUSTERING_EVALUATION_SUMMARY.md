> **Preserved executed research report.** The [current workflow and interpretation](../../docs/MODELING.md) distinguish descriptive clustering from corrected country-held-out cause assignment. Fixed-eight and branch-rule choices followed exploratory development, not an independent preregistered external selection. Historical provenance and numerical report contents below remain unchanged. Superseded standalone notebooks are recoverable from the [cleanup snapshot](../../docs/REORGANIZATION.md). The original feature-builder and UTC/IBR caches have since been recovered; see the [verified feature rebuild](../../docs/REPRODUCIBILITY.md#offline-feature-rebuild).

# Final clustering evaluation and selective cause suggestions

## A. Executive summary

This final study preserves **512 country-level outage observations across 80 countries**, including **71 confirmed named causes across 30 countries**, and evaluates nine fixed-eight algorithm/feature configurations. Ward, complete linkage and GMM receive signal-only, temporal-only and combined inputs. Cause labels are reserved for provisional mapping and validation after unsupervised fitting. Documented starts span 2022-02-16 18:25:00+00:00 through 2024-10-22 12:30:00+00:00. The remaining 441 observations have no confirmed named cause.

Timing-only country-held-out accuracy is **70.4% Ward, 73.2% complete and 74.6% GMM**, compared with **11.3%, 18.3% and 35.2%** using signals alone. All combined models fall below timing alone. The majority baseline is **54.9%**. Timing's balanced accuracies are only **35.4%, 41.4% and 37.5%**, showing substantial minority-cause failures despite favorable overall accuracy.

Signal-only Ward/complete exam branches have Jaccard **0.931** (54 shared observations), but exam cause transfer is weak. For signal-only selective cable-cut suggestions, two-algorithm agreement yields **6 correct of 7 confirmed flags (85.7% precision)** and captures **6/14 confirmed cable cuts (42.9% recall)**. Its 73 flags include 66 unknowns, so that precision does not validate most flagged observations. Three-algorithm agreement leaves no confirmed cable-cut flags in held-out evaluation.

The evaluation distinguishes descriptive cause associations, retrospective signature characterization and country-held-out cause assignment. Exams and cable cuts recur as candidate signal patterns, but independent cause inference remains uncertain. All six named causes are retained and unknown labels remain unknown. The tables below include minority-class performance, coverage and country-based uncertainty.

Independent historical investigation is deferred. No confirmed source labels are created or changed.

## B. Implementation audit and reproducibility

Repository base commit: 00d845112e357fb7d82c0b8492180a03c4dda35f. Original comparative study remains under notebooks/comparative_clustering/ and results/comparative_clustering/. New work is isolated in final_clustering_evaluation/ subdirectories.

| area | finding |
| --- | --- |
| cohort | 512 unique events and all nine configurations share the same rows |
| features | Signed drops, single log1p durations, continuous z-scores, recurrence binary |
| labels | 71 named confirmed causes, six categories. Unknowns remain unknown |
| geography | No within-country cause diversity; permutations cannot resolve confounding |
| mapping | Earlier majority ties used row order; final mappings abstain on ties. A 1/1/1 training tie affected 21 Syrian examples in combined Ward |
| selection | All final held-out experiments fix k=8 before examining outcomes |
| GMM | Saved full-cohort GMM models reproduce their stored memberships; held-out covariance selection uses training-country BIC, convergence and size only |
| independence | country-day is a proxy; reliable incident IDs unavailable |
| past scope | Earlier held-out results omitted temporal-only; all nine are now evaluated |
| recurrence | Uses future records; inference is retrospective |

Input hashes:

| path | SHA256 |
| --- | --- |
| data/processed/IODA-outage-features.csv | 57b32ed36326d1e3b14f8628030c2c129891c5a7b12b01824a1efaa7b9acccd2 |
| data/processed/observations_labeled.csv | 8cfd6f5e9b1a76d0e73f02c7945a6ba7eb496a4d818a2d046e1d80b9611f8043 |
| data/processed/IODA-seven-signal-timing-model.csv | 77983cc204c2a0ab4f3c580cbf125ff4cfa40d9b77492a22c6bbce701c3783f7 |
| scripts/04_label_observations.py | 7a0c394102610d77c29f05d0df641f6e80a579b262e0507f428b62fd96290e49 |
| scripts/05_cluster.py | a72392eb55ae06e3176be5933bd421a84ba203fd245737b3da6e846576b790a3 |
| scripts/09_compare_protocols.py | 6eedb233cf1440dc4c12741c25a99892e311f0dc1bc9c51fbd6147f1b8a2bbec |

Dependencies: {'numpy': '2.1.3', 'pandas': '2.3.1', 'scipy': '1.15.3', 'scikit-learn': '1.6.1', 'matplotlib': '3.10.0', 'nbformat': '5.10.4', 'nbclient': '0.10.2', 'pytz': '2024.1', 'joblib': '1.4.2', 'threadpoolctl': '3.5.0', 'ipykernel': '6.30.1'}. Python 3.13.5. Random seeds are 17/41 for inherited GMM initialization, 17 for subsamples, 99 for country accuracy bootstraps and 83 for selective precision intervals.

All seven notebooks executed successfully with zero cell errors; notebook_execution.csv records their status. GMM training-fold fits use seed 17, three initializations, maximum 400 iterations, tolerance .001 and covariance regularization 1e-5. The manifest records both input and reference-output hashes, supporting-code hashes and final protocol settings.

The cohort has finite values in all eleven dimensions. Continuous variables are standardized within a fit, recurrence stays 0/1, signed drops remain, and duration log1p is applied once. Local hour uses the existing first-country-zone integer-hour convention, with 12 ambiguous-zone records flagged. Duration and recurrence can use information after onset, so these are retrospective models.

The source feature table contains 4,915 observations, including 632 country-level rows. Requiring the seven signal dimensions and valid timing leaves this fixed 512-row cohort: 119 country rows lack complete signals and one additional row lacks timing. No missing-value imputation is introduced. The cohort retains 25 overlap candidates and eight repeated model vectors for consistency; these are investigated as dependence concerns rather than silently removed.

Signal inputs are typical relative BGP/AP drop, deepest sustained BGP/AP drop, longest sustained BGP/AP drop duration, and BGP–AP drop overlap. The two signal durations enter as log1p(minutes); drops remain signed percentages and overlap remains the existing ratio. Timing uses sin(2πh/24), cos(2πh/24), a same-entity start within 24±1 hours of another documented observation, and log1p(documented duration in hours). The recurrence calculation can use later observations. Country IDs and all labels are excluded from clustering inputs. IBR is not a dimension of this comparison.

Strict binary shutdown labels are a separate inherited evaluation target: **92 positive, 31 negative and 389 unknown**. Shutdown AMI uses only the 123 known binary labels; named-cause AMI uses only the 71 confirmed causes. Unknowns are not negatives. These targets have different coverage and should not be conflated.

Audit corrections are confined to new artifacts. Final cause mappings abstain when the largest training cause counts tie. Earlier row-order or alphabetical tie breaking could materially change accuracy: one combined-Ward training cluster had one example each of exams, cable cut and generic technical, affecting 21 Syrian test observations. Such a cluster cannot support a unique cause. Preliminary alphabetical mappings remain in fold_cache/ for audit; final tables use fold_cache_unique_majority/.

GMM covariance selection is rerun using training countries only; convergence, minimum hard size five and BIC determine the choice at fixed k=8. This can differ from the full-cohort covariance. The earlier six held-out configurations are reconciled in prior_prediction_reconciliation.csv.

| algorithm | configuration | observations | prior_accuracy | final_accuracy | changed_predictions |
| --- | --- | --- | --- | --- | --- |
| complete | combined | 71 | 0.225 | 0.211 | 8 |
| complete | signal | 71 | 0.197 | 0.183 | 26 |
| gmm | combined | 71 | 0.408 | 0.408 | 7 |
| gmm | signal | 71 | 0.465 | 0.352 | 38 |
| ward | combined | 71 | 0.634 | 0.169 | 41 |
| ward | signal | 71 | 0.141 | 0.113 | 12 |

Not every GMM discrepancy is explained by the tie correction. Replaying the **current prior implementation** for the Iraq signal-only fold under its original row-order majority rule changes **14 of its 17 saved predictions**. The new fit repeats consistently. Legacy saved outputs therefore do not fully reproduce under the currently available implementation/environment. The exact earlier run state is unavailable, so its root cause is unresolved; do not attribute all changes to tied majorities. legacy_gmm_IQ_fold_replay.csv and diagnostics preserve this evidence. The final report uses newly executed final fold outputs throughout.

Recovery notes: an initial aggregate-trace failure from testing a NumPy array as a Boolean was fixed by testing its length. Plotting failures from shadowed branch/country table variables were fixed by giving the tables distinct names. All affected notebooks were rerun. Windows emitted nonfatal Jupyter selector-thread and unavailable-WMIC CPU-discovery messages; notebook execution completed. Earlier notebooks/results were preserved.

## C. Complete comparative evaluation

All nine primary models use eight clusters/components, fixed before held-out performance. In each country fold every observation from that country is excluded from scaler fitting, clustering and cause mapping. Ward assigns by minimum incremental SSE; complete linkage by minimum maximum member distance; GMM by posterior assignment. Provisional causes are training-confirmed cluster majorities, with abstention for unsupported clusters. No additional supervised model is trained.

Inherited full-cohort fixed-eight GMM covariance choices are **diagonal for signals**, **full for timing**, and **full for combined**. They were chosen by BIC with converged/eight-component/minimum-size checks and a stability preference, without cause labels. Each held-out fold reselects among diagonal, tied and full covariance using training-only convergence, size and BIC. Per-observation covariance choices are stored with predictions. A separate nested search over cluster counts and GMM temporal ablations was not added; the fixed-eight comparisons and targeted hierarchical ablations have priority.

| algorithm | configuration | silhouette | beta_cv | stability | cause_ami | shutdown_ami | accuracy | selective_accuracy | balanced_accuracy | macro_precision | macro_recall | macro_f1 | coverage | abstention_rate | country_weighted_accuracy | delta_accuracy | delta_ci_low | delta_ci_high |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ward | signal | 0.329 | 0.328 | 0.596 | 0.384 | 0.217 | 0.113 | 0.136 | 0.0876 | 0.145 | 0.0876 | 0.0944 | 0.831 | 0.169 | 0.2 | -0.437 | -0.72 | 0.268 |
| ward | temporal | 0.301 | 0.434 | 0.609 | 0.417 | 0.268 | 0.704 | 0.781 | 0.354 | 0.359 | 0.354 | 0.355 | 0.901 | 0.0986 | 0.477 | 0.155 | 0.0152 | 0.528 |
| ward | combined | 0.213 | 0.541 | 0.522 | 0.409 | 0.231 | 0.169 | 0.4 | 0.128 | 0.154 | 0.128 | 0.116 | 0.423 | 0.577 | 0.269 | -0.38 | -0.674 | 0.371 |
| complete | signal | 0.353 | 0.368 | 0.566 | 0.444 | 0.212 | 0.183 | 0.295 | 0.19 | 0.239 | 0.19 | 0.184 | 0.62 | 0.38 | 0.319 | -0.366 | -0.667 | 0.425 |
| complete | temporal | 0.289 | 0.503 | 0.43 | 0.571 | 0.308 | 0.732 | 0.852 | 0.414 | 0.506 | 0.414 | 0.449 | 0.859 | 0.141 | 0.467 | 0.183 | 0.0822 | 0.472 |
| complete | combined | 0.179 | 0.575 | 0.553 | 0.376 | 0.182 | 0.211 | 0.246 | 0.192 | 0.347 | 0.192 | 0.24 | 0.859 | 0.141 | 0.276 | -0.338 | -0.616 | 0.343 |
| gmm | signal | 0.282 | 0.364 | 0.752 | 0.325 | 0.232 | 0.352 | 0.455 | 0.19 | 0.236 | 0.19 | 0.196 | 0.775 | 0.225 | 0.322 | -0.197 | -0.533 | 0.397 |
| gmm | temporal | 0.14 | 0.572 | 0.621 | 0.453 | 0.27 | 0.746 | 0.803 | 0.375 | 0.419 | 0.375 | 0.376 | 0.93 | 0.0704 | 0.529 | 0.197 | 0.0598 | 0.563 |
| gmm | combined | 0.0916 | 0.615 | 0.842 | 0.4 | 0.291 | 0.408 | 0.453 | 0.235 | 0.25 | 0.235 | 0.211 | 0.901 | 0.0986 | 0.375 | -0.141 | -0.493 | 0.458 |

The training-majority reference:

| n | countries | accuracy | selective_accuracy | balanced_accuracy | macro_precision | macro_recall | macro_f1 | coverage | abstention_rate | country_weighted_accuracy |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 71 | 30 | 0.549 | 0.549 | 0.167 | 0.0915 | 0.167 | 0.118 | 1 | 0 | 0.1 |

Paired accuracy differences are evaluated against that training-only baseline. Feature comparisons use paired predictions on identical observations:

| algorithm | comparison | delta_accuracy | delta_ci_low | delta_ci_high |
| --- | --- | --- | --- | --- |
| ward | temporal minus signal | 0.592 | 0.143 | 0.785 |
| ward | combined minus temporal | -0.535 | -0.751 | -0.0556 |
| complete | temporal minus signal | 0.549 | 0 | 0.766 |
| complete | combined minus temporal | -0.521 | -0.73 | -0.08 |
| gmm | temporal minus signal | 0.394 | 0.102 | 0.623 |
| gmm | combined minus temporal | -0.338 | -0.608 | -0.0579 |

Intervals resample held-out countries 500 times from stored predictions, without refitting. They omit model-selection uncertainty and do not resolve repeated incidents. Balanced accuracy is macro recall over six causes, with abstentions incorrect. Macro precision/F1 exclude abstain as a true target category. Country-weighted accuracy gives equal weight to each labeled country.

Silhouette uses Euclidean distances in the transformed input space (higher is more separated). BetaCV is mean within-cluster pair distance divided by mean between-cluster pair distance (lower is more separated). Stability is mean adjusted Rand agreement across five refitted 80% subsamples. AMI compares fitted cluster membership with the known-label subset and adjusts for chance; it is a descriptive association statistic, not held-out prediction accuracy.

## D. Cause-specific performance

The six-category evaluation is primary. Precision/recall denominators and support are retained even for rarely predicted causes. Macro metrics prevent the largest cause category from hiding minority failures.

| cause | precision | recall | f1 | support | countries | algorithm | configuration |
| --- | --- | --- | --- | --- | --- | --- | --- |
| exams | 0.333 | 0.0256 | 0.0476 | 39 | 3 | ward | signal |
| cable-cut | 0.538 | 0.5 | 0.519 | 14 | 10 | ward | signal |
| generic-technical | 0 | 0 | 0 | 9 | 9 | ward | signal |
| government-ordered | 0 | 0 | 0 | 4 | 3 | ward | signal |
| maintenance | 0 | 0 | 0 | 3 | 3 | ward | signal |
| power-outage | 0 | 0 | 0 | 2 | 2 | ward | signal |
| exams | 0.837 | 0.923 | 0.878 | 39 | 3 | ward | temporal |
| cable-cut | 0.692 | 0.643 | 0.667 | 14 | 10 | ward | temporal |
| generic-technical | 0.625 | 0.556 | 0.588 | 9 | 9 | ward | temporal |
| government-ordered | 0 | 0 | 0 | 4 | 3 | ward | temporal |
| maintenance | 0 | 0 | 0 | 3 | 3 | ward | temporal |
| power-outage | 0 | 0 | 0 | 2 | 2 | ward | temporal |
| exams | 0.4 | 0.0513 | 0.0909 | 39 | 3 | ward | combined |
| cable-cut | 0.526 | 0.714 | 0.606 | 14 | 10 | ward | combined |
| generic-technical | 0 | 0 | 0 | 9 | 9 | ward | combined |
| government-ordered | 0 | 0 | 0 | 4 | 3 | ward | combined |
| maintenance | 0 | 0 | 0 | 3 | 3 | ward | combined |
| power-outage | 0 | 0 | 0 | 2 | 2 | ward | combined |
| exams | 0.2 | 0.0256 | 0.0455 | 39 | 3 | complete | signal |
| cable-cut | 0.333 | 0.643 | 0.439 | 14 | 10 | complete | signal |
| generic-technical | 0.4 | 0.222 | 0.286 | 9 | 9 | complete | signal |
| government-ordered | 0.5 | 0.25 | 0.333 | 4 | 3 | complete | signal |
| maintenance | 0 | 0 | 0 | 3 | 3 | complete | signal |
| power-outage | 0 | 0 | 0 | 2 | 2 | complete | signal |
| exams | 0.907 | 1 | 0.951 | 39 | 3 | complete | temporal |
| cable-cut | 0.75 | 0.429 | 0.545 | 14 | 10 | complete | temporal |
| generic-technical | 0.714 | 0.556 | 0.625 | 9 | 9 | complete | temporal |
| government-ordered | 0.667 | 0.5 | 0.571 | 4 | 3 | complete | temporal |
| maintenance | 0 | 0 | 0 | 3 | 3 | complete | temporal |
| power-outage | 0 | 0 | 0 | 2 | 2 | complete | temporal |
| exams | 0.5 | 0.154 | 0.235 | 39 | 3 | complete | combined |
| cable-cut | 0.583 | 0.5 | 0.538 | 14 | 10 | complete | combined |
| generic-technical | 0 | 0 | 0 | 9 | 9 | complete | combined |
| government-ordered | 1 | 0.5 | 0.667 | 4 | 3 | complete | combined |
| maintenance | 0 | 0 | 0 | 3 | 3 | complete | combined |
| power-outage | 0 | 0 | 0 | 2 | 2 | complete | combined |
| exams | 0.833 | 0.385 | 0.526 | 39 | 3 | gmm | signal |
| cable-cut | 0.529 | 0.643 | 0.581 | 14 | 10 | gmm | signal |
| generic-technical | 0.0526 | 0.111 | 0.0714 | 9 | 9 | gmm | signal |
| government-ordered | 0 | 0 | 0 | 4 | 3 | gmm | signal |
| maintenance | 0 | 0 | 0 | 3 | 3 | gmm | signal |
| power-outage | 0 | 0 | 0 | 2 | 2 | gmm | signal |
| exams | 0.881 | 0.949 | 0.914 | 39 | 3 | gmm | temporal |
| cable-cut | 0.632 | 0.857 | 0.727 | 14 | 10 | gmm | temporal |
| generic-technical | 1 | 0.444 | 0.615 | 9 | 9 | gmm | temporal |
| government-ordered | 0 | 0 | 0 | 4 | 3 | gmm | temporal |
| maintenance | 0 | 0 | 0 | 3 | 3 | gmm | temporal |
| power-outage | 0 | 0 | 0 | 2 | 2 | gmm | temporal |
| exams | 1 | 0.436 | 0.607 | 39 | 3 | gmm | combined |
| cable-cut | 0.31 | 0.643 | 0.419 | 14 | 10 | gmm | combined |
| generic-technical | 0.188 | 0.333 | 0.24 | 9 | 9 | gmm | combined |
| government-ordered | 0 | 0 | 0 | 4 | 3 | gmm | combined |
| maintenance | 0 | 0 | 0 | 3 | 3 | gmm | combined |
| power-outage | 0 | 0 | 0 | 2 | 2 | gmm | combined |

Confusion matrices include a separate abstention column. A supplementary three-category view (exams, cable-cut, other) is in grouped_three_category_metrics.csv. It is not a replacement for the six-category evaluation. Source causes have selective documentation and country concentration; low minority support limits estimates.

Timing models identify exams most successfully: precision **83.7–90.7%**, recall **92.3–100%**. Their cable-cut precision is **63.2–75.0%** and recall **42.9–85.7%**. No configuration establishes comparable evidence for all four other causes. In particular, high overall accuracy must be read alongside six-class balanced accuracy and the two- and three-example power/maintenance supports.

## E. Temporal feature ablation

Ward and complete linkage compare signals alone, plus log documented duration, cyclic start hour, recurrence, and all timing. All 512 observations and k=8 are fixed. Five 80% subsamples refit preprocessing. Temporal dimensions are not tuned by held-out outcomes.

| algorithm | configuration | silhouette | beta_cv | stability | cause_ami | shutdown_ami | accuracy | balanced_accuracy | macro_f1 | coverage | delta_accuracy | delta_ci_low | delta_ci_high |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ward | signal | 0.329 | 0.328 | 0.596 | 0.384 | 0.217 | 0.113 | 0.0876 | 0.0944 | 0.831 | -0.437 | -0.72 | 0.268 |
| ward | duration | 0.294 | 0.4 | 0.654 | 0.406 | 0.257 | 0.211 | 0.191 | 0.149 | 0.69 | -0.338 | -0.659 | 0.528 |
| ward | start_hour | 0.238 | 0.504 | 0.505 | 0.444 | 0.307 | 0.155 | 0.13 | 0.116 | 0.704 | -0.394 | -0.69 | 0.375 |
| ward | recurrence | 0.293 | 0.372 | 0.651 | 0.359 | 0.213 | 0.141 | 0.118 | 0.121 | 0.394 | -0.408 | -0.708 | 0.359 |
| ward | combined | 0.213 | 0.541 | 0.522 | 0.409 | 0.231 | 0.169 | 0.128 | 0.116 | 0.423 | -0.38 | -0.674 | 0.371 |
| complete | signal | 0.353 | 0.368 | 0.566 | 0.444 | 0.212 | 0.183 | 0.19 | 0.184 | 0.62 | -0.366 | -0.667 | 0.425 |
| complete | duration | 0.23 | 0.471 | 0.392 | 0.497 | 0.291 | 0.465 | 0.291 | 0.315 | 0.831 | -0.0845 | -0.468 | 0.416 |
| complete | start_hour | 0.147 | 0.56 | 0.442 | 0.365 | 0.231 | 0.521 | 0.249 | 0.268 | 0.775 | -0.0282 | -0.265 | 0.315 |
| complete | recurrence | 0.331 | 0.385 | 0.552 | 0.362 | 0.213 | 0.352 | 0.241 | 0.216 | 0.93 | -0.197 | -0.5 | 0.3 |
| complete | combined | 0.179 | 0.575 | 0.553 | 0.376 | 0.182 | 0.211 | 0.192 | 0.24 | 0.859 | -0.338 | -0.616 | 0.343 |

Branch preservation appears in ablation_branch_preservation.csv. Prior half-temporal-weight results remain available in results/comparative_clustering/temporal_weight_sensitivity.csv. Correlation of documented duration with signal run lengths can cause redundant emphasis. A favorable ablation is exploratory rather than an independent feature-selection validation.

Complete linkage improves from **18.3%** signal-only accuracy to **46.5% with duration**, **52.1% with start hour**, and **35.2% with recurrence**. Adding everything reduces it to **21.1%**. Ward's additions remain low at **21.1%, 15.5%, 14.1%**, versus **11.3%** signal-only. No addition beats the temporal-only comparator. These changes reflect altered clustering geometry, not additive predictive effects. duration_spearman_correlations.csv quantifies redundancy with sustained-drop durations. The broader half-weight sensitivity is supplementary and was not used to choose an optimal weight.

Documented duration has Spearman correlation **.720 with AP sustained-drop duration** and **.303 with BGP sustained-drop duration**. Therefore adding documented duration partly repeats existing AP timing information; the two variables are still distinct definitions. This correlation alone does not establish why a particular partition improves or deteriorates.

## F. Outage signature characterization

Original-unit feature medians and interquartile ranges are saved for confirmed target causes, all complete-signal branch members and observations outside each branch. These have distinct denominators. A large mostly unknown branch is not a verified cause profile.

| algorithm | configuration | cause | cluster | total | confirmed | hits | countries |
| --- | --- | --- | --- | --- | --- | --- | --- |
| complete | combined | exams | 0.0 | 66 | 25 | 22 | 14 |
| complete | combined | cable-cut | 2.0 | 205 | 12 | 11 | 59 |
| complete | signal | exams | 0.0 | 54 | 22 | 22 | 7 |
| complete | signal | cable-cut | 2.0 | 225 | 14 | 11 | 58 |
| complete | temporal | exams | 0.0 | 166 | 40 | 38 | 43 |
| complete | temporal | cable-cut | 4.0 | 79 | 4 | 4 | 39 |
| gmm | combined | exams | 1.0 | 44 | 21 | 21 | 3 |
| gmm | combined | cable-cut |  | 0 | 0 | 0 | 0 |
| gmm | signal | exams | 1.0 | 37 | 20 | 20 | 1 |
| gmm | signal | cable-cut | 3.0 | 183 | 10 | 8 | 56 |
| gmm | temporal | exams | 4.0 | 51 | 23 | 23 | 2 |
| gmm | temporal | cable-cut | 0.0 | 123 | 11 | 8 | 51 |
| ward | combined | exams | 0.0 | 39 | 21 | 21 | 2 |
| ward | combined | cable-cut | 4.0 | 70 | 3 | 3 | 34 |
| ward | signal | exams | 0.0 | 58 | 23 | 22 | 9 |
| ward | signal | cable-cut | 3.0 | 149 | 5 | 4 | 52 |
| ward | temporal | exams | 0.0 | 136 | 36 | 32 | 34 |
| ward | temporal | cable-cut | 2.0 | 70 | 11 | 9 | 37 |

Confirmed-target feature distributions:

| cause | feature | n | median | q25 | q75 | countries | country_days |
| --- | --- | --- | --- | --- | --- | --- | --- |
| exams | bgp_relative_drop_pct | 39 | 95.3 | 24.7 | 96.9 | 3 | 39 |
| exams | ap_relative_drop_pct | 39 | 96.7 | 64.5 | 98 | 3 | 39 |
| exams | bgp_deepest_sustained_drop_pct | 39 | 95.8 | 28.5 | 96.9 | 3 | 39 |
| exams | ap_deepest_sustained_drop_pct | 39 | 96.8 | 65.4 | 98.2 | 3 | 39 |
| exams | bgp_longest_drop_minutes | 39 | 210 | 205 | 238 | 3 | 39 |
| exams | ap_longest_drop_minutes | 39 | 210 | 205 | 240 | 3 | 39 |
| exams | bgp_ap_drop_overlap | 39 | 1 | 0.956 | 1 | 3 | 39 |
| exams | duration_h | 39 | 3.58 | 3.42 | 4.08 | 3 | 39 |
| exams | local_start_hour | 39 | 5 | 4 | 5 | 3 | 39 |
| exams | recurrence_24h | 39 | 1 | 0 | 1 | 3 | 39 |
| cable-cut | bgp_relative_drop_pct | 14 | 9.74 | 3.42 | 17.2 | 10 | 14 |
| cable-cut | ap_relative_drop_pct | 14 | 19.5 | 14.5 | 31.7 | 10 | 14 |
| cable-cut | bgp_deepest_sustained_drop_pct | 14 | 11.8 | 6.2 | 23.5 | 10 | 14 |
| cable-cut | ap_deepest_sustained_drop_pct | 14 | 29.2 | 19.8 | 38.7 | 10 | 14 |
| cable-cut | bgp_longest_drop_minutes | 14 | 0 | 0 | 62.5 | 10 | 14 |
| cable-cut | ap_longest_drop_minutes | 14 | 105 | 12.5 | 250 | 10 | 14 |
| cable-cut | bgp_ap_drop_overlap | 14 | 0 | 0 | 0.0441 | 10 | 14 |
| cable-cut | duration_h | 14 | 3.88 | 3.5 | 4.85 | 10 | 14 |
| cable-cut | local_start_hour | 14 | 14 | 3 | 15 | 10 | 14 |
| cable-cut | recurrence_24h | 14 | 0 | 0 | 0 | 10 | 14 |

Confirmed exams have median typical BGP/AP drops **95.35%/96.66%**, sustained-drop lengths **210/210 minutes**, overlap **1.0**, documented duration **3.58 hours**, and local start hour **05:00**. The BGP drop IQR is wide (**24.75–96.92%**), so near-total routing loss does not characterize every exam example. Labels come from Syria, Iraq and Tajikistan.

Confirmed cable cuts have median typical BGP/AP drops **9.74%/19.46%**, deepest sustained AP drop **29.18%**, BGP/AP sustained durations **0/105 minutes**, and overlap **0**. Documented duration has median **3.875 hours** and IQR **3.50–4.85**. A zero sustained BGP duration means the signal did not meet the chosen drop/run definition, not necessarily that no impact occurred.

At complete-signal k=8 the exam branch contains **54 observations**, **22/22 confirmed exams**, and **32 unknowns**: confirmed-label coverage **40.7%**, target capture **56.4%**, enrichment **1.82×** against the confirmed-cohort exam proportion. The cable branch has **225 observations**, **11 cable cuts among 14 confirmed labels**, **211 unknowns**, **6.2% label coverage**, **78.6% capture** and **3.98× enrichment**. See branch_characterization.csv for all algorithms, exact cause/country compositions and country-day counts. These enrichment ratios are descriptive, using the same labels that identify the branches.

Cable cuts can cause greater probing degradation than routing visibility loss, but this is a plausible interpretation of a heterogeneous candidate group rather than a universal physical mechanism. Neither a branch median nor a high confirmed purity establishes a verified cause for its unknown majority.

Representative traces prioritize distinct country-days and geographic diversity. Full-scale panels use 0–130% signal axes and documented UTC boundaries. BGP normalization uses a 24-hour pre-event median and AP seven days; baseline numeric coverage must reach 80%. Ten-minute bins require complete native samples. No interpolation bridges gaps.

Aggregate elapsed-time profiles show median, IQR and actual observation counts for confirmed target causes, all branch members and outside observations. Durations vary, so aggregate plots align onset only. Country-day proxies cannot verify independence. No new API retrieval or historical cause investigation was performed.

The stricter cached-trace baseline check passes **508/512 observations for each signal**; four lack sufficient numeric baseline coverage. This visualization restriction does not remove observations from the already finite engineered-feature cohort. Representative traces use distinct documented UTC dates as well as prioritizing different countries, avoiding same-day cross-country examples as apparently independent incidents. All-cluster standardized profiles, label-coverage counts and exact per-cluster statistics are provided separately.

## G. Cross-algorithm consistency

Branches use prespecified evidence: >=3 confirmed target examples and >=70% target purity; maximize hits, then purity, then smallest cluster ID. This descriptive branch identification uses the evaluated labels. Pairwise overlap is independently calculated from event IDs:

| configuration | cause | left | right | intersection | union | jaccard |
| --- | --- | --- | --- | --- | --- | --- |
| signal | exams | ward | complete | 54 | 58 | 0.931 |
| signal | exams | ward | gmm | 37 | 58 | 0.638 |
| signal | exams | complete | gmm | 37 | 54 | 0.685 |
| signal | cable-cut | ward | complete | 149 | 225 | 0.662 |
| signal | cable-cut | ward | gmm | 129 | 203 | 0.635 |
| signal | cable-cut | complete | gmm | 178 | 230 | 0.774 |
| temporal | exams | ward | complete | 122 | 180 | 0.678 |
| temporal | exams | ward | gmm | 51 | 136 | 0.375 |
| temporal | exams | complete | gmm | 51 | 166 | 0.307 |
| temporal | cable-cut | ward | complete | 0 | 149 | 0 |
| temporal | cable-cut | ward | gmm | 45 | 148 | 0.304 |
| temporal | cable-cut | complete | gmm | 0 | 202 | 0 |
| combined | exams | ward | complete | 39 | 66 | 0.591 |
| combined | exams | ward | gmm | 37 | 46 | 0.804 |
| combined | exams | complete | gmm | 44 | 66 | 0.667 |
| combined | cable-cut | ward | complete | 70 | 205 | 0.341 |
| combined | cable-cut | ward | gmm | 0 | 70 | 0 |
| combined | cable-cut | complete | gmm | 0 | 205 | 0 |

Exact one-, two- and three-algorithm membership composition is in shared_membership_causes.csv and membership_patterns.csv. Agreement in medians, agreement on the same observations and independent cause verification are different claims.

Predeclared complete-signal cuts 5, 8 and 14:

| k | cause | total | confirmed | hits | intersection | union | jaccard |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 5 | exams | 146 | 45 | 38 | 54 | 146 | 0.37 |
| 5 | cable-cut | 308 | 17 | 13 | 225 | 308 | 0.731 |
| 8 | exams | 54 | 22 | 22 | 54 | 54 | 1 |
| 8 | cable-cut | 225 | 14 | 11 | 225 | 225 | 1 |
| 14 | exams | 54 | 22 | 22 | 54 | 54 | 1 |
| 14 | cable-cut | 181 | 10 | 8 | 181 | 225 | 0.804 |

IDs are meaningful only within their own fitted partition. Membership Jaccard and exact intersections/unions establish correspondence without assuming IDs match.

For signals alone, exam pairwise Jaccard spans **0.638–0.931**; all three algorithms share **37 observations**, including **20 confirmed exams and 17 unknowns**, all from Syria. Cable pairwise Jaccard spans **0.635–0.774**. Their three-way intersection contains **129 observations**, only **three confirmed labels**, including **two cable cuts**; broad membership agreement is therefore not independent cause evidence. Exact geographic composition is in shared_membership_geography.csv.

The complete exam branch is identical at cuts 8 and 14 (54 members); cut 5 merges it into 146 members with 38/45 confirmed exams. Cable membership contracts from 308 at cut 5 to 225 at cut 8 and 181 at cut 14, capturing respectively 13, 11 and 8 confirmed cable cuts. These are complementary views of the same hierarchy, not independently optimized cuts.

## H. Selective cause inference

Evaluate all three thresholds: at least one, at least two and all three algorithms. If both exam and cable thresholds pass, abstain on both. Do not optimize the threshold using held-out labels.

Descriptive full-cohort branch agreement:

| configuration | cause | threshold | flagged | confirmed | unknown | precision | recall | f1 | coverage | abstention | countries | conflicts |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| signal | exams | 1 | 58 | 23 | 35 | 0.9565217391304348 | 0.564 | 0.71 | 0.113 | 0.887 | 9 | 0 |
| signal | cable-cut | 1 | 230 | 14 | 216 | 0.7857142857142857 | 0.786 | 0.786 | 0.449 | 0.551 | 59 | 0 |
| signal | exams | 2 | 54 | 22 | 32 | 1.0 | 0.564 | 0.721 | 0.105 | 0.895 | 7 | 0 |
| signal | cable-cut | 2 | 198 | 12 | 186 | 0.8333333333333334 | 0.714 | 0.769 | 0.387 | 0.613 | 56 | 0 |
| signal | exams | 3 | 37 | 20 | 17 | 1.0 | 0.513 | 0.678 | 0.0723 | 0.928 | 1 | 0 |
| signal | cable-cut | 3 | 129 | 3 | 126 | 0.6666666666666666 | 0.143 | 0.235 | 0.252 | 0.748 | 50 | 0 |
| temporal | exams | 1 | 180 | 42 | 138 | 0.9047619047619048 | 0.974 | 0.938 | 0.352 | 0.648 | 45 | 0 |
| temporal | cable-cut | 1 | 227 | 17 | 210 | 0.7647058823529411 | 0.929 | 0.839 | 0.443 | 0.557 | 64 | 0 |
| temporal | exams | 2 | 122 | 34 | 88 | 0.9411764705882353 | 0.821 | 0.877 | 0.238 | 0.762 | 31 | 0 |
| temporal | cable-cut | 2 | 45 | 9 | 36 | 0.8888888888888888 | 0.571 | 0.696 | 0.0879 | 0.912 | 31 | 0 |
| temporal | exams | 3 | 51 | 23 | 28 | 1.0 | 0.59 | 0.742 | 0.0996 | 0.9 | 2 | 0 |
| temporal | cable-cut | 3 | 0 | 0 | 0 |  | 0 | 0 | 0 | 1 | 0 | 0 |
| combined | exams | 1 | 66 | 25 | 41 | 0.88 | 0.564 | 0.688 | 0.129 | 0.871 | 14 | 0 |
| combined | cable-cut | 1 | 205 | 12 | 193 | 0.9166666666666666 | 0.786 | 0.846 | 0.4 | 0.6 | 59 | 0 |
| combined | exams | 2 | 46 | 22 | 24 | 1.0 | 0.564 | 0.721 | 0.0898 | 0.91 | 4 | 0 |
| combined | cable-cut | 2 | 70 | 3 | 67 | 1.0 | 0.214 | 0.353 | 0.137 | 0.863 | 34 | 0 |
| combined | exams | 3 | 37 | 20 | 17 | 1.0 | 0.513 | 0.678 | 0.0723 | 0.928 | 1 | 0 |
| combined | cable-cut | 3 | 0 | 0 | 0 |  | 0 | 0 | 0 | 1 | 0 | 0 |

Country-held-out branch agreement:

| configuration | cause | threshold | flagged | confirmed | unknown | precision | recall | f1 | coverage | abstention | countries | precision_ci_low | precision_ci_high | conflicts |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| signal | exams | 1 | 17 | 4 | 13 | 0.25 | 0.0256 | 0.0465 | 0.0601 | 0.94 | 8 | 0.0 | 0.9100000000000023 | 0 |
| signal | cable-cut | 1 | 102 | 13 | 89 | 0.6923076923076923 | 0.643 | 0.667 | 0.36 | 0.64 | 21 | 0.4079166666666667 | 0.9200320512820511 | 0 |
| signal | exams | 2 | 7 | 0 | 7 |  | 0 | 0 | 0.0247 | 0.975 | 4 |  |  | 0 |
| signal | cable-cut | 2 | 73 | 7 | 66 | 0.8571428571428571 | 0.429 | 0.571 | 0.258 | 0.742 | 19 | 0.5 | 1.0 | 0 |
| signal | exams | 3 | 0 | 0 | 0 |  | 0 | 0 | 0 | 1 | 0 |  |  | 0 |
| signal | cable-cut | 3 | 25 | 0 | 25 |  | 0 | 0 | 0.0883 | 0.912 | 8 |  |  | 0 |
| temporal | exams | 1 | 110 | 37 | 73 | 0.8918918918918919 | 0.846 | 0.868 | 0.389 | 0.611 | 21 | 0.16666666666666666 | 0.9780314009661836 | 1 |
| temporal | cable-cut | 1 | 89 | 16 | 73 | 0.8125 | 0.929 | 0.867 | 0.314 | 0.686 | 23 | 0.5555555555555556 | 1.0 | 1 |
| temporal | exams | 2 | 72 | 28 | 44 | 0.9285714285714286 | 0.667 | 0.776 | 0.254 | 0.746 | 12 | 0.3616666666666667 | 1.0 | 0 |
| temporal | cable-cut | 2 | 30 | 6 | 24 | 0.8333333333333334 | 0.357 | 0.5 | 0.106 | 0.894 | 13 | 0.3333333333333333 | 1.0 | 0 |
| temporal | exams | 3 | 1 | 1 | 0 | 1.0 | 0.0256 | 0.05 | 0.00353 | 0.996 | 1 | 1.0 | 1.0 | 0 |
| temporal | cable-cut | 3 | 0 | 0 | 0 |  | 0 | 0 | 0 | 1 | 0 |  |  | 0 |
| combined | exams | 1 | 69 | 22 | 47 | 0.8636363636363636 | 0.487 | 0.623 | 0.244 | 0.756 | 7 | 0.0 | 0.993918918918919 | 4 |
| combined | cable-cut | 1 | 91 | 12 | 79 | 0.5833333333333334 | 0.5 | 0.538 | 0.322 | 0.678 | 21 | 0.2579166666666667 | 1.0 | 4 |
| combined | exams | 2 | 9 | 1 | 8 | 1.0 | 0.0256 | 0.05 | 0.0318 | 0.968 | 3 | 1.0 | 1.0 | 0 |
| combined | cable-cut | 2 | 7 | 1 | 6 | 1.0 | 0.0714 | 0.133 | 0.0247 | 0.975 | 3 | 1.0 | 1.0 | 0 |
| combined | exams | 3 | 0 | 0 | 0 |  | 0 | 0 | 0 | 1 | 0 |  |  | 0 |
| combined | cable-cut | 3 | 0 | 0 | 0 |  | 0 | 0 | 0 | 1 | 0 |  |  | 0 |

Each held-out branch uses training labels only under the same deterministic evidence rule. Held-out coverage describes observations in countries with existing confirmed labels. Precision is among selectively confirmed flagged examples; it cannot establish precision on unknown members. A blank precision means no confirmed flagged observations.

Individual algorithms are retained alongside agreement rows in selective_metrics.csv. Country-weighted descriptive precision is supplementary. GMM probability thresholds 0, .8 and .95 are checked in gmm_confidence_sensitivity.csv; these are component probabilities.

The held-out denominator is **283 observations across 30 labeled countries**, including all 71 confirmed causes and 212 unknowns; 229 observations in countries without confirmed causes have no evaluable cause holdout in this protocol. Individual country-weighted precision, confirmed-flag countries, target-hit countries and confirmed-label coverage are recorded in selective_metrics.csv; selective_observation_decisions.csv permits every threshold decision to be audited.

Signal-only cable thresholds one/two/three flag **102/73/25 observations**, with precision **9/13=69.2%, 6/7=85.7%, undefined** and recall **64.3%, 42.9%, 0%**. Two-vote precision's country-bootstrap interval is **50–100%**. Signal-only exam one-vote precision is **1/4=25%**, recall **1/39=2.6%**; two/three votes flag no confirmed exams. This sharply contrasts with descriptive branch purity.

Temporal one-vote agreement yields exam precision **33/37=89.2%**, recall **33/39=84.6%**; cable precision **13/16=81.3%**, recall **13/14=92.9%**. Two votes increase exam precision to **26/28=92.9%** while lowering recall to **66.7%**; cable recall falls to **35.7%**. Three votes have almost no supported coverage. There is no consistent benefit to requiring all three algorithms. These thresholds are compared without declaring one independently validated optimum.

Country bootstrap intervals resample existing labeled countries; intervals of 100–100% based on a single contributing country are degenerate conditional summaries, not evidence of certainty. GMM .95 confidence filtering reduces signal-model accuracy from **35.2% to 21.2%**, while temporal accuracy changes from **74.6% to 76.9%** with fewer retained examples. Confidence is neither calibrated cause probability nor a reliable general improvement.

Unlabeled candidates are saved separately with original blank/unconfirmed causes, agreement votes and original features. They are flags for future investigation, not successfully classified outages.

## I. Geographic confounding and limitations

The 71 confirmed observations retain only one cause category within each labeled country. Thus within-country label permutations cannot separate cause from geography. Cross-algorithm agreement does not resolve that limitation.

Observation- and country-weighted metrics can differ. country_specific_performance.csv identifies which countries contribute successes and failures. The prior country-removal and IR/IQ/SY-exclusion refits remain in results/comparative_clustering/geographic_and_overlap_sensitivity.csv. Those refit sensitivities differ from genuine held-out prediction, which is explicitly implemented here.

The cohort has **80 countries**, but confirmed causes occur in only **30**. Namibia's country code `NA` is preserved as a string; counting it as missing would incorrectly give 29. Exams comprise **39/71 confirmed observations in only three countries**, including 21 Syrian and 17 Iraqi records. Cable cuts have 14 observations in ten countries. Generic technical has nine, government ordered four, maintenance three and power outage two. None of these 30 countries has more than one confirmed cause category.

Timing-only country-weighted accuracy is **47.7% Ward, 46.7% complete and 52.9% GMM**, substantially below their 70–75% observation-weighted accuracy. Removing Iran, Iraq and Syria in the prior refit experiment reduces signal cause AMI to **.136 Ward, .156 complete and .045 GMM**, from **.384, .444 and .325**. The present heldout_country_exclusion_sensitivity.csv instead rescored stored holdout predictions after excluding heavily represented countries; it does not claim an additional independent refit. Confirmed-label distribution is shown in confirmed_label_coverage.png.

Overlapping observations, recurring exam seasons, selective labeling and missing incident IDs can overstate independence. Five subsamples and country bootstrap intervals are descriptive and broad. Some causes have only two or three observations. No new historical labeling is attempted.

## J. Answers to the primary research questions

1. Network measurements reveal candidate recurring exam/cable-cut patterns across algorithms; they do not independently verify causes.
2. Exams and cable cuts have the strongest interpretable support in these six-category labels. Other causes are sparse and heterogeneous.
3. Membership intersections above quantify algorithmic agreement, which varies from similarity of feature medians.
4. Individual duration and start-hour additions improve complete-linkage held-out assignment more than recurrence, but adding every dimension is worse. Ward receives only small improvements. Duration and recurrence are retrospective and do not establish real-time attribution.
5. Held-out accuracy (signal / temporal / combined) is Ward 0.113 / 0.704 / 0.169, complete 0.183 / 0.732 / 0.211, GMM 0.352 / 0.746 / 0.408. Check minority recall, country weighting and paired intervals before interpreting any improvement.
6. Selective suggestions can prioritize a subset for future review, but require abstention and independent evidence.
7. Agreement thresholds trade recall/coverage against confirmed precision. The same threshold need not improve both causes; descriptive and held-out tables are separate.
8. Descriptive association and retrospective characterization are defensible. General-purpose attribution and precision on unknown observations remain unvalidated.
9. Broader blinded labels, multiple causes per country, independent incident grouping and a frozen external test cohort are required.

## K. Recommended final research methodology

Present the country-level seven-signal hierarchy as the core signature experiment, with both Ward and complete linkage showing sensitivity to linkage. Use the fixed-eight view and predeclared neighboring cuts. Add GMM as a complementary check on memberships, and temporal/combined models as controlled extensions.

Use the nine-model held-out table together with per-cause metrics and the majority baseline. Prefer interpretations that survive changes of algorithm and are supported across countries, while explicitly disclosing country concentration. No universal best algorithm is established by one metric.

Presentation figures should include the model comparison, confusion matrices, timing ablation, geographically varied traces, aggregate median/IQR/count profiles and membership overlap. Precision-recall-coverage plots must identify descriptive versus held-out denominators. Unknown flags are candidates for historical review rather than discoveries.

## L. Future research

Freeze the model, feature definitions, branch-selection procedure and agreement thresholds before new investigation. Sample previously unresolved events both inside and outside candidate clusters. Use blinded historical review where feasible, geographic diversity and multiple causes within countries. Establish incident IDs and separate repeated observations. Reserve countries/incidents as an external evaluation set and retain unsuccessful investigations as unknowns.

This historical investigation is explicitly deferred. No candidate suggestions were incorporated into source labels.

## M. Artifact index

- notebooks/final_clustering_evaluation/00_implementation_audit_and_data_verification.ipynb
- notebooks/final_clustering_evaluation/01_complete_heldout_model_evaluation.ipynb
- notebooks/final_clustering_evaluation/02_temporal_feature_ablation.ipynb
- notebooks/final_clustering_evaluation/03_outage_signature_characterization.ipynb
- notebooks/final_clustering_evaluation/04_cross_algorithm_membership_analysis.ipynb
- notebooks/final_clustering_evaluation/05_selective_cause_inference.ipynb
- notebooks/final_clustering_evaluation/06_final_results_and_research_conclusions.ipynb

- notebooks/final_clustering_evaluation/final_study.py
- notebooks/final_clustering_evaluation/reproduce.py
- notebooks/final_clustering_evaluation/supplementary.py
- notebooks/final_clustering_evaluation/validate_outputs.py
- notebooks/final_clustering_evaluation/write_summary.py

notebooks/final_clustering_evaluation/README.md provides execution order. The runner also validates saved artifacts; results/final_clustering_evaluation/verification_checks.csv records those checks.

- results/final_clustering_evaluation/ablation_branch_preservation.csv
- results/final_clustering_evaluation/aggregate_traces.csv
- results/final_clustering_evaluation/aligned_signal_measurements.csv
- results/final_clustering_evaluation/branch_characterization.csv
- results/final_clustering_evaluation/branch_definitions.csv
- results/final_clustering_evaluation/cluster_characterization.csv
- results/final_clustering_evaluation/cohort_audit_details.csv
- results/final_clustering_evaluation/confirmed_cause_country_counts.csv
- results/final_clustering_evaluation/confusion_complete_combined.csv
- results/final_clustering_evaluation/confusion_complete_signal.csv
- results/final_clustering_evaluation/confusion_complete_temporal.csv
- results/final_clustering_evaluation/confusion_gmm_combined.csv
- results/final_clustering_evaluation/confusion_gmm_signal.csv
- results/final_clustering_evaluation/confusion_gmm_temporal.csv
- results/final_clustering_evaluation/confusion_ward_combined.csv
- results/final_clustering_evaluation/confusion_ward_signal.csv
- results/final_clustering_evaluation/confusion_ward_temporal.csv
- results/final_clustering_evaluation/country_specific_performance.csv
- results/final_clustering_evaluation/country_weighted_descriptive_precision.csv
- results/final_clustering_evaluation/duration_spearman_correlations.csv
- results/final_clustering_evaluation/evaluation.csv
- results/final_clustering_evaluation/feature_performance_differences.csv
- results/final_clustering_evaluation/FINAL_CLUSTERING_EVALUATION_SUMMARY.md
- results/final_clustering_evaluation/gmm_confidence_sensitivity.csv
- results/final_clustering_evaluation/grouped_three_category_metrics.csv
- results/final_clustering_evaluation/heldout_country_exclusion_sensitivity.csv
- results/final_clustering_evaluation/heldout_predictions.csv
- results/final_clustering_evaluation/implementation_audit.csv
- results/final_clustering_evaluation/legacy_gmm_IQ_fold_diagnostics.csv
- results/final_clustering_evaluation/legacy_gmm_IQ_fold_replay.csv
- results/final_clustering_evaluation/majority_baseline.csv
- results/final_clustering_evaluation/manifest.json
- results/final_clustering_evaluation/membership_overlap.csv
- results/final_clustering_evaluation/membership_patterns.csv
- results/final_clustering_evaluation/neighboring_cuts.csv
- results/final_clustering_evaluation/notebook_execution.csv
- results/final_clustering_evaluation/per_cause_metrics.csv
- results/final_clustering_evaluation/prior_prediction_reconciliation.csv
- results/final_clustering_evaluation/prior_prediction_reconciliation_summary.csv
- results/final_clustering_evaluation/selective_country_performance.csv
- results/final_clustering_evaluation/selective_metrics.csv
- results/final_clustering_evaluation/selective_observation_decisions.csv
- results/final_clustering_evaluation/shared_membership_causes.csv
- results/final_clustering_evaluation/shared_membership_geography.csv
- results/final_clustering_evaluation/signature_feature_statistics.csv
- results/final_clustering_evaluation/temporal_ablation.csv
- results/final_clustering_evaluation/trace_baseline_coverage.csv
- results/final_clustering_evaluation/trace_representatives.csv
- results/final_clustering_evaluation/unlabeled_candidates_for_future_review.csv
- results/final_clustering_evaluation/verification_checks.csv

- results/final_clustering_evaluation/figures/aggregate_signal_traces.png
- results/final_clustering_evaluation/figures/all_cluster_profiles.png
- results/final_clustering_evaluation/figures/branch_profiles_and_unknowns.png
- results/final_clustering_evaluation/figures/confirmed_label_coverage.png
- results/final_clustering_evaluation/figures/confusion_matrices.png
- results/final_clustering_evaluation/figures/diverse_representative_traces.png
- results/final_clustering_evaluation/figures/heldout_comparison.png
- results/final_clustering_evaluation/figures/membership_overlap.png
- results/final_clustering_evaluation/figures/per_cause_performance.png
- results/final_clustering_evaluation/figures/selective_precision_recall_coverage.png
- results/final_clustering_evaluation/figures/signature_dendrograms.png
- results/final_clustering_evaluation/figures/signature_feature_distributions.png
- results/final_clustering_evaluation/figures/temporal_ablation.png

Share the summary, evaluation.csv, per_cause_metrics.csv, temporal_ablation.csv, membership_overlap.csv and selective_metrics.csv first. Final observation-level folds live in results/final_clustering_evaluation/fold_cache_unique_majority/; fold_cache/ retains preliminary alphabetical results solely for audit. Full trace measurements and candidate flags are retained separately for inspection. Long-form candidate rows can repeat one event across configurations and thresholds; they are not counts of distinct newly identified causes.
