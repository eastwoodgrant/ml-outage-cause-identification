# Signal values for the 68 collected documentation records

Open signal_values.csv and filter event_id, source_record, country, or datasource. The value column contains the actual returned measurement. timestamp_utc is its measurement time.

event_index.csv lists all 68 documentation records and their documented boundaries. These boundaries may have an unverified timezone. Measurement timestamps are UTC.

Blank value cells with value_state=null preserve API nulls. Empty API responses produce no sample rows; consult request_index.csv to see these cases. No missing values were filled with zero.

raw_file identifies the original cached JSON relative to the repository root. The raw API values are in the nested data arrays, with timestamps calculated as from + index * step.

Reproduce offline from the repository root: python -B tools/export_signal_values.py
