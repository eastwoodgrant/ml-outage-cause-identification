# ML Outage Cause Identification

Fall 2026 course research project (Michael Kolby, Grant Eastwood). It uses unsupervised
clustering of IODA measurements (BGP, Active Probing, telescope) to find recurring Internet
outage signatures, and checks them against documented causes and #KeepItOn
government-shutdown records.

- **Project context, decisions and results:** [`NOTES.md`](NOTES.md)
- **Data provenance:** [`data/README.md`](data/README.md)
- **How our two workflows fit together:** [`docs/handoff.md`](docs/handoff.md)
- **Latest results:** [`results/clustering_report.md`](results/clustering_report.md),
  [`results/supervised_report.md`](results/supervised_report.md)

## Setup

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

## Pipeline

Run from the repo root, in order. IODA API responses are cached in `data/cache/`
(gitignored), so reruns don't hit the API.

| Step | Command | Output |
| --- | --- | --- |
| Automated IODA events, 2022+ | `.venv/bin/python scripts/01_pull_events.py` | `data/interim/ioda_events_raw.csv` |
| Clean #KeepItOn 2022–25 | `.venv/bin/python scripts/02_clean_kio.py` | `data/processed/kio_2022_2025.csv` |
| Country episodes + KIO match | `.venv/bin/python scripts/03_build_episodes.py` | `data/processed/episodes.csv` |
| Documented-outage features | Michael's `tools/` pipeline (see `docs/signal-collection.md`, `docs/outage-feature-dataset.md`) | `data/processed/IODA-outage-features.csv` |
| Labels + timing features | `.venv/bin/python scripts/04_label_observations.py` | `data/processed/observations_labeled.csv` |
| Clustering + validation | `.venv/bin/python scripts/05_cluster.py` | `results/clustering_report.md`, `results/figures/`, `data/processed/clusters.csv` |
| Supervised baseline + feature ablation | `.venv/bin/python scripts/06_supervised_baseline.py` | `results/supervised_report.md` |
| Signal traces per cluster | `.venv/bin/python scripts/07_plot_cluster_examples.py` | `results/figures/cluster_examples_shape_country_*.png` (calls the IODA API; cached) |
| 2018–21 timing baseline + transfer | `.venv/bin/python scripts/08_du_timing_baseline.py` | `results/timing_baseline_report.md` |
| Ward vs. complete linkage, one protocol | `.venv/bin/python scripts/09_compare_protocols.py` | `results/protocol_comparison.md` |
| Slide figures + system diagram | `.venv/bin/python scripts/10_presentation_figures.py` | `results/figures/slides/*.png` |
| Demo (one outage) | `.venv/bin/python scripts/11_demo.py --country IQ --date 2023-06-21` (or `--slides`) | `results/figures/demo/<event_id>.png` |
| Final presentation | `.venv/bin/python scripts/12_build_deck.py` | `results/final_presentation.pptx`, previews in `results/figures/deck_preview/` |

Steps 04–06 and 08–10 only need the committed CSVs, so they run offline in a few minutes.
Run 08 before 10.

## Tests

```sh
.venv/bin/python -m unittest discover -s tests
```

## Layout

```
scripts/    numbered pipeline steps (Grant)
src/        IODA API client used by scripts/
tools/      signal collection, metadata resolution, feature tools (Michael)
tests/      unittest suites for tools/ and scripts/
notebooks/  API walkthrough and clustering tutorial
data/       raw (unmodified downloads), interim, processed
docs/       method notes, coverage write-ups, slide briefs
results/    generated reports and figures (don't edit by hand)
```
