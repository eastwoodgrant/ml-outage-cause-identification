# ML-Based Outage Cause Identification

Fall 2026 research by Michael Kolby and Grant Eastwood. We investigate whether patterns in IODA network measurements can group Internet outages by behavior and support comparison with confirmed outage causes.

The final study compares **Ward hierarchical clustering, complete linkage and Gaussian mixture models (GMM)** across **signal-only, temporal-only and combined features**, followed by country-held-out evaluation and cross-algorithm agreement tests.

## Principal findings

- **Recurring signal signatures:** Examination-related and cable-cut observations show distinct candidate patterns in BGP routing visibility and Active Probing reachability.
- **Stronger retrospective results from timing:** Across the three algorithms, country-held-out accuracy is **70.4–74.6% for timing**, **11.3–35.2% for signals** and **16.9–40.8% for combined features**, against a **54.9% majority baseline**. Timing's balanced accuracy is **35.4–41.4%**; cause imbalance and geography matter when interpreting overall accuracy.
- **Agreement supports selective review:** Two of three signal algorithms flag 73 held-out cable-cut candidates: **six confirmed cable cuts, one other confirmed cause and 66 unknowns**. Precision among confirmed flags is **85.7%** and recall of confirmed cable cuts is **42.9%**. Unknown candidates remain unlabeled.
- **Verified feature reproduction:** An offline rebuild of all **4,915 observations** produces a byte-identical feature CSV, with no differences across its 42 columns.

The common modeling cohort contains **512 country-level observations from 80 countries**, including **71 confirmed causes and 441 unknowns**. It uses seven signal features, four temporal features or their eleven-feature combination. The broader dataset retains country, region and ASN observations. This is a retrospective research study; the detailed guides explain the evaluation populations and interpretation.

## Navigation

Use the table below to explore each stage of the project in more detail, from outage documentation and signal collection to feature engineering, clustering and evaluation. Start with the project overview for the complete workflow, then follow the focused guides, notebooks and results for the stage you want to review.

| Resource | Purpose |
| --- | --- |
| **[Project guide folder](docs/project-guide/)** | Supporting overview documents and the detailed research guide |
| [ML-Based Outage Cause Project Overview](docs/project-guide/ML-Based%20Outage%20Cause%20Project%20Overview.pdf) | Project stages, modeling results and handoff overview |
| [Detailed modeling results and tests](docs/project-guide/DETAILED_RESEARCH_GUIDE.md) | Feature definitions, all nine model configurations, cluster cuts, held-out results, agreement tests and robustness findings |
| [Data pipeline](docs/DATA_PIPELINE.md) | Outage documentation, metadata, UTC windows, API collection and feature engineering |
| [Reproducibility](docs/REPRODUCIBILITY.md) | Environment setup, offline checks, feature rebuilding and notebook execution |
| [Notebooks](notebooks/README.md) | Recommended order for the comparative and final-evaluation notebooks |
| [Results](results/README.md) | Saved models, prediction tables, metrics, figures and supplementary analyses |
| [Final presentation](results/final_presentation.pptx) | Project presentation |

## Get started

Use Python 3.13.5 and the environment described in [Reproducibility](docs/REPRODUCIBILITY.md). From the repository root, verify the saved work:

```powershell
python -B scripts/verify_project.py
python -B -m unittest discover -s tests
```

These checks use the saved files and make no API requests or clustering fits. To reproduce signal features from the cached measurements:

```powershell
python -B tools/build_outage_features.py
```

The rebuilt CSV and comparisons go to `artifacts/feature_rebuild/`. Open the saved notebooks to review the research; follow the [notebook reproduction instructions](docs/REPRODUCIBILITY.md#explicit-model-reproduction) when a new execution is intended.

## Repository structure

```text
data/                              source documentation, API caches and processed datasets
tools/                             preparation, signal collection and offline feature builder
src/                               shared IODA API client
scripts/                           verification, labels/timing and supporting analyses
notebooks/pipeline/                API walkthrough
notebooks/comparative_clustering/   three methods × three feature sets and cut comparisons
notebooks/final_clustering_evaluation/ country holdouts, signatures and agreement tests
results/                           models, predictions, metrics, figures and presentation
docs/project-guide/                project overview and detailed research guide
docs/                              pipeline, modeling and reproducibility references
tests/                             collection, metadata, labels and feature-rule checks
artifacts/                         ignored outputs of new local verification/rebuild runs
```

The primary feature table is [IODA-outage-features.csv](data/processed/IODA-outage-features.csv); the common modeling input is [cohort.csv](results/comparative_clustering/cohort.csv). The [corrected final evaluation](results/final_clustering_evaluation/FINAL_CLUSTERING_EVALUATION_SUMMARY.md) contains the authoritative country-held-out results.

## AI assistance disclosure

OpenAI ChatGPT/Codex and Anthropic Claude Code assisted with code development and debugging, IODA data-processing workflows, feature engineering, clustering experiments, testing, visualization, interpretation of results, and drafting or refining documentation and presentation materials. AI-generated code, analysis suggestions and draft text were incorporated into the project. The authors directed the project and remain responsible for the methods, submitted code and conclusions.

Reported metrics are derived from executed experiments and retained outputs. Outage observations and reference labels come from the documented data sources; AI-generated interpretations do not independently confirm outage causes, and unknown causes remain unlabeled.
