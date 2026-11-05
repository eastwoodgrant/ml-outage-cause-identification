# Bulk BGP/AP/IBR measurement collection (no feature engineering)

## Why the earlier count was 4,550

The first manifest applied a conservative pilot eligibility screen. Its 7,183 rows
were split into 4,550 ready URL windows, 926 other review records, 1,507 pre-2022
archive candidates, and 200 pre-2022 review records. The ready count was not a
measurement-availability result. It excluded timestamp, scope/name, and long-window
issues that do not necessarily prevent downloading raw context.

The bulk policy deliberately separates request construction from analysis eligibility:

| Bulk category | Documentation records |
| --- | ---: |
| Resolved query entity and linked absolute IODA context | 5,429 |
| Additional records with matched legacy UTC times and a query entity | 1,487 |
| No supported absolute time window | 170 |
| No resolved query entity | 97 |
| Total | 7,183 |

Thus 6,916 records enter the bulk attempt. The other 267 remain explicitly blocked;
no timezone, date, or geographic identifier is guessed. Pre-2022 windows are attempted
where supported, rather than being excluded solely because the historical probes
were empty. Results will establish availability for the actual requested contexts.

## Collection rules

- BGP and AP are requested first; IBR follows. Within each priority group, modern
  contexts precede purely historical contexts.
- Each context extends seven days before the linked window or legacy start, and
  two days after the linked window or legacy end. For URL-based cases this is padding
  around a dashboard context, not proof of exact event boundaries.
- Conflicted metadata and reversed documented times remain flagged. A link can define
  a valid context query without proving the linked entity/window correctly represents
  the reported outage. No record is declared analysis-ready by the bulk collector.
- Overlapping entity windows share raw measurements. Required UTC weeks are joined
  into at most 28-day requests (8,064 expected BGP/IBR points at 300 seconds, below
  maxPoints=10,000). Returned native steps are checked for downsampling.
- The resulting plan has 15,642 unique requests (5,214 per source). Shared downloads
  map back to each record through `event_request_map.csv`. Raw chunks may extend
  beyond a record's individual context and must be clipped when inspected per event.
- Requests are sequential with a one-second pause, bounded retries, checksummed raw
  responses, and durable checkpoints. This is a multi-hour local job; keep the computer
  awake and connected. Public API access is not a guarantee of historical coverage.
- Three consecutive failed requests stop the worker, retaining all checkpoints. Empty
  responses are valid results, not failures. Failed requests can be retried explicitly.

## Progress and resume

- [Live progress](../data/processed/bulk_signals_v1/progress.json)
- [All-record ledger](../data/processed/bulk_signals_v1/collection_ledger.csv)
- [Per-record collection status](../data/processed/bulk_signals_v1/event_collection_status.csv)
- [Physical request plan](../data/processed/bulk_signals_v1/request_plan.csv)
- [Record-to-request mapping](../data/processed/bulk_signals_v1/event_request_map.csv)
- [Completed request results](../data/processed/bulk_signals_v1/request_results.jsonl)
- [Background worker log](../data/processed/bulk_signals_v1/worker.stdout.log)

Raw JSON responses are in `data/raw/ioda_api/bulk_v1/`. Every completed request retains
the actual response and retrieval metadata. `progress.json` updates every ten requests;
the record-level status snapshot updates every hundred requests and at worker exit.
Request completion is distinct from coverage, event alignment, or a usable baseline.

Status publication retries temporary Windows file locks. If a JSON/CSV status file
remains locked, collection continues and retains a fresh uniquely named `.tmp`
snapshot; the worker log identifies its path. The raw-response cache and durable
request checkpoint remain authoritative. A stale status view alone is not evidence
that the API worker has stopped; check the worker log and checkpoint timestamps too.

From the repository root:

```powershell
python -B tools/bulk_collect_signals.py --run
```

This resumes the existing plan, skips completed requests, and reuses raw cache entries.
To include failed requests in a subsequent run:

```powershell
python -B tools/bulk_collect_signals.py --run --retry-failed
```

Only one worker can hold the collection lock. To stop after the current request,
create `data/processed/bulk_signals_v1/STOP_AFTER_CURRENT_REQUEST`. Remove that control
file before resuming. The collector does not remove it automatically.

No outage features, cluster assignments, cause predictions, or automatic timestamp
repairs are produced. Counts/fractions in request results are retrieval-quality checks.
