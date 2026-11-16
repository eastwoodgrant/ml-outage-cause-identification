# IODA signal collection pilot

The Combined documentation is the primary retrieval manifest. Both documentation CSVs
remain unchanged. This pilot prioritizes BGP (`bgp`), Active Probing (`ping-slash24`),
and IBR (`merit-nt`). No cause annotations are used to select or calculate signals.

## Reproduction

Python 3.10+ standard library suffices for retrieval and tests. From the repository root:

```powershell
python -B -m unittest discover -s tests -v
python -B tools/ioda_signals.py
```

The command caches successful raw JSON bytes and metadata in
`data/raw/ioda_api/pilot_v1/`. Reports go to `data/processed/signal_pilot_v1/`.
Repeat with `--offline` to reproduce tables without API access. Successful cache
entries are checksum-verified and reused; failed requests remain retryable. Request
metadata includes URL, response headers, UTC retrieval time, checksum, and retries.
Request URLs, rather than local execution paths, define cache identity.

At most three attempts are made per request, with 30-second timeouts, exponential
backoff and numeric Retry-After handling (capped at 30 seconds). Requests are sequential
with a minimum one-second pause by default; this is a conservative local policy, not
a claim about an official published API quota. Permanent HTTP client errors are not
retried. Check failure sidecars for failed attempts, including failures followed by
a successful retry. The copyright returned by IODA remains in each raw response;
no permission to redistribute or publish data is inferred from public API access.

## Time and entity policy

The CSV wall times have no verified timezone. They are never used as UTC request
boundaries. Collection uses linked IODA graph `from`/`until` epochs, plus 24 hours on
each side. Graphs over seven days, conflicts between URL entity type and documented
scope, reversed intervals, and unresolved metadata are held for review. No country
signal substitutes for an unresolved region or ASN. A graph window is context, not
a verified outage boundary. Any future baseline/recovery feature extraction must
establish event boundaries and timezone separately.

The full manifest keeps every nonblank source record, with stable identifiers based
on the source checksum and CSV record number. `needs_metadata_review` records are
retained with reasons. Entity codes primarily come from IODA URLs, with exact country
metadata or an unambiguous documented ASN as fallbacks. No fuzzy geographic matching.

## Pilot and historical checks

Historical probes cover US and Iran at eight one-day UTC windows: June 2019,
June 2021, January 1/17/18 2022, June 2022, June 2023, and June 2024. All three
signals are requested separately (48 requests). These probes establish coverage
only for those entities and dates; they cannot prove worldwide historical absence.

Thirty-six documented events are deterministically sampled across year (2022–24)
and entity scope (country/region/ASN), preferring geographic and duration diversity.
Country diversity uses source country labels, which may include aliases for the same country.
Duplicate entity/window combinations are avoided. This selection excludes records
with unresolved metadata; it is not an unbiased population sample.

Each request uses `maxPoints=10000`, with at most seven days per chunk. Returned
steps and native steps are retained. Numeric zero is valid, null is missing, and
non-finite/non-numeric values are flagged. Coverage uses native expected samples
(BGP/IBR: 300 seconds; AP: 600 seconds); unexpected native steps and downsampling
are flagged for review. A `covered` request has at least 95% numeric coverage;
this does not assert correct event alignment or a reliable pre-outage baseline.
Half-open request windows prevent inclusive endpoint samples from being counted twice.

Tables distinguish covered, partial, no numeric samples, empty responses, errors,
and responses needing review. Samples from multiple subtypes are not used for feature
engineering without an explicit selection rule. `events_with_numeric_samples_all_three`
only establishes some measurements for each signal, not complete temporal coverage.
`event_signal_coverage.csv` aggregates chunks into one row per event and signal;
failed chunks remain in the expected-sample denominator. `pilot_coverage.csv` keeps
individual requests, while `historical_probes.csv` keeps the coverage checks.

Optional offline figures (matplotlib and NumPy are needed only for plotting):

```powershell
python -B tools/plot_signal_pilot.py
```

The figures show native units and UTC measurement timestamps, with linked graph
windows shaded. Shading does not identify verified outage boundaries. The example
selection deliberately includes the lowest-coverage event at each entity scope.

## Review and expansion

Inspect historical probes, pilot coverage, and representative plots before expanding.
Hold pre-2022 bulk retrieval if probes return empty data; investigate archive access
separately. Retain partially covered events and all failures. Resolve metadata for
excluded events, establish event timezone/boundaries, and document a feature-specific
coverage policy before building a model-ready table. Broad expansion is a separate
collection stage because graph windows and data availability may reveal blockers.
