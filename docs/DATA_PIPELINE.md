# Documentation, measurements and engineered features

This guide describes the retained pipeline and distinguishes its historical collection stages from the final modeling cohort. [Modeling](MODELING.md) defines the feature subsets actually used in the nine principal configurations.

## Inputs and observation identity

The primary documentation is [Investigated IODA outages – Combined](../data/raw/investigated_ioda/Investigated%20IODA%20outages%20-%20Combined.csv): 7,183 outage observations spanning 2018–2024. Observations can be country, region or global autonomous system (ASN) scope. Several observations may describe related physical incidents.

Country, entity/scope, documented start/end and human/automatic signal indicators identify comparable records. Legacy notes and administrative fields do not define distinct outages when these core fields agree. Keep original documentation unchanged. `source_record` traces a derived observation to its original row, and `event_id` joins derived tables to collection ledgers.

The older Destination Unreachable documentation, #KeepItOn records and reference notebooks remain under `data/raw/`; [data provenance](../data/README.md) lists their roles. Raw reference notebooks are third-party source material, not notebooks to execute for the current study.

## Preparation and metadata resolution

| Tool | Purpose | Retained evidence |
| --- | --- | --- |
| `tools/compare_outages.py` | Compare documentation versions and flag identity/time issues | `data/processed/documentation_comparison/` |
| `tools/ioda_signals.py` | Pilot selection, IODA client, response validation and coverage rules | `data/processed/signal_pilot_v1/` |
| `tools/resolve_outage_metadata.py` | Country aliases, region/ASN resolution, syntax normalization and review queues | `data/processed/metadata_v1/` |
| `tools/collect_resolved_events.py` | Historical metadata-extension collection | `data/processed/signal_metadata_extension_v1/` |
| `tools/bulk_collect_signals.py` | Shared-window planning, resumable bulk collection and checkpoints | `data/processed/bulk_signals_v1/` |
| `tools/export_signal_values.py` | Timestamped export of the original 68-record pilot/extension | `data/processed/signal_values_68/` |
| `tools/build_outage_features.py` | Offline cohort reconstruction, bulk/UTC measurement merge, feature engineering and comparison | `data/processed/feature_provenance/` and `artifacts/feature_rebuild/` |
| `tools/collect_supplementary_signals.py`, `tools/export_mozilla_metrics.py` | Supplementary GTR/Mozilla/upstream requests and schema-aware exports | `data/processed/supplementary_signals_v1/` |
| `tools/plot_signal_pilot.py` | Inspect saved coverage and native-unit traces | Historical pilot processing folders |

Country uses an ISO code, region a resolved IODA region identifier and ASN a global ASN. Resolve regional names within their countries. Do not treat a country context series as a region/ASN measurement or infer historical ownership from current entity metadata. Preserve ambiguity and timestamp review flags.

Date syntax repairs must not silently become calendar corrections. The metadata stage retained proposed swaps/reversals and ambiguous UTC provenance for review. The final feature table uses documented UTC event intervals. Dashboard `from`/`until` values describe query context and need not equal actual outage boundaries.

## Collection windows and coverage

Primary sources are `bgp` (routing visibility), `ping-slash24` (Active Probing reachability) and `merit-nt` (IBR/telescope activity). Payloads and request metadata are retained in [the API cache](../data/raw/ioda_api/). Requests and hashes are indexed by [the bulk ledger](../data/processed/bulk_signals_v1/request_results.jsonl).

The saved bulk plan scheduled **6,916 documentation observations**, with 97 unresolved entities and 170 unsupported absolute windows held out. It used 5,429 linked absolute context windows and 1,487 legacy UTC windows, padded by seven days before and two days after. Shared UTC weeks were coalesced into at most 28-day requests with `maxPoints=10000`. These counts describe the historical collection plan, not the later 4,915-row feature table or the final 512-row model cohort.

The final checkpoint records **15,642 finished requests** (5,214 per source), zero remaining requests, 9,207 covered chunks, 3,161 partial chunks and 3,274 empty responses. A shared chunk can serve many outage observations. Completion does not establish correct event alignment or feature coverage.

| Response state | Meaning |
| --- | --- |
| Empty nested data, for example `data: [[]]` | No matching series returned for the requested entity/window |
| Empty `values` list | A series object exists without sample values |
| Null sample | Missing measurement within a returned series |
| Numeric zero | An observed value; retain it as numeric |
| Request/schema/entity error | A failed or invalid response, not ordinary missing coverage |

The client validates entity, datasource, sample interval and hashes, distinguishes subtypes, retries transient failures, and writes durable checkpoints. Missing samples are not zero-filled or silently interpolated. Native sampling is normally five minutes for BGP and IBR, ten minutes for probing; validate the response rather than assuming it.

The collector's default command prepares or checks a plan; `--run` explicitly sends outstanding requests. Before using these historical tools on a new cohort, inspect their selected time basis and entity metadata. Do not infer event UTC solely from a dashboard range.

```powershell
# Offline metadata/pilot reproduction from the preserved cache; these write derived reports.
python -B tools/resolve_outage_metadata.py --offline
python -B tools/ioda_signals.py --offline

# Explicit bulk execution or resume, only when collection is actually intended.
python -B tools/bulk_collect_signals.py --repo . --run
python -B tools/bulk_collect_signals.py --repo . --run --retry-failed
```

