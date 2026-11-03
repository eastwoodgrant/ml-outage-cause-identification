# Data provenance

Everything in `raw/` is an unmodified third-party download (fetched 2026-10-29). Don't edit
these files; write cleaned versions to `processed/`.

| Path | Source | Notes |
| --- | --- | --- |
| `raw/kio/kio_2018.csv` … `kio_2025.csv` | Access Now #KeepItOn, via the Zenodo archive for *Gaps in the Record* (Cheek et al., FOCI '26), https://doi.org/10.5281/zenodo.20965948 | Annual KIO shutdown records. Columns change between years. Key fields: `start_date`, `end_date`, `country`, `area_name` ("Nationwide" or a place), `geo_scope`, `shutdown_type`, `shutdown_extent` ("Full network" / "Service-based"), `actual_cause` |
| `raw/kio/stop_2016-2025_public_tab.csv` | #KeepItOn STOP Data 2016-2025 [Public] Google Sheet, `1DvPAuHNLp5BXGb0nnZDGNoiIwEeu2ogdXEIDvT4Hyfk`, gid `1986365878` | Only the one tab cited by the paper (~317 rows, apparently 2025-era). The per-year CSVs above are more complete |
| `raw/gaps_in_the_record/` | Same Zenodo record | `GapsInTheRecordDataset.csv` = 73 national KIO shutdowns (2022–24) **missing** from IODA's event list, each with an `event_type` (armed conflict / AS-targeted / app-layer / during_ioda_migration …). Notebooks show their KIO↔IODA preprocessing and merge. Their IODA input (`ioda.csv`, `ioda_dataworks.csv`) is **not** public |
| `raw/destination_unreachable/ioda_investigated_outages_cleaned_phase1+2.csv` | https://github.com/InetIntel/internet_outages (Bischof et al., SIGCOMM '23) | 1,704 IODA-investigated outages, 2018–2021, with `Cause` labels. Messy formatting (see NOTES.md) |
| `raw/destination_unreachable/*.ipynb` | Same repo | KIO–IODA merge rule and the shutdown-vs-outage feature analysis |

The notebooks are reference material only. Don't run them from this directory.
