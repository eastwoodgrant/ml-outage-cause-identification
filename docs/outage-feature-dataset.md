# IODA outage feature dataset

One row represents a deduplicated outage observation from 2022 onward with a resolved query entity and a parseable, positive-duration documented UTC event. The dataset contains 4,915 such observations. The event ID joins to the bulk collection ledger. The source record identifies the original CSV row using the header as row 1.

## Measurement and feature rules

- BGP uses native five-minute samples and a 24-hour baseline. Active Probing uses native ten-minute samples and a seven-day baseline. The post-event window is two hours. Each window is half-open and uses the documented UTC event boundaries.
- Features use a positive pre-event median and at least 80% numeric coverage in the relevant windows. Event features also require three numeric samples. A measured zero is numeric. A missing feature is a blank cell.
- Relative drop compares the event median with the baseline median. Deepest sustained drop uses the lowest median of a contiguous 30-minute in-event window.
- A sample is depressed when it falls below 80% of baseline. Drop duration is the longest continuous run in minutes. Missing samples break a run. Persistence is the fraction of observed event time spent below the threshold.
- Post-event recovery level is the two-hour post-event median as a percentage of baseline. Recovery time is measured from the last sample of the earliest lowest 30-minute trough to the start of a continuous 30-minute return to at least 90% of baseline. The trough must fall below the drop threshold. The recovery status records why a recovery time is blank.
- Overlap uses complete ten-minute UTC bins with both BGP samples and the Active Probing sample present. BGP is reduced to the bin median. With at least 80% joint bin coverage and three joint bins, overlap is the fraction of bins where both signals are depressed among bins where either is depressed. It is undefined when neither signal is depressed.
- The IBR sample count covers the documented event and includes targeted gap requests. IBR is a coverage field for a later experiment. The 13 clustering features use BGP and Active Probing.

## Human review and automated alerts

The human columns preserve the source field's meaning, “visible by human.” Human and automatic flags are populated from explicit true or false values. Blank or unrecognized values remain blank. A disagreement flag compares the two only when both are known. Retain the observations for unsupervised clustering. Use these flags to review traces and for sensitivity analyses when interpreting results. These fields are metadata rather than clustering inputs.

## Reproduction and raw measurements

Run `python -B outputs/build_ioda_features.py <repository-path> outputs` from the workspace containing this export. The builder uses the canonical metadata, original documentation, and the latest bulk request record per request ID. It verifies SHA-256 checksums when reading numeric BGP and Active Probing chunks. The event cohort and IBR follow-up counts come from `outputs/ioda-ibr-window-audit/event-results.json`.

Bulk API payloads are in the repository under `data/raw/ioda_api/bulk_v1/`. The corresponding `data/processed/bulk_signals_v1/request_results.jsonl` contains request URLs and response hashes. Targeted IBR payloads are under `outputs/ioda-ibr-window-audit/raw-responses/`.
