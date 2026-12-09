# Reproduction, verification and maintenance

## What is frozen

The cleanup starts from commit `2dcc0bdf400a80a0d7c6bcd9907ee5747e59c8ed`. All raw inputs and API payloads, processing ledgers, feature/label CSVs, main fitted models, assignments, fold caches, predictions and numerical result tables are preserved. The 14 principal executed notebooks and their scientific helper modules retain their original bytes and locations.

The main studies remain in `notebooks/comparative_clustering/` and `notebooks/final_clustering_evaluation/`; their result directories keep the corresponding established names. This preserves relative-path logic and original provenance checks.

`scripts/04_label_observations.py`, `scripts/05_cluster.py` and `scripts/09_compare_protocols.py` are fingerprinted by the research manifests. They intentionally remain at their original paths without edits. Historical docstrings in frozen source modules may refer to superseded notes or standalone notebooks; those references are recoverable through the cleanup record. The latter two are historical source references, not the primary modeling entry points. The current main experiment is the notebook workflow described in [modeling](MODELING.md).

## File integrity across checkouts

The repository uses `.gitattributes` to preserve the exact bytes of checksum-covered inputs, Python sources, notebooks and results. This keeps verification consistent across Windows, macOS and Linux. Ordinary cache metadata remains parsed JSON; individually fingerprinted recovered metadata also retains its exact bytes. Keep the recorded line endings when editing frozen scientific artifacts.

## Environment

