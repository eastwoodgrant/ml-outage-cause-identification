# Supplementary signals selected for the outage-signature project

The original 68-record BGP/AP/IBR export is unchanged. Supplementary responses and
readable tables are separate so signal suitability and historical availability can
be evaluated before feature engineering.

## Selection

| Source | Chosen scope | Purpose |
| --- | --- | --- |
| `gtr` | Country | Google product usage as complementary evidence of connectivity/use changes |
| `mozilla` | Country and region | Firefox-related telemetry where historical data are returned |
| `upstream-delay-penult-asns` | Global ASN | Changes in upstream path diversity/frequency |
| `upstream-delay-penult-e2e-latency` | Global ASN | Changes in traceroute-based end-to-end latency associated with upstream paths |

The discovery request for `gtr` returned scalar `WEB_SEARCH` measurements. The
corresponding `gtr-norm` request returned `BLENDED`, which is not the same product
label. This pass selects `gtr` and preserves actual returned subtypes, leaving
event-baseline normalization to the feature stage. It does not count raw and derived
GTR variants as independent measurement sources. The values are traffic indicators,
not documented absolute visit counts. Other Google products are not requested here.

The completed cohort check found GTR Web Search data for 13 of 15 country records,
Mozilla data for three of 31 geographic records, and empty responses for both upstream
sources across all 37 tested ASNs. No request failed. These are availability results
for this selected cohort. Empty responses do not establish global unavailability,
explain why data are absent, or justify zero fill.

GTR is the immediately useful supplementary source for country-level experiments.
Mozilla city counts remain exploratory because coverage is sparse. Upstream metrics
should not become feature columns for this cohort when no values were returned.

GTR is not queried for a region or ASN in this pass; Mozilla is not queried for ASN
scope; upstream sources are only queried for ASNs. Skipped combinations appear in
the plan as `not_requested_scope_policy`, distinct from an empty API response.
No country context signal is represented as a measurement of a local region or
global ASN. Additional context experiments would need an explicit join policy.

## Sampling and provenance

The collector reuses the original BGP request windows, including their padding and
chunk boundaries. It makes source-specific requests sequentially, uses cached raw
bytes, validates response hashes, and preserves request URLs and sampling metadata.
It does not assume supplementary sources share the BGP/AP/IBR sampling intervals.

Each returned subtype is assessed separately. Numeric zero and API null remain
distinct. Structured samples are saved as JSON with their named numerical fields
preserved separately; they require schema interpretation before feature extraction.
The source's API unit label is retained and does not establish units for each nested
component. Multiple product/subtype series must not be silently combined into a
single feature. Missing native sampling metadata is flagged, not invented.

### Mozilla schema clarification

Returned Mozilla samples contain lists of geographic objects with `agg_values` fields
`city_count`, `proportion_timeout`, and `proportion_unreachable`. The observed native
interval is one hour. IODA's published frontend reads `city_count` directly for its
Mozilla display; it is not a percentage despite the generic datasource metadata unit.
The UI bundle URL and checksum are recorded in `mozilla_schema_evidence.json`.

`export_mozilla_metrics.py` extracts city counts into a simple numerical table, preserving
nulls and zeros. Raw proportion fields are exported separately with
`raw_scale_unverified`; they contain large encoded integers and must not be treated
as percentages or divided by an assumed scale. The frontend inspected only exposes
city counts, so it does not establish how those proportion fields should be decoded.

[Mozilla's producer documentation](https://wiki.mozilla.org/Mozilla_Network_Outages_Data_Project)
describes hourly submission-time telemetry with geographic/user-volume inclusion
thresholds and population bias. These constraints can affect observed city counts.
A zero count or an absent city is not independently proof of a general network outage.
Telemetry submission time is not necessarily the moment a local failure occurred.

## Interpretation for later clustering

Google/Mozilla usage may vary with time of day, weekday, product access, and the user
population being observed. A decline alone cannot establish a general Internet outage
or a cause. Establish event alignment, baseline behavior, geographic compatibility,
and usable coverage first. GTR's half-hour sampling also limits onset/recovery detail
for short events. Upstream changes, if available, would be exploratory descriptors
of routing/path behavior, rather than direct cause labels.

Start with BGP/AP feature experiments; compare addition of suitable supplementary
sources on matched subsets. Do not discard the main cohort because an optional
source returns no data. A source named in the API metadata is not a guarantee of
historical coverage for every entity/date.

## Reproduction and outputs

```powershell
python -B -m unittest discover -s tests -q
python -B tools/collect_supplementary_signals.py
python -B tools/collect_supplementary_signals.py --offline
python -B tools/export_mozilla_metrics.py
```

- [Selection and scope plan](../data/processed/supplementary_signals_v1/collection_plan.csv)
- [Actual returned values](../data/processed/supplementary_signals_v1/signal_values.csv)
- [Readable Mozilla city counts](../data/processed/supplementary_signals_v1/mozilla_city_count.csv)
- [Mozilla raw named fields](../data/processed/supplementary_signals_v1/mozilla_metrics.csv)
- [Mozilla interpretation evidence](../data/processed/supplementary_signals_v1/mozilla_schema_evidence.json)
- [Per-event/source results](../data/processed/supplementary_signals_v1/event_signal_coverage.csv)
- [Per-request results](../data/processed/supplementary_signals_v1/request_coverage.csv)
- [Separate subtype coverage](../data/processed/supplementary_signals_v1/series_coverage.csv)
- [Summary](../data/processed/supplementary_signals_v1/summary.json)
- [Configuration](../data/processed/supplementary_signals_v1/configuration.json)

Raw responses, including the exploratory `gtr-norm` response, are cached in
`data/raw/ioda_api/supplementary_v1/`. Only selected sources appear in the exported
values. Documentation records, prior signal exports, and feature tables are not modified.

Official references: [API datasource descriptions](https://api.ioda.inetintel.cc.gatech.edu/v2/)
and [IODA's GTR explanation](https://ioda.inetintel.cc.gatech.edu/reports/ioda-integrates-google-usage-data-and-adds-enhancements-to-the-user-interface/).
