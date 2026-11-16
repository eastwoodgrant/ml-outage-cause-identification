# IODA bulk measurement collection

Final checkpoint at 2026-11-12T05:11:15.860957+00:00 (UTC).

## Collection approach

- Planned requests for 6,916 of 7,183 documentation observations.
- Screened out 97 unresolved entities and 170 observations without a supported absolute query window.
- Used 5,429 linked IODA windows and 1,487 legacy UTC windows. Requested seven days before and two days after each context.
- Queried the raw signals endpoint by country code, region ID, or global ASN. Shared UTC weeks were combined into requests of up to 28 days with maxPoints set to 10,000.
- Requested BGP and Active Probing first, then Merit telescope IBR. The worker retained raw JSON and checkpointed results by request ID.

## Final request results

| Signal | Requests | Covered | Partial | No series | No numeric samples | Failed | Other | Numeric samples | Null samples |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| BGP | 5,214 | 4,144 | 74 | 996 | 0 | 0 | 0 | 22,417,799 | 52,537 |
| Active Probing | 5,214 | 3,823 | 392 | 999 | 0 | 0 | 0 | 11,039,512 | 178,268 |
| IBR | 5,214 | 1,240 | 2,695 | 1,279 | 0 | 0 | 0 | 12,315,296 | 8,745,232 |

Counts are for unique request chunks. Coverage means at least 95% numeric coverage of the requested time grid under the collector's validation rules. Shared chunks can contribute to multiple outage observations.

## Telescope results by scope and era

| Scope | UTC request era | Requests | Covered | Partial | No series | No numeric samples | Failed | Other |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| asn | 2022 onward | 2,962 | 528 | 2,173 | 261 | 0 | 0 | 0 |
| country | 2022 onward | 407 | 348 | 57 | 2 | 0 | 0 | 0 |
| country | Pre-2022 | 567 | 0 | 0 | 567 | 0 | 0 | 0 |
| region | 2022 onward | 849 | 364 | 465 | 20 | 0 | 0 | 0 |
| region | Pre-2022 | 429 | 0 | 0 | 429 | 0 | 0 | 0 |

### Telescope response shapes

- Series with numeric and null samples: 3,566 requests.
- data = [[]]: 1,279 requests.

An empty response has no matched time series. Nulls are missing values inside a returned series. Numeric zeros are observations. A response alone cannot establish the underlying cause of a telescope gap.

All 996 wholly pre-2022 IBR chunks returned no series. From 2022 onward, the
95% coverage threshold was met in 348 of 407 country chunks (86%), 364 of 849
regional chunks (43%), and 528 of 2,962 ASN chunks (18%). Of 283 modern chunks
with no IBR series, 282 had numeric BGP and Active Probing on the same entity
and UTC interval, including 229 where both met the coverage threshold. This
locates most gaps in IBR coverage for those requests. It cannot identify a
specific telescope, attribution, or archive cause.

The raw empty IBR payloads all contained `data: [[]]`. No request ended in
the collector's no-numeric-series or failure categories. Among the 3,935
requests with numeric IBR, 3,566 also contained nulls. The remaining 369
contained numeric observations without nulls in the requested interval.

## Errors and recovery

- Windows denied replacement of a status snapshot during the first run at
  276 requests. Status publication was updated to retry and preserve a
  uniquely named snapshot when a file stayed locked. The worker resumed from
  the durable request checkpoint.
- Later, the worker stopped after consecutive connection failures. The logs
  recorded a connection reset, DNS resolution failures, and a certificate
  hostname mismatch. After an HTTPS probe returned HTTP 200 with certificate
  validation enabled, the worker resumed with `--retry-failed`. All four
  failed request records across the runs were superseded by final results.
- The final checkpoint contains every planned request ID and zero unresolved
  request failures. Empty results are retained as coverage observations.

## Feature readiness

- 2 scheduled 2022-onward records have both supported UTC event boundaries and positive duration in the current metadata.
- A dashboard query range describes the retrieved context. Event-aligned features require supported onset and end times plus per-signal coverage before, during, and after the outage.
- Both records had complete numeric BGP and Active Probing sampling in the
  checked pre-event windows (24 hours for BGP and seven days for Active
  Probing), the event interval, and the two-hour post-event window. Neither
  showed a decline in either signal's event median from its pre-event median.
  The 1,483 scheduled pre-2022 records with supported positive UTC intervals
  had no record with numeric data in both signals across its linked request
  chunks.
- The two modern records are insufficient for clustering. Feature engineering
  was deferred. The next prerequisite is to verify UTC start and end times
  for a broader modern cohort, then audit signal coverage inside those
  boundaries before calculating the 13 agreed features.
