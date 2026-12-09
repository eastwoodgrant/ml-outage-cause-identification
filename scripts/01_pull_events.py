"""Pull automated IODA country-level outage events, 2022-01-18 -> 2025-12-31, month by month.

Output: data/interim/ioda_events_raw.csv (one row per entity x datasource x method).
Run from the repo root:  .venv/bin/python scripts/01_pull_events.py
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from ioda_client import ROOT, SIGNALS_START, outage_events  # noqa: E402

END = "2026-01-01"


def pull(a: pd.Timestamp, b: pd.Timestamp, failed: list) -> list:
    """Fetch [a, b); on a persistent server error, bisect the window down to ~1 day."""
    try:
        return outage_events(a.to_pydatetime(), b.to_pydatetime(), entity_type="country")
    except RuntimeError:
        if b - a <= pd.Timedelta(days=1):
            failed.append((a, b))
            return []
        mid = a + (b - a) / 2
        return pull(a, mid, failed) + pull(mid, b, failed)


def main():
    months = pd.date_range(SIGNALS_START, END, freq="MS")
    edges = sorted({pd.Timestamp(SIGNALS_START), *months[months > pd.Timestamp(SIGNALS_START)], pd.Timestamp(END)})
    # Known gap: 2023-09-18 19:30 -> 2023-09-22 13:30 UTC returns HTTP 500 even per-day (2026-11-04).
    rows, failed = [], []
    for a, b in zip(edges[:-1], edges[1:]):
        ev = pull(a, b, failed)
        print(f"{a.date()} -> {b.date()}: {len(ev)} events", flush=True)
        rows.extend(ev)
    if failed:
        print(f"\nWARNING: {len(failed)} windows could not be fetched:")
        for a, b in failed:
            print(f"  {a} -> {b}")

    df = pd.DataFrame(rows)
    # Windows overlap at month edges for long events; dedup on identity.
    df = df.drop_duplicates(subset=["location", "start", "duration", "datasource", "method"])
    df["country_code"] = df["location"].str.split("/").str[1]
    df["start_utc"] = pd.to_datetime(df["start"], unit="s", utc=True)
    df["end_utc"] = pd.to_datetime(df["start"] + df["duration"], unit="s", utc=True)
    out = ROOT / "data" / "interim" / "ioda_events_raw.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out, index=False)
    print(f"\n{len(df)} unique events -> {out}")
    print(df.groupby(["datasource", "method"]).size().to_string())


if __name__ == "__main__":
    main()
