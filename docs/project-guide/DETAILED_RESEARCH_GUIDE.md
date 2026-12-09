# Detailed Modeling Results and Tests

[Project guide index](README.md) · [Repository overview](../../README.md)

Fall 2026 research by Michael Kolby and Grant Eastwood. This project investigates whether outage behavior measured by IODA forms recurring clusters associated with documented causes, and whether those associations transfer to countries excluded from training.

The final experiment compares **Ward hierarchical clustering, complete-linkage hierarchical clustering and Gaussian mixture models (GMM)** using **seven signal features, four temporal features and their eleven-feature combination**. All nine configurations use the same **512 country-level observations from 80 countries**. The broader engineered dataset retains country, region and ASN observations; the final comparative and country-held-out evaluation is country-level.

## Principal findings

- **Signal patterns are useful descriptions of outage behavior.** Examination-related and cable-cut observations show recurring differences in routing visibility and probing reachability. Their branches have substantial unknown membership and geographic concentration.
- **Timing gives stronger retrospective country-held-out cause assignment in the tested configurations.** Accuracy is 70.4–74.6% with timing, 11.3–35.2% with signals, and 16.9–40.8% with combined inputs. The training-majority baseline is 54.9%. Timing's balanced accuracy is only 35.4–41.4%, so its overall accuracy hides minority-cause failures.
- **Agreement can prioritize cases for review.** Two of three signal algorithms flag 73 held-out cable-cut candidates: six confirmed cable cuts, one other confirmed cause and 66 unknowns. Precision among the seven confirmed flags is 85.7%; recall among all fourteen confirmed cable cuts is 42.9%. The unknown flags have not been validated.
- **The feature dataset is reproducible from the retained raw caches.** The offline builder regenerated all 4,915 rows and produced a byte-identical CSV. All 13 engineered signal features and every remaining field matched.

These findings support retrospective outage characterization and selective investigation. They do not establish a general-purpose cause-attribution model or independently confirm unknown outage causes.

## Navigation

| Question | Location |
| --- | --- |
| How were observations, entities, UTC windows and features prepared? | [Data pipeline](../../docs/DATA_PIPELINE.md) |
| What are the current modeling methods and interpretation? | [Modeling guide](../../docs/MODELING.md) and the results below |
| How can I verify or reproduce the work? | [Reproducibility](../../docs/REPRODUCIBILITY.md) |
| Which notebooks should I open? | [Notebook index](../../notebooks/README.md) |
| Where are individual models, predictions and figures? | [Results index](../../results/README.md) |
| Where is the presentation? | [Final PowerPoint](../../results/final_presentation.pptx) |

## Dataset and evaluation populations

One source row is a documented outage observation at a country, region or autonomous-system scope. Several observations can refer to a related physical incident; an observation is not necessarily an independent incident.

| Population | Observations | Role |
| --- | ---: | --- |
| Original investigated-outage documentation | 7,183 | Country/region/ASN source records spanning 2018–2024 |
| Engineered feature export | 4,915 | Resolved, deduplicated 2022+ observations with positive documented UTC duration; 3,335 ASN, 948 region and 632 country rows |
| Country rows considered for the final experiment | 632 | Starting country population |
| Excluded for incomplete/nonfinite signal inputs | 119 | Retained in the exclusion table |
| Additionally excluded for unusable timing | 1 | Retained in the exclusion table |
| Common modeling cohort | 512 | Identical finite rows for all nine configurations; 80 countries |
| Confirmed named causes | 71 | Cause-scoring subset across 30 countries |
| Unknown or unconfirmed named causes | 441 | Remain unlabeled; contribute to unsupervised fitting |
| Observations in countries with confirmed labels | 283 | Country-held-out prediction population: 71 confirmed and 212 unknown |

The feature export's documented starts span **January 20, 2022–October 27, 2024**. The stricter 512-row modeling cohort spans **February 16, 2022–October 22, 2024**. All event boundaries are interpreted as UTC. Dashboard `from`/`until` ranges describe query context and do not define the outage boundaries. The 2022+ analysis cohort is a project selection, a definition of this study’s observation population.

The main inputs are [IODA-outage-features.csv](../../data/processed/IODA-outage-features.csv), [observations_labeled.csv](../../data/processed/observations_labeled.csv) and the frozen [modeling cohort](../../results/comparative_clustering/cohort.csv). [Excluded rows](../../results/comparative_clustering/excluded.csv) retain the modeling exclusions. The earlier `IODA-seven-signal-timing-model.csv` remains a provenance/reconciliation input, rather than the primary final model table.

