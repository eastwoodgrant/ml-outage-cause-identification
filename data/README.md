# Data catalog and provenance

Raw files are original source evidence. Preserve them unchanged. The current workflow and feature rules are in [Data pipeline](../docs/DATA_PIPELINE.md); the principal cohort is defined in [Modeling](../docs/MODELING.md).

## Raw sources

| Location | Role |
| --- | --- |
| `raw/investigated_ioda/Investigated IODA outages - Combined.csv` | Primary 7,183-observation documentation, 2018–2024 |
| `raw/destination_unreachable/` | Older investigated-outage documentation and third-party reference notebooks |
| `raw/kio/` | Access Now #KeepItOn annual shutdown records and retained source tab |
| `raw/gaps_in_the_record/` | Reference data and source notebooks for the telescope/coverage investigation; its original README remains source documentation |
| `raw/ioda_api/bulk_v1/` | Bulk raw IODA JSON and metadata, addressed by request hash |
| `raw/ioda_api/utc_v1/`, `raw/ioda_api/ibr_gap_v1/` | Recovered documented-UTC backfill and earlier targeted IBR response caches |
| Other `raw/ioda_api/*` folders | Metadata, documentation, pilot and supplementary response caches retained with their processing artifacts |

The retained #KeepItOn/reference downloads were sourced from Access Now and the Zenodo archive identified in the original source files (DOI `10.5281/zenodo.20965948`). Destination Unreachable source material came from the `InetIntel/internet_outages` research repository. These are provenance records, not a claim that upstream sources are unchanged today.

Do not execute third-party notebooks inside `raw/` as current pipeline steps. They retain the original authors' context and source documentation.

## Processing artifacts

| Location | Meaning |
| --- | --- |
| `interim/ioda_events_raw.csv` | Separate automated country-event collection used by the earlier supporting workflow |
| `processed/documentation_comparison/` | Source-row comparisons, field differences and quality flags |
| `processed/metadata_v1/` | Canonical entities, normalization audit, review queues and proposed timestamp repairs |
| `processed/signal_pilot_v1/` | Initial pilot selection, requests, historical probes and coverage |
| `processed/signal_metadata_extension_v1/` | Additional records made queryable after metadata resolution |
| `processed/signal_values_68/` | Human-readable measurements for the original pilot/extension, not all bulk observations |
| `processed/bulk_signals_v1/` | Collection ledger, deduplicated request plan/map, durable request results and progress snapshots |
| `processed/supplementary_signals_v1/` | GTR, Mozilla and upstream-source exploration; not principal model inputs |
| `processed/feature_provenance/` | Recovered cohort/request evidence, per-file hashes and verified full feature-rebuild comparison |
| `processed/IODA-outage-features.csv` | Frozen 4,915-row engineered feature export; missing features remain blank |
| `processed/observations_labeled.csv` | Frozen labeled/timing export on the same observations |
| `processed/IODA-seven-signal-timing-model.csv` | Earlier cohort export retained because final provenance/reconciliation hashes reference it |
| `processed/kio_2022_2025.csv`, `episodes.csv`, `clusters.csv`, `du_2018_2021.csv` | Earlier supporting labels/episodes/clustering/cross-era artifacts retained for provenance |

The main 512-row, 80-country model input lives at [results/comparative_clustering/cohort.csv](../results/comparative_clustering/cohort.csv), rather than replacing the broader 4,915-row export.

`event_id` joins feature rows to collection records. `source_record` identifies the source CSV row. A measurement row is a timestamped sample, not another outage. Empty responses, null samples and measured zeros remain distinct. Keep country code `NA` as the string Namibia when reading CSVs.

All existing data files, including historical collection logs/configuration snapshots and coverage diagnostics, were retained during reorganization. The only edits within `data/` are this catalog and the pilot-export README. The subsequently recovered feature scripts and UTC/IBR follow-up inputs are cataloged in `processed/feature_provenance/recovery_manifest.json`. See [offline feature reproduction](../docs/REPRODUCIBILITY.md#offline-feature-rebuild) and its saved zero-difference validation. No original data files were replaced. The [broader repository audit](../docs/maintenance/repository_audit.json) checks retained cache/metadata pairs and saved model completeness; the [supporting recovery record](../docs/maintenance/supporting_files_recovery.json) catalogs the additional historical collection/reliability sources.
