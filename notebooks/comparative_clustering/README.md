# Comparative clustering: three methods and three feature sets

This is the main descriptive modeling series on the fixed 512-observation country cohort. It compares Ward, complete linkage and GMM on seven signal, four temporal and eleven combined dimensions. No cause labels enter clustering. [Methods and current findings](../../docs/MODELING.md) gives the project-level interpretation.

| Notebook | Purpose |
| --- | --- |
| [00](00_data_preparation_and_feature_analysis.ipynb) | Check frozen feature/label exports, timing reconciliation, missingness and the common cohort |
| [01](01_ward_clustering.ipynb) | Ward trees and cuts 2–24 on each feature set |
| [02](02_complete_linkage_clustering.ipynb) | Complete-linkage trees and the same cut sweep |
| [03](03_gaussian_mixture_clustering.ipynb) | GMM components 2–24, diagonal/tied/full covariance and initialization checks |
| [04](04_cross_model_and_feature_comparison.ipynb) | Compare metrics, label-independent selections, fixed-eight views and temporal-weight sensitivity |
| [05](05_cluster_interpretation_and_cause_associations.ipynb) | Profiles, cause composition, cached signal traces, candidate memberships and GMM uncertainty |
| [06](06_robustness_and_geographic_validation.ipynb) | Country bootstrap/removal, geography/timezone/overlap sensitivity and earlier holdout implementation |

Shared scientific functions remain in `study.py`; `write_summary.py` synthesizes executed outputs. Results, matrices, models, assignments and diagnostics remain in [results/comparative_clustering](../../results/comparative_clustering/). The [generated comparative report](../../results/comparative_clustering/COMPARATIVE_CLUSTERING_SUMMARY.md) is a preserved experiment record.

The series reads `data/processed/IODA-outage-features.csv` and `observations_labeled.csv`. The earlier `IODA-seven-signal-timing-model.csv` and original source modules are retained for hashed reconciliation. `scripts/04_label_observations.py` supplies the timing functions. Namibia `NA` remains a string country code.

Read saved outputs first. To explicitly rerun the complete study from the repository root:

```powershell
python -B notebooks/comparative_clustering/reproduce.py
```

`--start N` resumes later notebooks only when earlier artifacts are valid. This writes executed notebooks and generated outputs, includes substantial fitting and can be slow. Dependencies and recorded versions are described in [Reproducibility](../../docs/REPRODUCIBILITY.md).

Eight groups/components is a common exploratory comparison, not a proven number of causes. Maximum-AMI cuts reuse labels descriptively. GMM probabilities concern component membership, not cause confidence. Unknowns stay unknown, observations may share incidents, and all event-window/timing configurations are retrospective.

**Use the [final evaluation series](../final_clustering_evaluation/README.md) for authoritative corrected held-out cause assignments and agreement tests.** This earlier series retains the original holdouts for audit; they contain mapping/replay issues reconciled in the later study.