### Ground-truth labels

A named cause requires an explicit confirmation marker in the documentation. Unknown, blank and unresolved causes remain unknown. Labels interpret or evaluate fitted clusters; they are not input dimensions.

| Confirmed cause | Observations |
| --- | ---: |
| Exams | 39 |
| Cable cut | 14 |
| Generic technical | 9 |
| Government ordered | 4 |
| Maintenance | 3 |
| Power outage | 2 |

The inherited **binary shutdown** target is separate: 92 positive, 31 negative and 389 unknown in the common cohort. Named-cause AMI uses 71 observations; shutdown AMI uses 123. Unknowns are never treated as negatives. Human-reviewed signal flags and automatic alerts describe visibility/quality, not confirmed outage causes.

## From measurements to model inputs

The retained workflow is documentation comparison → entity/time resolution → resumable API collection → documented-UTC backfill → feature engineering → labels/timing → common-cohort selection → clustering and evaluation.

The principal signal sources are BGP routing visibility (`bgp`) and Active Probing reachability (`ping-slash24`). IBR/telescope (`merit-nt`) measurements and supplementary GTR, Mozilla and upstream-path exploration remain available, but are not inputs to the final nine configurations. Telescope coverage is source-, entity- and window-dependent; an empty series, a null sample and a measured zero are different states.

The original bulk collection has 15,642 completed request chunks; the later UTC backfill has 135 distinct requests. A chunk can serve several observations. Request counts therefore do not equal outage counts or prove complete measurements for every event.

### Seven signal features

| Input column | Meaning | Modeling transformation |
| --- | --- | --- |
| `bgp_relative_drop_pct` | BGP event-median loss relative to baseline | Signed percentage, standardized |
| `ap_relative_drop_pct` | Probing event-median loss relative to baseline | Signed percentage, standardized |
| `bgp_deepest_sustained_drop_pct` | Largest BGP loss based on a contiguous 30-minute median | Signed percentage, standardized |
| `ap_deepest_sustained_drop_pct` | Largest probing loss based on a contiguous 30-minute median | Signed percentage, standardized |
| `bgp_longest_drop_minutes` | Longest BGP run below 80% of baseline | `log1p(minutes)`, standardized |
| `ap_longest_drop_minutes` | Longest probing run below 80% of baseline | `log1p(minutes)`, standardized |
| `bgp_ap_drop_overlap` | Joint depressed ten-minute bins divided by bins where either signal is depressed | Ratio, standardized |

BGP uses native five-minute samples and a 24-hour pre-event median; probing uses ten-minute samples and seven pre-event days. Relative loss is `100 × (1 − event median / baseline median)`. A baseline must be positive and meet 80% numeric coverage. Event features also require at least 80% event coverage and three numeric samples. Missing samples break runs. Overlap requires complete joint bins, 80% joint coverage and three bins; it is undefined when neither signal drops. Negative losses represent increases and remain signed.

