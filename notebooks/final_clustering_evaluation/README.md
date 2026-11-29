# Final clustering evaluation

This series extends the completed comparative study on its fixed 512-observation country cohort. It preserves source datasets, earlier notebooks, labels and results.

## Execution

Run notebooks 00 through 06 in order. From the repository root:

    python -B notebooks/final_clustering_evaluation/reproduce.py

Dependencies match the comparative study: Python, numpy, pandas, scipy, scikit-learn, matplotlib, pytz, joblib, threadpoolctl, nbformat, nbclient and a Python Jupyter kernel. Actual versions and input hashes are copied into the new manifest. No packages are installed by the notebooks.

- 00 verifies the implementation, inputs and original results.
- 01 evaluates all nine fixed-eight configurations under country holdouts and reports six-cause metrics, abstentions and majority baselines.
- 02 tests duration, start hour and recurrence additions individually.
- 03 characterizes confirmed targets, entire branches and comparison observations, with cached representative and aggregate traces.
- 04 computes actual membership intersections, unions and Jaccard, including complete-linkage cuts 5, 8 and 14.
- 05 evaluates descriptive and held-out selective agreement at all three vote thresholds.
- 06 consolidates the findings. The runner generates the comprehensive report afterward.

Shared functions live in final_study.py. Results go to results/final_clustering_evaluation/. Read FINAL_CLUSTERING_EVALUATION_SUMMARY.md first.

supplementary.py creates all-cluster summaries, geographic counts, observation-level selective decisions, country sensitivity checks and a diagnostic replay of a legacy GMM fold. write_summary.py consolidates the actual executed outputs. Final fold outputs are cached in fold_cache_unique_majority/. To force all models to refit, move that cache directory aside before running; caches are valid for the manifest's fixed inputs and protocol only.

## Evaluation decisions

Eight clusters/components is fixed before outcomes. All scaler/model/mapping fits exclude the held-out country. GMM covariance selection uses training-only convergence, hard component size and BIC. Ward assigns by incremental SSE, complete linkage by maximum member distance, and GMM by posterior.

Final majority mappings abstain on tied cause counts or absent training causes. Earlier alphabetical results are retained in fold_cache/ for audit. Current results use fold_cache_unique_majority/. This change addresses a substantial sensitivity to arbitrary label order.

Selective branches require at least three training-confirmed target cases and 70% purity among confirmed members. Choose greatest matching count, then purity, then smallest cluster ID. If two target causes meet an ensemble threshold, abstain. These rules are prespecified for this exploratory run and are not optimized on test accuracy.

Macro metrics include all six real causes. Abstain is a prediction column, not a seventh true cause. Unknowns remain unknown. Coverage denominators are explicit. Country-day groups are only proxies for independent incidents.

Recurrence and duration make all timing experiments retrospective. Component probabilities are not cause probabilities. Historical verification of unknown candidates is deferred.

## Recovery notes

An initial trace aggregation failed when a NumPy array was used as a Boolean. It was corrected to test array length, then rerun. A later audit identified arbitrary cause-majority ties, prompting the conservative abstention rule and a full rerun of the final evaluation. Neither correction overwrote prior experiments.

A figure-generation variable shadowed the branch table; distinct variable names corrected it and the notebook was rerun. The old saved Iraq signal-GMM holdout predictions do not fully reproduce under the current legacy code/environment, even before changing the tie rule. The diagnostic replay is saved separately, and all final held-out metrics use newly executed predictions. The precise historical run-state difference remains unresolved. Windows Jupyter selector-thread and unavailable WMIC CPU-discovery messages are nonfatal; the final notebook execution audit checks zero cell errors.

The fixed cohort contains 512 observations in 80 countries, 71 confirmed named causes in 30 countries, and 441 unknown causes. Namibia's NA code is a country value, not missing data. Held-out cause assignment evaluates all 71 confirmed observations; selective coverage uses 283 observations (confirmed and unknown) in those 30 labeled countries. Candidate rows are long-form and repeat events across configurations/thresholds. No source labels are changed and no new historical validation is performed.
