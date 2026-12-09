# Original 68-observation measurement export

This folder is the historical pilot plus metadata-extension export. It is not the complete bulk dataset and is not the 512-observation model input.

Open `signal_values.csv` and filter `event_id`, `source_record`, `country` or `datasource`. `timestamp_utc` is the measurement time and `value` is the returned numeric measurement. Blank values with `value_state=null` preserve API nulls; measured zeros remain numeric. Empty API responses have no sample rows and are recorded in `request_index.csv`.

`event_index.csv` lists the 68 documentation records. Their original boundary/timezone provenance differs from UTC measurement timestamps; do not substitute historical graph context for verified event boundaries. `raw_file` is relative to the repository root, with timestamps decoded as `from + index * step`.

To deliberately regenerate this historical export offline, run `python -B tools/export_signal_values.py` from the repository root. The command writes these pilot tables. For final feature/label/cohort locations, use the [data catalog](../../README.md) and [current pipeline](../../../docs/DATA_PIPELINE.md).