The broader export has **13 signal features**, including persistence and recovery measures for each signal. Those six additional fields are preserved but excluded from the final seven-feature input. Their definitions, missing-value rules and recovery timing convention are in [Data pipeline](../../docs/DATA_PIPELINE.md#feature-table-and-rules).

### Four temporal features and the combined set

| Input | Definition |
| --- | --- |
| `hour_sin` | `sin(2π × local start hour / 24)` |
| `hour_cos` | `cos(2π × local start hour / 24)` |
| `recurrence_24h` | Another documented onset on the same entity within 24±1 hours before or after the observation |
| `documented_duration_log` | `log1p(documented duration in hours)` |

Local hour uses the existing integer-hour, first-country-timezone convention. Twelve cohort observations have ambiguous country timezones and are flagged. Timing is calculated from the full source observations before final cohort filtering. The two cyclic hour coordinates represent one time-of-day concept. The combined set contains the seven signal and four temporal dimensions.

Continuous inputs receive z-score scaling; recurrence stays binary. During country holdouts, scaling is fitted only on training observations. No country identifier, cause label, shutdown label, human signal flag or automated alert is a clustering input. Duration, forward recurrence and event-window signals make these retrospective analyses.

## Clustering methods and different cuts

Ward builds a hierarchy by minimizing the increase in within-cluster squared variation. Complete linkage merges groups using their maximum cross-group Euclidean distance. Both produce a full hierarchy; a cut selects its reporting granularity. There is no single automatically established number of physical outage causes.

GMM fits Gaussian components and assigns each observation to its highest-probability component. Its component-membership probability is not the probability that a cause label is correct.

The comparative notebooks test **2–24 clusters/components**. GMM checks diagonal, tied and full covariance, seeds 17 and 41, three initializations, 400 maximum iterations and covariance regularization `1e-5`. Hierarchical selection considers silhouette, minimum size and five 80% subsample stability refits. GMM selection considers convergence, occupied components, minimum hard size, stability and BIC. BIC/AIC compare candidates within a feature space, not across different dimensions.

The table distinguishes label-independent selections from the cut with maximum observed cause AMI. Maximizing AMI uses the labels and is exploratory; it does not validate that cut on an independent dataset.

| Method | Features | Label-independent selected k | Exploratory maximum-AMI k | Maximum observed cause AMI |
| --- | --- | --- | --- | --- |
| Ward | Signal | 2 | 18 | 0.417 |
| Ward | Temporal | 11 | 23 | 0.507 |
| Ward | Combined | 13 | 15 | 0.477 |
| Complete | Signal | 2 | 5 | 0.496 |
| Complete | Temporal | 2 | 10 | 0.620 |
| Complete | Combined | 2 | 13 | 0.537 |
| GMM | Signal | 9 | 23 | 0.441 |
| GMM | Temporal | 13 | 19 | 0.548 |
| GMM | Combined | 9 | 21 | 0.510 |

Complete-linkage temporal selection relaxed stability, and its combined selection is a diagnostic fallback. Consult [model_summary.csv](../../results/comparative_clustering/model_summary.csv) for the selection flags and covariance choices.

**Eight groups/components is the common final comparison point.** It followed exploratory development and is not a preregistered or independently optimized number of causes. The nine corrected country-held-out configurations all use eight; there is no nested country-held-out search over every candidate cut. A different cut can split a useful signature or merge it with other behavior.

### Internal structure and descriptive label agreement at eight groups

| Method | Features | Silhouette | BetaCV | Stability | Cause AMI |
| --- | --- | --- | --- | --- | --- |
| Ward | Signal | 0.329 | 0.328 | 0.596 | 0.384 |
| Ward | Temporal | 0.301 | 0.434 | 0.609 | 0.417 |
| Ward | Combined | 0.213 | 0.541 | 0.522 | 0.409 |
| Complete | Signal | 0.353 | 0.368 | 0.566 | 0.444 |
| Complete | Temporal | 0.289 | 0.503 | 0.430 | 0.571 |
| Complete | Combined | 0.179 | 0.575 | 0.553 | 0.376 |
| GMM | Signal | 0.282 | 0.364 | 0.752 | 0.325 |
| GMM | Temporal | 0.140 | 0.572 | 0.621 | 0.453 |
| GMM | Combined | 0.092 | 0.615 | 0.842 | 0.400 |

Silhouette measures separation in the transformed Euclidean space; higher is better. **BetaCV** is mean within-cluster pair distance divided by mean between-cluster pair distance; lower is better. Stability is mean adjusted Rand agreement after five 80% subsample refits. AMI is chance-adjusted agreement with the 71 confirmed causes. These describe fitted groups, not held-out cause accuracy, and each feature set defines a different geometry.

For signals, complete linkage has the highest observed cause AMI of the three eight-group fits (0.444), Ward has the lower BetaCV (0.328), and GMM has higher subsampling stability (0.752). The metrics answer different questions and do not identify one universally best algorithm.

## Corrected country-held-out cause evaluation

For each of the 30 countries with confirmed labels, every observation from that country is excluded from scaler fitting, clustering and cause mapping. All remaining training observations, including unlabeled ones, contribute to clustering. Training-confirmed labels map groups to provisional causes after fitting. Tied majorities and groups without cause evidence abstain.

Held-out assignment uses minimum incremental SSE for Ward, minimum maximum distance to training members for complete linkage, and posterior component assignment for GMM. GMM covariance is selected using training-only BIC, convergence and size checks. No additional supervised classifier is fitted for this final evaluation.

| Method | Features | Accuracy | Balanced accuracy | Macro F1 | Coverage | Country-weighted accuracy |
| --- | --- | --- | --- | --- | --- | --- |
| Ward | Signal | 11.3% | 8.8% | 9.4% | 83.1% | 20.0% |
| Ward | Temporal | 70.4% | 35.4% | 35.5% | 90.1% | 47.7% |
| Ward | Combined | 16.9% | 12.8% | 11.6% | 42.3% | 26.9% |
| Complete | Signal | 18.3% | 19.0% | 18.4% | 62.0% | 31.9% |
| Complete | Temporal | 73.2% | 41.4% | 44.9% | 85.9% | 46.7% |
| Complete | Combined | 21.1% | 19.2% | 24.0% | 85.9% | 27.6% |
| GMM | Signal | 35.2% | 19.0% | 19.6% | 77.5% | 32.2% |
| GMM | Temporal | 74.6% | 37.5% | 37.6% | 93.0% | 52.9% |
| GMM | Combined | 40.8% | 23.5% | 21.1% | 90.1% | 37.5% |

Accuracy, balanced accuracy and macro F1 use the **71 confirmed observations**. Abstentions count as incorrect for overall accuracy. Balanced accuracy is mean recall across the six causes. Coverage is the fraction of confirmed observations receiving an ordinary cause prediction; country-weighted accuracy gives each labeled country equal weight. This coverage is different from selective-voting coverage across confirmed and unknown observations.

The training-majority baseline has **54.9% accuracy, 16.7% balanced accuracy and 10.0% country-weighted accuracy**. Timing beats that overall baseline here, but its balanced and country-weighted results remain much weaker than its headline accuracy. Neither adding every feature nor increasing dimensionality guarantees better transfer.

![Corrected country-held-out accuracy, balanced accuracy and coverage](../../results/final_clustering_evaluation/figures/heldout_comparison.png)

The full [evaluation](../../results/final_clustering_evaluation/evaluation.csv), [per-cause metrics](../../results/final_clustering_evaluation/per_cause_metrics.csv), [confusion matrices](../../results/final_clustering_evaluation/figures/confusion_matrices.png) and [country-level results](../../results/final_clustering_evaluation/country_specific_performance.csv) retain the denominators and minority-class failures. There are **2,547 prediction rows = nine configurations × 283 observations**. The other 229 cohort observations come from countries without confirmed causes and are not independent cause-scoring examples under this protocol.

### Implementation correction and historical results

Use `results/final_clustering_evaluation/heldout_predictions.csv` and `fold_cache_unique_majority/` for current results. The comparative study's earlier held-outs and the older `fold_cache/` are preserved for reconciliation.

Earlier row-order/alphabetical majority ties could assign an arbitrary cause. Final ordinary mappings abstain on ties. One combined-Ward training group had a 1/1/1 cause tie affecting 21 Syrian tests; the earlier combined-Ward accuracy of 63.4% is superseded by 16.9%. This is an implementation correction, not a deterioration caused by changing the feature dataset.


## Signatures, cluster membership and neighboring cuts

Among confirmed causes, median BGP/AP relative losses are approximately **95.35/96.66% for exams** and **9.74/19.46% for cable cuts**. These cause-level summaries differ from the membership counts of a particular fitted branch. [Feature statistics](../../results/final_clustering_evaluation/signature_feature_statistics.csv) and [all 72 fitted cluster profiles](../../results/final_clustering_evaluation/cluster_characterization.csv) describe the distributions and unknown members.

At eight signal groups, the complete-linkage exam branch has **54 observations: 22 confirmed exams and 32 unknown**. The cable branch has **225: 11 confirmed cable cuts, three other confirmed causes and 211 unknown**. A cause-associated branch is a candidate behavioral signature, not a newly labeled cause class.

Pairwise Jaccard is shared observation membership divided by the union of members; matching cluster IDs across separate fits is not meaningful.

| Signal-only branch comparison | Exams | Cable cut |
| --- | ---: | ---: |
| Ward / complete | 0.931 | 0.662 |
| Ward / GMM | 0.638 | 0.635 |
| Complete / GMM | 0.685 | 0.774 |

All 37 observations in the three-way exam intersection are Syrian: 20 confirmed exams and 17 unknown. Strong membership agreement therefore does not establish geographic generalization. Empty qualifying branches and undefined overlaps are distinguished from observed zero overlap in the saved tables.

Complete-linkage signal branches at the inspected cuts are:

| Cut | Candidate branch | All observations | Confirmed target | Other confirmed | Unknown |
| --- | --- | --- | --- | --- | --- |
| 5 | exams | 146 | 38 | 7 | 101 |
| 5 | cable-cut | 308 | 13 | 4 | 291 |
| 8 | exams | 54 | 22 | 0 | 32 |
| 8 | cable-cut | 225 | 11 | 3 | 211 |
| 14 | exams | 54 | 22 | 0 | 32 |
| 14 | cable-cut | 181 | 8 | 2 | 171 |

The exam branch persists unchanged from eight to fourteen groups while the cable branch splits. Five groups combine more heterogeneous observations. These are descriptive comparisons on the same labeled cohort; they do not select an independently optimal operating cut. [Dendrograms](../../results/final_clustering_evaluation/figures/signature_dendrograms.png), [neighboring cuts](../../results/final_clustering_evaluation/neighboring_cuts.csv) and [exact membership patterns](../../results/final_clustering_evaluation/membership_patterns.csv) support review.

## Selective agreement tests

Selective voting asks whether several algorithms flag the same observation for an exam or cable-cut signature. An algorithm votes only when its assigned training branch has **at least three confirmed target examples** and **at least 70% target purity among confirmed training labels**. Select branches by target count, then purity, then smallest cluster ID. If both target causes pass the voting threshold, abstain on both.

The experiment tests at least one, at least two and all three algorithms, separately for all three feature sets and for descriptive versus held-out analysis: **36 agreement configurations**. Descriptive membership uses the full 512-row cohort. The held-out evaluation uses 283 observations from labeled countries, including 212 unknowns. These are different populations.

Signal-only **country-held-out cable-cut** results:

| Algorithms required | Total flags | Confirmed flags | Unknown flags | Precision on confirmed flags | Recall of 14 confirmed cable cuts |
| --- | ---: | ---: | ---: | --- | --- |
| At least one | 102 | 13 | 89 | 9/13 = 69.2% | 9/14 = 64.3% |
| At least two | 73 | 7 | 66 | 6/7 = 85.7% | 6/14 = 42.9% |
| All three | 25 | 0 | 25 | Undefined | 0/14 = 0% |

Two votes miss eight of the fourteen confirmed cable cuts. Their country-bootstrap precision interval is **50–100%**, reflecting the limited evidence. Three votes leave only unknown cases and do not demonstrate perfect precision. Signal-only exam transfer is weak: one vote finds one of 39 confirmed exams, two votes flag seven unknowns, and three votes flag none.

Two-vote agreement is a promising case-review configuration within this experiment, not an independently validated optimum. Precision among confirmed flags cannot be assigned to the unknown flags. [Selective metrics](../../results/final_clustering_evaluation/selective_metrics.csv), [observation decisions](../../results/final_clustering_evaluation/selective_observation_decisions.csv) and [future-review candidates](../../results/final_clustering_evaluation/unlabeled_candidates_for_future_review.csv) retain every denominator. Candidate tables repeat observations across feature sets/thresholds and are not counts of distinct confirmed incidents.

## Additional tests and what they establish

### Temporal ablation

The hierarchical ablations add one temporal concept at a time to signals at eight groups. Local hour adds its sine/cosine pair. The timing-only values below come from the main nine-configuration evaluation.

| Inputs | Ward held-out accuracy | Complete held-out accuracy |
| --- | --- | --- |
| Signals | 11.3% | 18.3% |
| Signals + duration | 21.1% | 46.5% |
| Signals + local hour | 15.5% | 52.1% |
| Signals + recurrence | 14.1% | 35.2% |
| Signals + all timing | 16.9% | 21.1% |
| Timing only | 70.4% | 73.2% |

For complete linkage, start hour or duration helps more than all temporal additions together. Timing alone remains stronger here. Ward improves less with individual additions. No corresponding full GMM temporal-ablation sweep or independently nested cut search was completed.

### Robustness and interpretation checks

| Test | Finding or interpretation | Saved evidence |
| --- | --- | --- |
| GMM covariance/seed/initialization checks | Diagonal, tied and full covariance are explored. Component confidence and convergence are retained; high membership probability does not validate cause confidence. | [Initializations](../../results/comparative_clustering/gmm_initializations.csv), [failures](../../results/comparative_clustering/gmm_failures.json) |
| Five 80% subsample refits | Membership stability varies by method/feature space; the metric concerns partitions, not cause accuracy. | [Model summary](../../results/comparative_clustering/model_summary.csv) |
| Country-removal refits | Removing countries changes fitted memberships and associations. These refits differ from simply rescoring stored held-out predictions. | [Refit summary](../../results/comparative_clustering/refit_summary.csv), [country removals](../../results/comparative_clustering/country_removal_refits.csv) |
| Geographic, timezone and overlap sensitivity | Removing Iran/Iraq/Syria, ambiguous-zone rows or overlap candidates changes associations. The main cohort retains 25 overlap candidates, eight repeated model vectors and 12 timezone flags. | [Sensitivity](../../results/comparative_clustering/geographic_and_overlap_sensitivity.csv) |
| Global versus within-country label permutations | Global association does not remove geography confounding: no labeled country contains multiple confirmed cause categories, so within-country permutations are uninformative. | [Permutations](../../results/comparative_clustering/cause_permutations.csv) |
| Temporal block weighting | Changing relative temporal weight changes the combined geometry; it is an exploratory sensitivity, not independently validated tuning. | [Weight sensitivity](../../results/comparative_clustering/temporal_weight_sensitivity.csv) |
| Country bootstrap intervals | Final paired accuracy intervals resample countries 500 times; selective precision intervals use 300 resamples. They use stored predictions and omit refitting/selection uncertainty. | [Feature differences](../../results/final_clustering_evaluation/feature_performance_differences.csv), [selective metrics](../../results/final_clustering_evaluation/selective_metrics.csv) |
| Country exclusions on held-out predictions | Removing Syrian/Iraqi observations from scoring tests concentration effects without refitting those folds. | [Held-out exclusion sensitivity](../../results/final_clustering_evaluation/heldout_country_exclusion_sensitivity.csv) |
| GMM probability thresholds | Keeping only signal predictions with membership probability ≥0.95 retains 52 confirmed observations but lowers cause accuracy to 21.2%, versus 35.2% across all 71. | [Confidence sensitivity](../../results/final_clustering_evaluation/gmm_confidence_sensitivity.csv) |
| Coarser cause categories | Exams, cable cut and other are also summarized. The six-category target remains primary; grouping does not create new confirmation labels. | [Three-category metrics](../../results/final_clustering_evaluation/grouped_three_category_metrics.csv) |
| Signal-trace support | Final onset-aligned curves use complete native ten-minute bins and baseline coverage checks. Per-bin support differs from event-feature availability, including 13 cable-cut AP traces versus 14 cause-level feature observations. | [Trace coverage](../../results/final_clustering_evaluation/trace_baseline_coverage.csv), [aggregate traces](../../results/final_clustering_evaluation/aggregate_traces.csv) |
| Earlier feature-boundary sensitivity | The retained historical audit shifts each start/end by one native sample. AP run length commonly changes by ten minutes; overlap and coverage can change near boundaries. This supports sensitivity review rather than treating every available feature as equally stable. | [Reliability summary](../../results/supplementary/feature_reliability/summary.csv), [ratio outliers](../../results/supplementary/feature_reliability/ratio-outliers.csv) |

The earlier reliability tables are preserved historical outputs, not a newly executed shift experiment. Their original script is retained under `tools/feature_engineering/recovered/`; the present recovery independently rebuilt nominal feature values, while the unit suite checks feature rules on hand-calculated examples.

## Data and result verification

The retained workflow includes documentation, canonical metadata, raw API caches, UTC backfill, the feature builder, labels/timing, executed notebooks and saved modeling results. The offline feature rebuild reproduces all 4,915 rows without differences. The broader checks cover 15,777 bulk/UTC request payloads and metadata, 213 saved models, 345 stored partitions/cuts and 15 corrected prediction-cache tables.

Use the feature export for exact model inputs and the final trace plots with their support tables for interpretation. The comparative representative plots use a 24-hour AP baseline, while the engineered AP features and final trace plots use seven days. Trace extraction uses the original bulk cache, and feature engineering additionally uses documented-UTC backfill.

No labeled country contains more than one confirmed cause category. Exams are concentrated in Syria and Iraq, and most observations have unknown causes. Duration and recurrence use hindsight, and cut/branch choices followed exploratory development. Interpret cluster associations and candidate flags within that retrospective setting.

## Reproduce and inspect

### Environment and offline verification

The recorded research environment is Python 3.13.5 with the core package versions in [requirements.txt](../../requirements.txt). With a suitable existing environment, run the last two commands directly. For a new Windows environment:

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -B scripts/verify_project.py
.venv\Scripts\python -B -m unittest discover -s tests
```

Verification checks stored results and input/code hashes without API requests or model fitting. The unit suite has **88 tests**; the saved-research validator has **141 checks**. All 14 main modeling notebooks are executed without stored cell errors. Verification reports go to ignored `artifacts/validation/`, preserving original research outputs. On macOS/Linux use `.venv/bin/python`.

### Offline feature rebuild

```powershell
python -B tools/build_outage_features.py
```

This independently reconstructs the 4,915-row source cohort from documentation, canonical metadata and duplicate groups, verifies documented UTC bounds, and recalculates signal features from SHA-256-checked bulk/backfill/IBR caches. Published feature values are used only for comparison. Outputs go to ignored `artifacts/feature_rebuild/`; frozen inputs and model results are not overwritten.

The saved [verification](../../data/processed/feature_provenance/validation/verification.json) records **63,895 feature cells and 206,430 total cells across 42 columns**, zero differences and an identical CSV SHA-256. [Column comparison](../../data/processed/feature_provenance/validation/column_comparison.csv) retains missingness/value checks, and the [input hashes](../../data/processed/feature_provenance/validation/input_hashes.json) fingerprint the exact builder and consumed inputs. Twelve hand-calculated tests cover the mathematical rules; another test protects frozen output paths.

### Deliberate notebook reproduction

```powershell
python -B notebooks/comparative_clustering/reproduce.py
python -B notebooks/final_clustering_evaluation/reproduce.py
```

Run these in order only when regeneration is intended. They execute notebooks and overwrite their generated study outputs. They include substantial model fitting; the final series reuses corrected fold prediction caches when available. A cached rerun is not a fresh refit of every held-out model. Preserve current outputs first, and use isolated output/cache copies for changed protocols or genuinely fresh fits. See [reproducibility](../../docs/REPRODUCIBILITY.md) for seeds, versions and execution details.

The notebook index retains seven comparative notebooks and seven final-evaluation notebooks, each numbered 00–06, plus the [API walkthrough](../../notebooks/pipeline/IODA-API-walkthrough.ipynb). Its request cells contact the live API when executed. Historical collection helpers in `tools/feature_engineering/recovered/` preserve their original workspace layout and can issue requests; they are provenance references, not the maintained offline entry point.

## Earlier complementary work

The [supplementary results](../../results/README.md#supplementary-results) retain earlier Ward/protocol comparisons, binary shutdown prediction and 2018–2021 timing transfer. They use different targets and populations. For example, the earlier country random forest used 126 binary-labeled observations and eleven signal-shape features, with signal/timing/combined AUCs of 0.620/0.901/0.824. These AUCs are not directly comparable to the final six-cause accuracies or its 71-observation scoring subset.

## Repository layout

```text
data/raw/                           original documentation, reference data and API caches
data/processed/                     metadata, collection ledgers, feature and label exports
data/processed/feature_provenance/   recovered inputs and full feature-rebuild evidence
tools/                              preparation, collection and offline feature builder
tools/feature_engineering/recovered/ original scripts retained as provenance
src/                                shared IODA API client
scripts/01..04                      supporting events/KIO processing and labels/timing
scripts/05_cluster.py, 09_*.py       frozen source references required by research manifests
scripts/supplementary/              earlier binary shutdown and era-transfer implementations
scripts/verify_project.py           offline saved-artifact verification
notebooks/pipeline/                 API-request walkthrough
notebooks/comparative_clustering/    three methods × three feature sets, cuts and robustness
notebooks/final_clustering_evaluation/ corrected country holdouts and agreement tests
results/comparative_clustering/     saved full-cohort models, assignments, metrics and figures
results/final_clustering_evaluation/ corrected predictions, cache tables, metrics and figures
results/supplementary/              complementary studies and historical reliability results
results/final_presentation.pptx     final user-supplied deck
docs/project-guide/                 project overview and this detailed research guide
docs/                               pipeline, modeling and reproduction references
tests/                              collection, metadata, labels and feature-rule regression tests
artifacts/                          ignored outputs of new local verification/rebuild runs
```

The original data and both principal result directories retain their established paths. Main notebooks and scientific helper modules remain frozen so original model manifests continue to verify. Preserve Namibia's literal country code `NA` when reading CSVs. Raw reference notebooks under `data/raw/` are third-party source material, not current pipeline notebooks.