The comparative manifest records Python **3.13.5**, NumPy 2.1.3, pandas 2.3.1, SciPy 1.15.3, scikit-learn 1.6.1, Matplotlib 3.10.0, nbformat 5.10.4, nbclient 0.10.2 and pytz 2024.1. [Requirements](../requirements.txt) uses those recorded core versions and the helper/kernel versions verified in the cleanup environment. It is not a complete operating-system/BLAS lockfile or a guarantee of identical stochastic fitting on every machine.

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m ipykernel install --user --name ioda-research
```

Select that environment/kernel when opening the notebooks. Installing a kernel is an optional local setup step, not something the cleanup performs. No packages are installed by the project scripts. On macOS/Linux use `.venv/bin/python` instead of `.venv\Scripts\python`.

## Default: verify saved results

```powershell
python scripts/verify_project.py
python -B -m unittest discover -s tests
```

`verify_project.py` makes no API requests and fits no models. It:

- Runs the existing final saved-artifact checks, redirecting their report to ignored `artifacts/validation/` rather than rewriting `results/`.
- Checks manifest input/code hashes, the finite shared cohort, nine-configuration accounting, cause/coverage denominators, vote decisions, exact membership overlaps and all executed modeling notebooks.
- Validates active local Markdown links, retained Python syntax and the final PowerPoint package.
- Verifies the recovered feature-input hashes and saved zero-difference rebuild evidence without recomputing features.

The unit suite covers response/null/zero distinctions, caching, entity/time resolution, checkpoint recovery, deduplication comparisons, labels, timing and supplementary-source schemas. Requests are mocked or cached within the tests; the suite is not a new coverage experiment.

## Offline feature rebuild

```powershell
python -B tools/build_outage_features.py
```

This standard-library command performs no network requests or model fitting. It independently reconstructs the original observation cohort from documentation, canonical metadata and duplicate groups; verifies the documented UTC entity/windows against the recovered audit; reads SHA-256-checked bulk, UTC-backfill and targeted IBR payloads; and recalculates the six features per BGP/AP signal plus overlap. It does not read the published feature values to calculate new values. The existing CSV is used only for the final comparison.

Outputs go to ignored `artifacts/feature_rebuild/`: `IODA-outage-features-rebuilt.csv`, `column_comparison.csv`, `differences.csv`, `input_hashes.json` and `verification.json`. `--repo` and `--output-dir` select locations; output under frozen data/results/code directories is rejected. The frozen CSV is never overwritten. A mismatch exits with an error after writing the comparison evidence.

The verified run reconstructed **4,915 observations** and compared **63,895 engineered feature cells** plus identity, UTC, review flags, coverage, statuses and IBR counts: **206,430 cells across 42 columns**, with zero differences at the published six-decimal precision. The generated CSV is also byte-identical to the published CSV. [Verification](../data/processed/feature_provenance/validation/verification.json) and [column comparison](../data/processed/feature_provenance/validation/column_comparison.csv) retain the evidence. The [input hash manifest](../data/processed/feature_provenance/validation/input_hashes.json) fingerprints the builder and consumed raw sources. The unit suite now has 88 tests, including 12 hand-calculated feature-rule cases and a rebuild output-protection check.

Recovered inputs are cataloged in [recovery_manifest.json](../data/processed/feature_provenance/recovery_manifest.json):

- `tools/feature_engineering/recovered/` preserves both original scripts byte-for-byte as provenance references. Their historical positional-argument workflow is superseded by the import-safe entry point above.
- `data/processed/feature_provenance/` retains the original event audit, prior IBR follow-up ledger, UTC request ledger, plan and coverage table.
- `data/raw/ioda_api/utc_v1/` and `ibr_gap_v1/` retain the recovered raw responses and original metadata without new API collection.

These 380 files total 5,580,917 bytes and were recovered from the existing project workspace, not inferred from missing conversation turns. The earlier workspace UTC-refined export has the same SHA-256 as the current repository dataset. The six mathematical calculation helpers retain the original function syntax; the maintained runner makes imports safe and adds explicit paths, provenance, independent cohort/IBR-count reconstruction and complete comparisons.

This establishes raw-cache-to-signal-feature reproducibility for the current fixed inputs. It does not validate the true physical cause of an outage, resolve historical source-time ambiguities, or reproduce changing live API responses. Timing/labels and modeling remain the separate retained steps documented above.

## Explicit model reproduction

```powershell
python -B notebooks/comparative_clustering/reproduce.py
python -B notebooks/final_clustering_evaluation/reproduce.py
```

Run the comparative series first. Each executes notebooks 00–06 in order and regenerates its saved outputs and summary. `--start N` resumes at a later notebook only when earlier outputs are already valid. These are write-producing scientific runs; preserve the current result snapshot before invoking them. They are not routine cleanup/verification commands.

The comparative study includes cuts/components 2–24, GMM covariance/initialization candidates, five 80% subsamples and geographic sensitivities. Full reproduction can be expensive. Original seeds, transforms and versions remain recorded in its manifest.

The final series reads `fold_cache_unique_majority/` for the corrected protocol. `fold_cache/` retains the superseded alphabetical-majority outputs for the implementation audit. Both caches remain because they document a real correction; do not mix their predictions. Cache validity depends on the frozen inputs and protocol. Any deliberate refit with changed inputs needs a separate output/cache location and revised provenance.

Do not regenerate historical collection or labels merely to verify the final experiment: `scripts/04_label_observations.py` writes the labeled CSV, and changed dependencies or upstream source versions can change that input. Verification compares the existing saved inputs instead.

## Collection and supplementary work

[Data pipeline](DATA_PIPELINE.md) documents collection commands and their time basis. Pilot metadata/cache reproduction can run offline. Bulk execution explicitly uses `--run`; it can make live requests, alter checkpoints and extend raw caches. No new collection is part of the repository cleanup.

Earlier complementary binary shutdown and era-transfer code is under `scripts/supplementary/`, with reports under `results/supplementary/`. Their feature sets, populations and metrics differ from the final study. Their reruns are optional historical reproductions, not steps required before the three-by-three notebook experiment.

## Saved-artifact verification

The [repository audit](maintenance/repository_audit.json) checks the retained pipeline and research artifacts. It checked all 15,777 bulk/UTC request payloads and metadata, loaded all 213 comparative serialized models, reproduced 345 stored full-cohort partitions/cuts, and reconciled the 15 corrected prediction-cache tables. Active external imports are covered by the declared environment. It did not perform a new clean-environment install or refit clustering models.

Three remaining historical sources and two reliability tables were also recovered from the earlier workspace: `collect_ioda_utc.py`, `ioda-ibr-window-audit.py`, `audit_ioda_feature_reliability.py`, `summary.csv` and `ratio-outliers.csv`. [Supporting recovery](maintenance/supporting_files_recovery.json) records byte-level hashes. The scripts are preserved under `tools/feature_engineering/recovered/`, with their original positional arguments/workspace paths. They can issue API requests and are not executed by ordinary verification. The reliability tables under `results/supplementary/feature_reliability/` are historical outputs, not a newly executed shift experiment.

## Trace normalization conventions

The earlier comparative representative plots use a 24-hour AP baseline, whereas engineered AP features and final trace plots use seven days. Both trace-extraction generations read the original bulk cache only; the feature builder also merges documented-UTC backfill. The final trace support tables retain missing bins rather than implying complete coverage. Use the feature CSV for exact model inputs and final plots with their support tables for interpretation. Frozen code/results are preserved rather than silently normalizing old figures differently.

## Presentation status

[The final presentation](../results/final_presentation.pptx) is the manually maintained, 32-slide deck supplied by the user. Scientific presentation claims can be checked against the corrected evaluation tables and project guides.

## Maintenance rules

Keep raw inputs and frozen results separate from newly generated runs. Preserve unknown labels and the literal Namibia code `NA`. Record changed input hashes, environments and output locations for a new scientific run. Updating docs does not authorize changing saved model results or confirming candidate causes. Use [the reorganization record](REORGANIZATION.md) to locate superseded files or restore the preceding repository state.
