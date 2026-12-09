# Corrected final evaluation and agreement tests

This series builds on the comparative study's fixed 512-observation cohort, preserving its inputs, models and provenance. It is authoritative for current country-held-out cause results. All seven notebooks, helper modules and saved results remain unchanged during repository organization.

| Notebook | Purpose |
| --- | --- |
| [00](00_implementation_audit_and_data_verification.ipynb) | Audit inputs, implementation and original predictions |
| [01](01_complete_heldout_model_evaluation.ipynb) | All nine fixed-eight configurations with country holdouts, six-cause metrics, majority baseline and abstention |
| [02](02_temporal_feature_ablation.ipynb) | Individual duration, local-hour and recurrence additions |
| [03](03_outage_signature_characterization.ipynb) | Confirmed-cause and branch distributions plus cached representative/aggregate traces |
| [04](04_cross_algorithm_membership_analysis.ipynb) | Exact intersections/unions, Jaccard and neighboring complete-linkage cuts |
| [05](05_selective_cause_inference.ipynb) | Descriptive and held-out cause voting across all three agreement thresholds |
| [06](06_final_results_and_research_conclusions.ipynb) | Consolidated interpretation and limits |

Scientific functions remain in `final_study.py`. `supplementary.py` records all-cluster profiles, country performance, per-observation voting decisions and the legacy GMM replay diagnostic. `write_summary.py` regenerates the comprehensive report and provenance. [The report](../../results/final_clustering_evaluation/FINAL_CLUSTERING_EVALUATION_SUMMARY.md) and [results index](../../results/README.md) identify the saved outputs.

## Protocol

The same 512 country observations and eight clusters/components support all nine comparisons. That fixed-eight point and branch-selection rules followed exploratory development; they are not independently preregistered external choices. Every observation in the omitted country is excluded from scaler/model/mapping fitting. GMM covariance selection uses training data only. Labels interpret training groups after clustering.

Ordinary mappings abstain on absent or tied training cause majorities. The current cache is `results/final_clustering_evaluation/fold_cache_unique_majority/`. The older `fold_cache/` preserves alphabetical-majority outputs for the correction audit. Do not mix them.

Selective voting requires at least three confirmed training examples of the target cause and 70% purity among confirmed labels; select by target count, purity, then smallest cluster ID. At least one/two/three method votes are evaluated, with conflicting target suggestions abstaining. Unknown candidates are not relabeled. The two-vote cable-cut configuration is promising within this experiment, not an independently selected optimum.

Cause accuracy uses 71 confirmed observations in 30 countries. Held-out selective coverage uses 283 observations in those labeled countries, including 212 unknowns. The full cohort has 80 countries and 441 unknown causes. Macro metrics include six true cause classes; abstention is a prediction, not a seventh cause. Candidate tables are long-form and can repeat an event across configurations/thresholds.

## Verification and deliberate reruns

For routine offline verification from the repository root, run `python scripts/verify_project.py`. It calls the existing saved-artifact validator while writing its validation report outside the frozen result directory. It does not fit models or recollect measurements.

To deliberately regenerate this series after completing the comparative series:

```powershell
python -B notebooks/final_clustering_evaluation/reproduce.py
```

This executes and rewrites notebooks/output artifacts, uses existing fold caches when applicable, and regenerates the summary and manifests. Preserve the current outputs first. `--start N` requires valid earlier outputs. A changed input/protocol needs a separately versioned output/cache, not silent reuse.

Country and cause are geographically associated, features are retrospective, and unknown candidates remain unlabeled. The [detailed research guide](../../docs/project-guide/DETAILED_RESEARCH_GUIDE.md) explains the results and additional tests. [Reproducibility](../../docs/REPRODUCIBILITY.md#offline-feature-rebuild) documents the recovered upstream feature scripts/IBR inputs and verified full feature rebuild.
