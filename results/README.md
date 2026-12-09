# Results index

## Principal descriptive study

[Comparative clustering report](comparative_clustering/COMPARATIVE_CLUSTERING_SUMMARY.md) covers the common 512-row cohort, three algorithms, three feature sets, cut/component/covariance candidates and robustness tests.

| Artifact | Purpose |
| --- | --- |
| [cohort.csv](comparative_clustering/cohort.csv) | Shared finite 512-observation country input |
| [model_summary.csv](comparative_clustering/model_summary.csv), [all_scores.csv](comparative_clustering/all_scores.csv) | Selected/fixed-eight views and full candidate metrics |
| [all_assignments.csv](comparative_clustering/all_assignments.csv) | Candidate memberships |
| `comparative_clustering/models/` | Saved hierarchies, mixture models, scales and probabilities |
| `comparative_clustering/figures/` | Model-specific plots and comparative figures |
| [manifest.json](comparative_clustering/manifest.json) | Original input/code hashes, versions and parameters |

Earlier comparative held-out predictions are preserved for reconciliation. The next section is authoritative for corrected cause evaluation.

## Corrected cause and agreement evaluation

[Final report](final_clustering_evaluation/FINAL_CLUSTERING_EVALUATION_SUMMARY.md) consolidates the corrected protocol and findings.

| Artifact | Purpose |
| --- | --- |
| [evaluation.csv](final_clustering_evaluation/evaluation.csv), [per_cause_metrics.csv](final_clustering_evaluation/per_cause_metrics.csv) | Nine configurations and cause-specific performance |
| [heldout_predictions.csv](final_clustering_evaluation/heldout_predictions.csv) | Per-observation country-held-out predictions |
| [temporal_ablation.csv](final_clustering_evaluation/temporal_ablation.csv) | Individual temporal additions |
| [membership_overlap.csv](final_clustering_evaluation/membership_overlap.csv), [membership_patterns.csv](final_clustering_evaluation/membership_patterns.csv) | Exact shared memberships |
| [selective_metrics.csv](final_clustering_evaluation/selective_metrics.csv), [selective_observation_decisions.csv](final_clustering_evaluation/selective_observation_decisions.csv) | Vote-threshold performance and observation-level decisions |
| [signature_feature_statistics.csv](final_clustering_evaluation/signature_feature_statistics.csv), [aggregate_traces.csv](final_clustering_evaluation/aggregate_traces.csv) | Event-feature statistics and onset-aligned trace summaries with distinct supports |
| [implementation_audit.csv](final_clustering_evaluation/implementation_audit.csv), [legacy GMM replay](final_clustering_evaluation/legacy_gmm_IQ_fold_replay.csv) | Implementation audit and prediction reconciliation |
| `final_clustering_evaluation/fold_cache_unique_majority/` | Current corrected folds |
| `final_clustering_evaluation/fold_cache/` | Superseded alphabetical-majority folds retained only for audit |
| `final_clustering_evaluation/figures/` | Final interpretation, evaluation and agreement plots |
| [manifest.json](final_clustering_evaluation/manifest.json) | Original final code/notebook/input fingerprints |

The original result files and both caches are frozen. New verification reports go to ignored `artifacts/validation/`; `verification_checks.csv` here remains the historical research execution record.

## Supplementary results

Earlier contributions remain separately identified because their populations, feature sets and targets differ from the principal study:

- [Earlier Ward clustering](supplementary/clustering_report.md): eleven-feature shape and extended timing comparisons across mixed/country scopes.
- [Earlier supervised binary shutdown comparison](supplementary/supervised_report.md): separate binary target and ROC AUC, not six-cause accuracy.
- [Historical timing/era transfer](supplementary/timing_baseline_report.md): metadata-based 2018–2021 training and later transfer.
- [Shared-protocol scope comparison](supplementary/protocol_comparison.md): earlier Ward/complete comparison, not the final 512-row experiment.

The [historical feature-reliability summary](supplementary/feature_reliability/summary.csv) and [ratio outliers](supplementary/feature_reliability/ratio-outliers.csv) are also retained. They report boundary-shift sensitivity on the broader feature export, not new model fits. Supporting report figures and trace-selection data are grouped under `supplementary/`. Original scripts 05 and 09 remain at their fingerprinted paths for provenance. Optional binary/era reproduction code is in `scripts/supplementary/`. Earlier slide/demo figures and superseded notebook experiments are recoverable from the cleanup snapshot instead of appearing as active results.

## Presentation

[final_presentation.pptx](final_presentation.pptx) is the final user-supplied 32-slide deck. It is preserved without rebuilding or editing it. Prior automated drafts, their PDFs and builder-specific QA records are historical snapshot material, not a current source-to-deck pipeline. Use the scientific CSVs and [modeling guide](../docs/MODELING.md) when checking claims.
