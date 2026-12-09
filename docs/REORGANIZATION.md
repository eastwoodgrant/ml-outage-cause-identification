# Repository reorganization — December 8, 2026

The active repository now centers on the three-algorithm, three-feature-set country study and its corrected country-held-out and agreement evaluations. Data preparation, metadata resolution, API collection, signal exports and earlier complementary findings remain available.

## Preservation boundary

The starting point was clean `main` at commit `2dcc0bdf400a80a0d7c6bcd9907ee5747e59c8ed`. Reorganization was initially prepared on `chore/final-project-organization`. The final reviewed submission is committed to `main` at the user’s request.

Before any file changes, a complete 32,828-file snapshot was created, SHA-256 indexed and ZIP-CRC checked. It excludes `.git`; the original commit remains in Git. The snapshot and its full per-file checksum manifest are outside the repository at:

```text
C:/Users/micha/.codex/.chatgpt-projects/g-p-6abe90b494d88191ad88f77b45a54791/outputs/repository_cleanup_2026_12_08/repository_before_cleanup.zip
C:/Users/micha/.codex/.chatgpt-projects/g-p-6abe90b494d88191ad88f77b45a54791/outputs/repository_cleanup_2026_12_08/snapshot_manifest.json
```

The ZIP is 99,593,106 bytes. Its checksum, exact move/removal lists and verification results are recorded in the tracked [maintenance receipt](maintenance/reorganization.json). The ZIP is local and will not accompany a future Git push.

## Active structure

| Area | Organization |
| --- | --- |
| Pipeline | `tools/`, `src/`, scripts 01–04, all existing data/cache/ledger paths, and the API walkthrough in `notebooks/pipeline/` |
| Main experiments | Seven comparative notebooks and seven final-evaluation notebooks, with their scientific helper modules at the original paths |
| Main results | Both complete study result directories, including models, predictions, historical/corrected fold caches, numerical tables and figures |
| Complementary experiments | Earlier binary shutdown and cross-era scripts/reports in `scripts/supplementary/` and `results/supplementary/` |
| Documentation | A primary README, focused pipeline/modeling/reproduction guides, notebook/data/results indexes and this record |
| Presentation | The user-supplied 32-slide `results/final_presentation.pptx`, unchanged |

Eighteen files are relocated. Another 176 superseded files are removed from the active tree and retained in the snapshot and starting Git history: eight standalone exploratory/tutorial notebooks, accumulated project notes and presentation drafts, obsolete slide/demo builders, old deck QA records, and superseded presentation/demo figures. The exact inventory is in the receipt; no raw input, API payload, feature CSV or main study model/result is removed.

Scripts 05 and 09 remain at their original paths as frozen source references because the executed research manifests fingerprint them. They are not the current notebook entry points. The earlier reports and both main generated summaries retain their complete original bodies, preceded by short status notes pointing to the current workflow.

## Validation and limits

Post-change checks passed: 75 existing unit tests, 141 saved-research checks, 14 executed modeling notebooks, the API walkthrough schema, 121 local Markdown links and syntax for 35 Python files. SHA-256 comparisons verified all 32,636 retained original files outside the documented edits as byte-identical, and all six prefaced research report bodies as unchanged. The full 32,828-file starting inventory is accounted for, including moves and removals.

The project verifier checks stored results without API calls or model fitting and places new reports under ignored `artifacts/validation/`. Existing scientific results were not regenerated. OneDrive prevented deletion of some empty directories; those empty folders were left in place, and all planned file operations completed. Detailed outcomes are in the maintenance receipt.

The feature-builder and follow-up collection inputs are retained in the repository. The [offline feature rebuild](REPRODUCIBILITY.md#offline-feature-rebuild) reproduces every published field without differences, while the original model results remain frozen. Supporting research documents are grouped in the [project guide folder](project-guide/).

## Restoring earlier material

Use the starting commit to inspect tracked files, for example `git show 2dcc0bdf400a80a0d7c6bcd9907ee5747e59c8ed:NOTES.md`. For a complete prior file tree, extract the snapshot into a separate directory, preserving the reorganized working tree. The external manifest supplies original file sizes and SHA-256 hashes, including files that were not tracked by Git. Do not overwrite current data or results merely to inspect a superseded notebook.