The worker checks `data/processed/bulk_signals_v1/STOP_AFTER_CURRENT_REQUEST` between requests, resumes from `request_results.jsonl`, and prevents concurrent workers with a lock. No collector was run during repository organization.

## IBR and supplementary-source findings

The bulk IBR chunks contain both empty-series responses and numeric series with null samples. Of 1,279 empty IBR chunks, 996 are wholly pre-2022. For the 2022+ chunks, the 95% numeric-coverage threshold was met in 348/407 country, 364/849 region and 528/2,962 ASN requests. Among 283 modern IBR chunks with no series, 282 had numeric BGP and probing in the same entity/window. This points to source-specific coverage gaps for those requests; it does not identify a unique telescope mechanism or establish universal geographic unavailability.

The signal-feature analysis focuses on observations from 2022 onward. Observed measurement coverage is recorded in the retained cache and processing reports.

In the separate 68-record supplementary check, GTR Web Search had data for 13/15 country observations, Mozilla returned structured data for 3/31 geographic observations, and both upstream metrics returned empty responses for all 37 tested ASNs. Skipped scope combinations differ from empty responses. Mozilla `city_count` is a count; exported proportion fields retain an unverified scale. These sources and IBR are preserved for diagnostics, but **none is an input to the principal nine model configurations**.

## Feature table and rules

[IODA-outage-features.csv](../data/processed/IODA-outage-features.csv) has **4,915 deduplicated, resolved observations from 2022 onward** with a positive documented UTC duration. Some engineered fields remain blank because coverage rules prevent calculation. The subsequent labels/timing table is [observations_labeled.csv](../data/processed/observations_labeled.csv).

| Definition | Rule retained from the feature export |
| --- | --- |
| BGP baseline | Median of the 24-hour pre-event window, five-minute native samples |
| Probing baseline | Median of seven pre-event days, ten-minute native samples |
| Coverage | Positive baseline and at least 80% numeric coverage in relevant windows; event features also require at least three numeric samples |
| Typical relative drop | Event median relative to the positive pre-event median, expressed as percentage loss |
| Deepest sustained drop | Lowest median of a contiguous 30-minute in-event window relative to baseline |
| Depressed run | Longest continuous interval below 80% of baseline; missing samples break runs |
| Cross-signal overlap | Jointly observed ten-minute bins with both signals depressed divided by bins with either depressed |
| Overlap coverage | Both BGP samples and the probing sample must exist in each complete bin; require at least 80% joint coverage and three joint bins; undefined when neither signal drops |
| Earlier recovery fields | Two-hour post-event median; recovery time from the last sample of the earliest lowest contiguous 30-minute trough to the start of a continuous 30-minute return to at least 90% of baseline; the trough must be below 80% of baseline |
| Persistence | Observed in-event time below 80% of baseline divided by all observed in-event time; final sample intervals are clipped at the event end |

Windows are half-open. Measured zeros remain numeric. Signed drops are retained in the principal study. Recovery and persistence fields belong to the broader feature export and earlier comparisons; they are **not** among the final seven signal inputs.

Human-reviewed visibility, automated alerts, their disagreements, country/entity, scope and timestamps remain identification/quality metadata. Unknown flags stay blank. They are not cause-confirmation labels or principal model inputs; disagreement alone is not an automatic reason to discard an unsupervised observation.

## Labels, timing and cohort

`scripts/02_clean_kio.py` cleans the retained #KeepItOn inputs. `scripts/03_build_episodes.py` supplies matching logic; `scripts/04_label_observations.py` joins documentation, computes local timing/recurrence and records strict binary shutdown labels. Documented causes take precedence. An absence of a #KeepItOn match is not proof of an ordinary outage.

The main named-cause target requires an explicitly confirmed, non-unknown documentation cause. It is distinct from the supplementary shutdown-versus-other label. Literal country code `NA` means Namibia and must not be parsed as missing.

The final country-only modeling cohort excludes 119 of 632 records for nonfinite signal inputs and one further record for unusable timing, leaving 512. It retains distinct documented observations even when incident independence is uncertain. See [the feature matrix and evaluation](MODELING.md).

The original feature builder and UTC refinement were recovered, together with the missing UTC and targeted IBR caches. The [offline rebuild](REPRODUCIBILITY.md#offline-feature-rebuild) recreates the 4,915-row source cohort from canonical metadata and documentation, verifies its documented UTC bounds against the recovered audit, and recalculates every signal feature from cached raw measurements. [Saved comparison](../data/processed/feature_provenance/validation/column_comparison.csv) reports zero differences across all 42 columns. Existing model inputs/results remain unchanged.


### Recovered measurement precedence

The final export starts from the original bulk measurements and fills previously unqueried UTC intervals with the recovered UTC backfill. When caches share a timestamp, the original bulk numeric value takes precedence; differences are counted in the rebuild report. Conflicting numeric values within a single cache are rejected. The current verification found no cross-cache numeric conflicts.

The IBR count is recomputed from unique numeric in-event timestamps in the bulk cache plus UTC and earlier targeted measurements inside the original uncovered gaps. Spot-check requests are not added as extra observations. The rebuilt bulk counts also agree with the recovered event audit for every observation. IBR remains a coverage field, not one of the 13 engineered BGP/AP features or seven principal signal inputs.
