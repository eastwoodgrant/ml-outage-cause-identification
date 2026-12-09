# Notebook index

The retained modeling work consists of two executed seven-notebook series. Their files and scientific helper modules remain at their original paths and are preserved without modifying cell sources or saved outputs.

| Order | Series | Purpose | Results |
| --- | --- | --- | --- |
| 1 | [Comparative clustering](comparative_clustering/README.md), 00–06 | Ward, complete and GMM on signal, temporal and combined features; cuts, interpretation and robustness | [Comparative report](../results/comparative_clustering/COMPARATIVE_CLUSTERING_SUMMARY.md) |
| 2 | [Final evaluation](final_clustering_evaluation/README.md), 00–06 | Corrected country holdouts, temporal ablation, signatures, membership overlap and selective agreement | [Final report](../results/final_clustering_evaluation/FINAL_CLUSTERING_EVALUATION_SUMMARY.md) |

Open these saved notebooks to review results. To verify offline without rerunning cells, use `python scripts/verify_project.py` from the repository root. Deliberate full reproduction uses the two `reproduce.py` runners in that order and rewrites generated outputs; see [Reproducibility](../docs/REPRODUCIBILITY.md).

## Pipeline reference

[IODA API walkthrough](pipeline/IODA-API-walkthrough.ipynb) demonstrates entity-scoped requests and the difference between empty series, empty lists, nulls and numeric zeros. Its request cells contact the live API if executed. It is not a new bulk run or a current model result.

Earlier standalone linkage/cut/scope/timing experiments and the generic hierarchical-clustering tutorial are superseded by the two complete series. They are recoverable from the pre-cleanup snapshot and base Git commit rather than duplicated in the active notebook list. Third-party notebooks under `data/raw/` remain preserved reference sources.
