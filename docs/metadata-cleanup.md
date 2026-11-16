# Metadata cleanup and second signal collection

All work is local on `dataset_tests`. Raw documentation is unchanged. The canonical
table is a derived view with source record numbers, original values, normalization
rules, metadata provenance, and unresolved flags. Previous pilot outputs are retained.

## What the IODA documentation clarifies

The [API datasource description](https://api.ioda.inetintel.cc.gatech.edu/v2/) describes
Merit telescope processing: filtered traffic, source-IP geolocation/ASN lookups, and
aggregation by country, region, and ASN. It is passive observation, not a census of
responsive hosts. Sparse traffic for small entities is a plausible explanation for
low numeric availability, but this is an inference, not a per-response diagnosis.
The specification does not establish that every null means no traffic, a sensor
failure, or a connectivity outage. Numeric completeness must not be described as
proven instrumentation uptime. Nulls and empty responses remain unfilled.

The [original study](https://estcarisimo.github.io/assets/pdf/papers/2023-sigcomm-shutdowns.pdf),
sections 3.1 and 4.1, says IODA became operational in 2016, used UCSD's telescope before
January 2022, and records its IODA event times in UTC. Therefore 2022 is a provider/
availability boundary, not IODA's founding date. Strictly matched legacy records can
inherit that documented convention; newer Combined records are not automatically
declared UTC. The study also notes higher variance in the telescope signal.

IODA's [localized signal announcement](https://ioda.inetintel.cc.gatech.edu/reports/ioda-further-localizes-connectivity-signals/)
distinguishes global network views from country/region-localized network views. An
ASN can span multiple countries or regions. A country field in documentation does
not restrict a global ASN measurement to that country.

## Scope implications for clustering

- Preserve geographic country, geographic region, and global ASN as separate measurement
  scopes. `measurement_scope` makes this explicit in the canonical table.
- Compare scope-specific clustering with pooled clustering as a sensitivity analysis.
  Normalization removes units/network-size effects, but not geographic aggregation.
- Measure baseline size, variability, coverage, and IBR sparsity before choosing
  features. Keep these quality controls available for interpretation and avoid letting
  missingness silently define the clusters.
- Multiple entity records may describe the same underlying incident. Possible duplicate
  groups are reported, never automatically removed. Group related incidents during
  stability checks where reliable incident linkage is available.
- Do not assume current names, ASN ownership, or IP geolocation describe historical
  conditions. Current-name/country conflicts remain review items.

## Rules implemented

Country aliases are explicit and their target codes must exist in current IODA
metadata. No fuzzy country matching is used. Composite/ambiguous labels such as
China - Hong Kong / Macau, Korea, and Israel and the Occupied Territories remain
unresolved. Region-name normalization is constrained to a resolved country and a
unique metadata match. ASN codes come from linked entities or explicit AS fields;
disagreement remains a conflict.

Scope/entity corrections require independent corroboration: an ASN URL plus matching
AS field; a region URL plus matching country/region field; or documented ASN scope
and an AS field where the original URL is merely a country context window.

Time normalization handles additional explicit formats, two-digit years in the
project period, abbreviated months, empty seconds separators, a stray separator
hyphen, and matching duplicated years. Numeric calendar dates are preserved when
the written weekday is incorrect. Open-ended events remain open-ended.

A 13–23 hour clock with AM/PM is recorded as a proposed 24-hour interpretation and
requires review. Reversed times are never swapped or rolled over automatically.
Candidate midnight, meridiem, month, and year repairs are listed separately and are
not accepted based solely on positive duration or fit within a dashboard window.
No missing year is invented. Review queues include historical timestamp conflicts.

Legacy timezone/note provenance is attached only when source IDs are unique in both
datasets and country plus normalized begin/end times agree. Notes stay in a separate
legacy field. No cause labels are overwritten. Newer rows retain unverified timezone
status and are collected using linked absolute epochs rather than guessed UTC times.

## Reproduction

Retrieval and normalization use only Python's standard library:

```powershell
python -B -m unittest discover -s tests -v
python -B tools/resolve_outage_metadata.py
python -B tools/collect_resolved_events.py
```

Use `--offline` with either tool to reproduce from the verified cache. Metadata is
cached in `data/raw/ioda_api/metadata_v1`; signal responses share the existing pilot
cache. The extension selects all canonical `ready_url_window` records that were
not ready in the original manifest. It does not include every eligible event.

Optional visual review using the existing matplotlib/NumPy environment:

```powershell
python -B tools/plot_signal_pilot.py --report data/processed/signal_metadata_extension_v1
```

## Artifacts

- [Metadata summary](../data/processed/metadata_v1/summary.json)
- [Canonical events](../data/processed/metadata_v1/canonical_events.csv)
- [Normalization audit](../data/processed/metadata_v1/normalization_audit.csv)
- [Rules and source checksums](../data/processed/metadata_v1/normalization_configuration.json)
- [Country alias usage](../data/processed/metadata_v1/country_alias_usage.csv)
- [Metadata review queue](../data/processed/metadata_v1/metadata_review_queue.csv)
- [Timestamp repair proposals](../data/processed/metadata_v1/timestamp_repair_candidates.csv)
- [Possible duplicate groups](../data/processed/metadata_v1/possible_duplicate_groups.json)
- [Second collection summary](../data/processed/signal_metadata_extension_v1/summary.json)
- [Second collection coverage](../data/processed/signal_metadata_extension_v1/event_signal_coverage.csv)

The summary counts refer to numeric availability in requested context windows, not
verified event boundaries or a model-ready feature matrix. Remaining semantic time
conflicts need source evidence or documented human review before feature extraction.
