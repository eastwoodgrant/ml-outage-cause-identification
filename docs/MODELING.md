# Final clustering methods and findings

The primary goal is to discover recurring outage signatures and evaluate their association with documented causes. Labels interpret or evaluate fitted groups; they are not clustering inputs. All principal configurations are retrospective.

## Cohort and feature sets

The frozen [cohort](../results/comparative_clustering/cohort.csv) contains **512 country-level observations from 80 countries**, selected from 632 country records with complete finite signal and temporal inputs. Its 71 confirmed named causes come from 30 countries: 39 exams, 14 cable cuts, 9 generic technical, 4 government ordered, 3 maintenance and 2 power outages. The other 441 remain unknown.

| Feature set | Dimensions | Inputs |
| --- | ---: | --- |
| Signal | 7 | Typical relative BGP/AP drops, deepest sustained BGP/AP drops, longest depressed BGP/AP runs, BGP–AP overlap |
| Temporal | 4 | Sine and cosine of local start hour, 24-hour recurrence indicator, log documented duration |
| Combined | 11 | The seven signal and four temporal inputs |

Signal run lengths use `log1p(minutes)`; documented duration uses `log1p(hours)`. Local hour uses sine/cosine of the integer hour. Recurrence denotes a same-entity onset within 24±1 hours before or after the event and remains binary. Signed drops remain signed. Continuous inputs are standardized, with the scaler fitted on training observations only during holdouts. Recovery, persistence, IBR, GTR and Mozilla are not principal inputs.

## Notebook studies

1. [Comparative clustering](../notebooks/comparative_clustering/README.md) fits Ward, complete linkage and GMM across signal, temporal and combined features. It retains cuts/components 2–24, covariance/initialization checks, internal metrics, fixed-eight comparisons, interpretation and robustness results.
2. [Final evaluation](../notebooks/final_clustering_evaluation/README.md) audits implementation, corrects cause-mapping ties, evaluates country transfer, tests temporal ablations, characterizes signatures and compares selective agreement thresholds.

Eight clusters/components is a common comparison point reached through exploratory development. It is not an independently validated number of outage causes or a preregistered external choice. Ward minimizes the increase in within-group variation; complete linkage uses the maximum distance between group members; GMM estimates Gaussian-component memberships. GMM membership probabilities are not cause probabilities.

## Descriptive signal signatures

At the eight-group signal comparison:

| Method | Silhouette | Subsampling stability | Confirmed-cause AMI |
| --- | ---: | ---: | ---: |
| Ward | 0.329 | 0.596 | 0.384 |
| Complete | 0.353 | 0.566 | 0.444 |
| GMM | 0.282 | 0.752 | 0.325 |

Silhouette describes within-versus-between-group separation. Stability measures agreement after subsampling/refitting. AMI is chance-adjusted descriptive agreement with documented causes. None is held-out cause accuracy. Complete linkage offers an interpretable illustrative hierarchy and stronger observed descriptive agreement here; GMM is more stable here. Neither is universally superior.

The complete-linkage exam candidate contains 54 observations (22 confirmed exams, 32 unknown). Its cable candidate contains 225 (11 cable cuts, 3 other confirmed causes, 211 unknown). Among confirmed causes, median BGP/AP relative drops are 95.35/96.66% for exams and 9.74/19.46% for cable cuts. These are group-level associations with substantial geographic variation.

Jaccard compares shared observation membership with the union of members:

| Signal-only comparison | Exams | Cable cuts |
| --- | ---: | ---: |
| Ward / complete | 0.931 | 0.662 |
| Ward / GMM | 0.638 | 0.635 |
| Complete / GMM | 0.685 | 0.774 |

All 37 observations shared by the three exam branches come from Syria. Algorithmic agreement therefore does not independently validate causes or establish geographic generalization. Missing qualifying branches are different from an observed zero overlap.

## Corrected country-held-out evaluation

Every observation from one country is excluded from preprocessing, clustering and cluster-to-cause mapping. Training labels establish provisional mappings after unsupervised fitting. Held-out observations are assigned to training groups using incremental SSE for Ward, maximum member distance for complete linkage and component membership for GMM. GMM covariance selection uses training data only.

Final ordinary cause mappings **abstain on tied training majorities or absent cause evidence**. The earlier alphabetical tie decisions remain in the historical cache for audit. Current outputs use `fold_cache_unique_majority/`; do not substitute `fold_cache/` or the comparative study's earlier held-out predictions.

| Method | Signal accuracy | Temporal accuracy | Combined accuracy |
| --- | ---: | ---: | ---: |
| Ward | 11.3% | 70.4% | 16.9% |
| Complete | 18.3% | 73.2% | 21.1% |
| GMM | 35.2% | 74.6% | 40.8% |

