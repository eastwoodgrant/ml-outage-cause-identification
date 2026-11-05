# Signal availability pilot results

The first collection and review gate is complete on `dataset_tests`. Broad collection
of all documentation records has not started. The current outputs are measurements
and availability evidence, not an event-aligned feature dataset.

## Collection and validation

- All 7,183 Combined documentation records are retained in the retrieval manifest.
- 4,753 have resolvable entities, usable linked absolute graph windows, and no blocking
  metadata flags under the pilot rules. All are dated 2022–2024. This is retrieval
  eligibility, not proof of measurements or verified event alignment.
- 2,430 require metadata review; none were deleted. Reasons overlap, including 1,752
  without usable absolute URL windows, 955 unresolved entities, and 194 reversed intervals.
- 36 events were selected: four for each year/scope combination across 2022–2024 and
  country/region/ASN. Source country labels are diverse, but aliases mean they should
  not be interpreted as 36 distinct countries.
- 48 historical signal checks and 111 pilot signal requests completed without request
  failures. Chunking makes pilot request count exceed 36 x 3.
- 161 successful responses are cached, including two metadata responses. All response
  SHA-256 checks passed. The complete pilot reports reproduced offline.
- 21 automated tests pass. No packages were installed or raw CSVs modified.

## Historical coverage

For both US and Iran, all three primary signals returned empty responses in the
tested one-day windows on June 1, 2019; June 1, 2021; January 1, 2022; and January 17,
2022. January 18, 2022 returned partial BGP and IBR but empty Active Probing. All three
signals met the numeric coverage threshold in the tested June 1 windows for 2022,
2023, and 2024.

This supports deferring bulk pre-2022 retrieval from this API and separately asking
about archives. It does not establish IODA's founding date, prove a universal first
availability date, or show that older signals never existed elsewhere.

## Pilot coverage by event and signal

Covered means at least 95% numeric coverage in each requested chunk, at native
resolution, without the implemented review flags. Padding is 24 hours on each side
of the linked graph window, not a verified event baseline/recovery period.

| Signal | Covered | Partial | Empty response |
| --- | ---: | ---: | ---: |
| BGP | 36 | 0 | 0 |
| Active Probing | 33 | 3 | 0 |
| IBR | 13 | 17 | 6 |

Thirty events have some numeric measurements for all three sources. Only 13 meet
the per-window coverage rule across all three. Returned sampling is 300 seconds for
BGP and IBR and 600 seconds for Active Probing; no downsampling was detected.

IBR differences are scope-dependent in this pilot:

| Scope | Covered | Partial | Empty response |
| --- | ---: | ---: | ---: |
| Country | 10 | 2 | 0 |
| Region | 3 | 7 | 2 |
| ASN | 0 | 8 | 4 |

These are selected pilot results, not estimates of overall API availability.
Zeros were retained as measurements; nulls and empty responses were never converted
to zero. Sparse IBR can prevent reliable percentage-drop features even where some
samples exist.

## Visual review

The coverage heatmap and three raw-signal examples were rendered and inspected.
The Mexico ASN example shows BGP/AP changes with no returned IBR series. Djibouti
and Ghana examples illustrate sparse IBR, while Ghana also has substantial missing
AP context. These figures establish usable curves and missingness, not confirmed
causes or exact event alignment. Graph shading is explicitly labeled as the linked
dashboard window.

## Recommended next collection stage

1. Use 2022 onward as the initial collection cohort while preserving earlier records
   and retaining the historical checks as evidence, rather than imposing a universal
   availability claim.
2. Continue requesting all three sources and retaining partial/empty cases. Treat BGP
   and AP as the candidate core feature set; evaluate IBR on a suitable-coverage subset.
   Do not require complete IBR for inclusion in every clustering experiment.
3. Establish CSV timezone and event boundaries. Existing API URL epochs permit raw
   context collection, but cannot by themselves define onset, duration, or recovery.
4. Set feature-specific coverage requirements. A provisional 95% request threshold is
   useful for triage but is not an empirically validated clustering inclusion rule.
5. Resolve geographic aliases and metadata conflicts and report exclusion reasons.
   Compare within scopes or explicitly assess scope effects so clusters do not merely
   separate countries, regions, and ASNs.
6. Expand in resumable batches after those policies are established. This pilot is
   not evidence that all 4,753 eligible records have usable measurements.

## Artifacts

- [Summary](../data/processed/signal_pilot_v1/summary.json)
- [Full retrieval manifest](../data/processed/signal_pilot_v1/retrieval_manifest.csv)
- [Selected pilot events](../data/processed/signal_pilot_v1/pilot_selection.csv)
- [Historical coverage checks](../data/processed/signal_pilot_v1/historical_probes.csv)
- [Event-by-signal coverage](../data/processed/signal_pilot_v1/event_signal_coverage.csv)
- [Individual request coverage](../data/processed/signal_pilot_v1/pilot_coverage.csv)
- [Coverage figure](../data/processed/signal_pilot_v1/plots/coverage.png)
- [Collection and reproduction instructions](signal-collection.md)

API definitions were inspected from the public
[IODA API documentation](https://api.ioda.inetintel.cc.gatech.edu/v2/); the local
snapshot is in `data/raw/ioda_api/documentation/`.
