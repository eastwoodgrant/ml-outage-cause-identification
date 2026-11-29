# Comparative unsupervised outage clustering

Run the notebooks in order, 00 through 06. Each algorithm notebook evaluates signal-only, temporal-only and combined inputs on the same eligible country observations. Outputs go to results/comparative_clustering/. Original datasets and experiments are preserved.

## Execution

From the repository root, run:

    python -B notebooks/comparative_clustering/reproduce.py

Resume from a later stage using --start followed by its number, after confirming the earlier outputs exist and match the current inputs. The runner stops on errors and saves the failed notebook output for diagnosis. It regenerates the summary after successful execution.

Dependencies are Python, numpy, pandas, scipy, scikit-learn, matplotlib, pytz, joblib, threadpoolctl, nbformat, nbclient and an available Python Jupyter kernel. Actual versions, seeds and input hashes are recorded in the results manifest. No additional installation was performed for this execution.

## Notebooks

- 00 verifies source features and labels, recomputes timing with existing functions, exports the shared cohort and audits distributions.
- 01 fits Ward trees and evaluates cuts 2–24.
- 02 fits complete-linkage trees on identical matrices and cuts.
- 03 fits GMM diagonal, tied and full covariance candidates for 2–24 components using two seeds and three initializations each.
- 04 compares all models, selects label-independent configurations, records fixed-eight views and runs a limited temporal weighting sensitivity check.
- 05 characterizes branches, compares actual memberships, plots PCA/profiles, cause composition, cached traces and GMM uncertainty.
- 06 performs country-bootstrap intervals, country-removal refits, held-out country assignment and geographic/timezone/overlap sensitivity checks.

## Inputs and provenance

The source tables are data/processed/IODA-outage-features.csv and observations_labeled.csv. The older IODA-seven-signal-timing-model.csv is hashed for reconciliation. Existing functions in scripts/04_label_observations.py compute timezone and recurrence. Literal ISO code NA is preserved as Namibia. Raw signals for representative traces come from the committed bulk cache and request ledger.

The shared cohort requires finite computed signal and temporal inputs. Each model starts from the same rows. Durations are transformed once, signed drops are retained, continuous columns are standardized, and recurrence stays binary. All fitting and preprocessing in subsampling/held-out checks excludes the omitted rows.

## Reading the results

Read results/comparative_clustering/COMPARATIVE_CLUSTERING_SUMMARY.md first. Candidate metrics are in all_scores.csv, selected and fixed-eight configurations in model_summary.csv, and every candidate membership in all_assignments.csv. Models, probabilities, profiles, compositions, robustness tables and figures are retained for audit.

Specific confirmed causes are the primary validation target. Strict shutdown labels are supplementary. Neither target enters clustering. Maximum cause-AMI configurations are exploratory. GMM probabilities describe mixture membership. They are not cause probabilities.

Countries can have only one confirmed category, and independent incident IDs are unavailable. Country-day counts are proxies. Timing is retrospective because documented duration and recurrence can use subsequent events. These limitations prevent causal attribution from cluster membership alone.