The training-majority baseline is 54.9%. Accuracy uses 71 confirmed observations, with abstentions counted as errors. The prediction tables also retain unknown observations from those 30 labeled countries: 283 observations per configuration. The remaining 229 observations are in countries without confirmed cause labels and are not independently evaluated cause examples under this protocol.

| Temporal method | Overall | Equal cause weight | Equal country weight |
| --- | ---: | ---: | ---: |
| Ward | 70.4% | 35.4% | 47.7% |
| Complete | 73.2% | 41.4% | 46.7% |
| GMM | 74.6% | 37.5% | 52.9% |

Timing is stronger for retrospective assignment in these configurations, but minority-cause and country-balanced performance qualify the overall result. Signal behavior and temporal context are complementary scientific descriptions; these tests do not show that network measurements inherently reduce predictive utility.

The complete-linkage ablation yielded 18.3% for signals alone, 46.5% with documented duration, 52.1% with local start hour, 35.2% with recurrence, 21.1% with all temporal additions, and 73.2% for timing alone. Individual additions can help without the full combination being best. These comparisons are exploratory.

## Selective agreement tests

An algorithm votes only when an assigned training branch has **at least three confirmed target examples** and **at least 70% target purity among confirmed labels**. Branch selection uses target count, then purity, then smallest cluster ID. Compare at least one, at least two and all three algorithm votes. Conflicting qualifying target suggestions abstain. This is distinct from ordinary majority cause assignment.

Signal-only country-held-out cable-cut results:

| Votes required | Precision on confirmed flags | Recall of 14 confirmed cable cuts | Total flags | Unknown flags |
| --- | ---: | ---: | ---: | ---: |
| At least one | 9/13 = 69.2% | 9/14 = 64.3% | 102 | 89 |
| At least two | 6/7 = 85.7% | 6/14 = 42.9% | 73 | 66 |
| All three | Undefined: no confirmed flags | 0/14 = 0% | 25 | 25 |

The two-vote flags contain 6 cable cuts, 1 other confirmed cause and 66 unknowns; eight confirmed cable cuts were missed. The country-bootstrap precision interval is 50–100%. Precision cannot be extrapolated to unknown flags. Two votes is a promising evaluated configuration, not an independently optimized operating point. Long-form candidate/decision tables repeat observations across configurations and thresholds; row counts are not distinct newly confirmed causes.

## Interpretation and complementary work

No labeled country contains more than one confirmed cause category. Exams are concentrated in Syria and Iraq. Cause and geography cannot be fully separated. Separate documented observations can describe related incidents. Both signal and temporal features require event behavior over time, and duration/forward recurrence add further hindsight. Unknown candidates have not received independent historical verification. Reliable general-purpose attribution was not established.

Earlier binary shutdown and cross-era timing work remains in [supplementary results](../results/README.md#supplementary-results). The earlier country random forest used 126 known binary labels (95 positive/31 negative), eleven signal-shape features and AUC, not the final seven features or six-cause accuracy. Its signal/timing/combined AUCs of .620/.901/.824 are complementary evidence with different cohorts and metrics.

The [detailed research guide](project-guide/DETAILED_RESEARCH_GUIDE.md) explains different cuts, temporal ablations, minority-cause/coverage metrics, signal-trace conventions and the full modeling workflow. The [project guide folder](project-guide/) groups the supporting overview documents.

For future work, freeze rules before independent evaluation, investigate candidate and comparison observations blind to model suggestions, obtain multiple causes within countries, establish independent incident groups and test an external cohort.

## Authoritative artifacts

- [Corrected evaluation and full report](../results/final_clustering_evaluation/FINAL_CLUSTERING_EVALUATION_SUMMARY.md)
- [Nine-configuration metrics](../results/final_clustering_evaluation/evaluation.csv)
- [Held-out observation predictions](../results/final_clustering_evaluation/heldout_predictions.csv)
- [Selective metrics](../results/final_clustering_evaluation/selective_metrics.csv) and [observation decisions](../results/final_clustering_evaluation/selective_observation_decisions.csv)
- [Membership overlap](../results/final_clustering_evaluation/membership_overlap.csv) and [exact membership patterns](../results/final_clustering_evaluation/membership_patterns.csv)
- [Feature statistics](../results/final_clustering_evaluation/signature_feature_statistics.csv), [temporal ablation](../results/final_clustering_evaluation/temporal_ablation.csv) and [implementation audit](../results/final_clustering_evaluation/implementation_audit.csv)
