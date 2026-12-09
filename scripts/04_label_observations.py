"""Attach validation labels and timing features to the documented-outage feature table.

Input:  data/processed/IODA-outage-features.csv   (Michael's 4,915 observations, 2022+)
        data/raw/investigated_ioda/Investigated IODA outages - Combined.csv  (source records)
        data/processed/kio_2022_2025.csv
Output: data/processed/observations_labeled.csv

Labels (validation only, never clustering inputs):
  doc_cause        documented cause from the source record, spelling normalized
  doc_cause_group  shutdown | conflict | outage | unknown
  kio_match        Destination Unreachable rule (same country, full-network KIO record,
                   start day within [kio.start - 1d, kio.end + 1d or kio.start + 2d]).
                   Country-level rule, so an ASN or region observation matches when its
                   country had a KIO shutdown that day.
  label_shutdown   True  = documented Government-Ordered/Exams, or KIO-matched
                   False = documented non-shutdown, non-conflict cause and no KIO match
                   blank = everything else (unknown / undocumented / conflict)

Timing features (candidate clustering inputs):
  local_start_hour  start hour in the country's local time. Countries spanning several UTC
                    offsets use their first pytz zone and get tz_ambiguous = True.
  recur_24h         another observation on the same entity starts 24 h (+/- 1 h) earlier or later
  n_same_entity_7d  other observations on the same entity starting within +/- 7 days

Data quality:
  overlaps_earlier_record  starts before an earlier record on the same entity ended
                           (likely a duplicate record of one incident; 05 drops these)

Start minute is not used: IODA start times sit on a 5/10-minute grid, so minute mostly
reflects the grid rather than a human-chosen round time.
"""
import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
import pytz

ROOT = Path(__file__).resolve().parents[1]

SHUTDOWN = {"government-ordered", "exams"}
CONFLICT = {"war", "airstrike", "conflict"}
NON_OUTAGE = {"unknown", "unable to find", "unconfirmed"}
CAUSE_FIX = {"cyber attack": "cyberattack"}


def _load_match_kio():
    spec = importlib.util.spec_from_file_location("build_episodes", ROOT / "scripts" / "03_build_episodes.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.match_kio


def cause_group(cause) -> str:
    if pd.isna(cause) or cause in NON_OUTAGE:
        return "unknown"
    if cause in SHUTDOWN:
        return "shutdown"
    if cause in CONFLICT:
        return "conflict"
    return "outage"


def shutdown_label(df: pd.DataFrame, kio_pos: pd.Series) -> pd.Series:
    """True / False / None shutdown label from the documented cause group and a KIO tier.

    Documentation wins when it disagrees with KIO: a documented non-shutdown or conflict
    cause is not overridden by a KIO match. A negative needs a documented non-shutdown cause
    and no KIO match of any tier.
    """
    doc = df["doc_cause_group"]
    pos = (doc == "shutdown") | (kio_pos.to_numpy() & ~doc.isin(["outage", "conflict"]))
    neg = (doc == "outage") & ~df["kio_match"]
    return pd.Series(np.where(pos, True, np.where(neg, False, None)), index=df.index, dtype="object")


def local_time(df: pd.DataFrame) -> pd.DataFrame:
    hours, ambiguous = [], []
    for cc, ts in zip(df["country_code"], df["start_utc"]):
        zones = pytz.country_timezones.get(cc) if isinstance(cc, str) else None
        if not zones:
            hours.append(np.nan)
            ambiguous.append(True)
            continue
        offsets = {pytz.timezone(z).utcoffset(ts.tz_localize(None)) for z in zones}
        hours.append(ts.tz_convert(zones[0]).hour)
        ambiguous.append(len(offsets) > 1)
    return df.assign(local_start_hour=hours, tz_ambiguous=ambiguous)


def recurrence(df: pd.DataFrame) -> pd.DataFrame:
    recur = pd.Series(False, index=df.index)
    n7 = pd.Series(0, index=df.index)
    day, tol, week = 86400, 3600, 7 * 86400
    for _, g in df.groupby(["scope", "ioda_entity_code"]):
        t = g["start_utc"].astype("int64").to_numpy() // 10**9
        diff = np.abs(t[:, None] - t[None, :])
        np.fill_diagonal(diff, -1)
        recur[g.index] = (np.abs(diff - day) <= tol).any(axis=1)
        n7[g.index] = ((diff >= 0) & (diff <= week)).sum(axis=1)
    return df.assign(recur_24h=recur, n_same_entity_7d=n7)


def flag_overlaps(df: pd.DataFrame) -> pd.Series:
    """True when a record starts before an earlier record on the same entity has ended.

    The documentation sometimes holds two records for one incident (e.g. starts 5 minutes
    apart). The earliest record is kept; later overlapping ones are flagged.
    """
    d = df.sort_values(["scope", "ioda_entity_code", "start_utc"])
    prev_end = d.groupby(["scope", "ioda_entity_code"])["end_utc"].transform(lambda s: s.cummax().shift())
    return (d["start_utc"] < prev_end).reindex(df.index)


def main():
    feats = pd.read_csv(ROOT / "data" / "processed" / "IODA-outage-features.csv",
                        parse_dates=["start_utc", "end_utc"])
    src = pd.read_csv(ROOT / "data" / "raw" / "investigated_ioda" / "Investigated IODA outages - Combined.csv")
    kio = pd.read_csv(ROOT / "data" / "processed" / "kio_2022_2025.csv", parse_dates=["start", "end"])

    # source_record counts the header as row 1, so data row i is source_record i + 2.
    rows = src.iloc[feats["source_record"] - 2].reset_index(drop=True)
    # Country names differ in spelling between the two files, so check the join on begin time.
    begin = pd.to_datetime(rows["Begin time"], format="%A, %B %d, %Y, %I:%M:%S %p", errors="coerce")
    same = (begin.dt.tz_localize("UTC").values == feats["start_utc"].values)
    print(f"join check: {same.mean():.1%} of begin times match exactly")
    cause = rows["Cause"].str.strip().str.lower().replace(CAUSE_FIX)
    df = feats.assign(doc_cause=cause.values,
                      doc_confirmation=rows["Confirmation Status"].values)
    df["doc_cause_group"] = df["doc_cause"].map(cause_group)

    df = _load_match_kio()(df, kio)
    df["kio_nationwide"] = df["kio_nationwide"].astype(bool)
    kio_days = (kio["end"] - kio["start"]).dt.days
    df["kio_record_days"] = df["kio_kio_idx"].map(kio_days)
    # The country-level rule over-matches: subnational KIO records (an Indian district, a
    # Ukrainian oblast) and records running for months tag unrelated outages. Strong = a
    # nationwide record lasting <= 30 days (a missing end counts as short).
    df["kio_strong"] = df["kio_match"] & df["kio_nationwide"] & ~(df["kio_record_days"] > 30)

    df["label_shutdown"] = shutdown_label(df, df["kio_strong"])        # main validation label
    df["label_shutdown_loose"] = shutdown_label(df, df["kio_match"])   # sensitivity check

    df = recurrence(local_time(df))
    df["overlaps_earlier_record"] = flag_overlaps(df)
    df["duration_h"] = (df["end_utc"] - df["start_utc"]).dt.total_seconds() / 3600

    out = ROOT / "data" / "processed" / "observations_labeled.csv"
    df.to_csv(out, index=False)

    print(f"wrote {out.relative_to(ROOT)}: {len(df)} rows")
    print("doc_cause_group:", df["doc_cause_group"].value_counts().to_dict())
    print("kio_match:", int(df["kio_match"].sum()), "| nationwide:", int(df["kio_nationwide"].sum()))
    print("kio_strong:", int(df["kio_strong"].sum()))
    print("label_shutdown:", df["label_shutdown"].value_counts(dropna=False).to_dict())
    print("label_shutdown_loose:", df["label_shutdown_loose"].value_counts(dropna=False).to_dict())
    lab = df[df["label_shutdown"].notna()]
    print("labeled by scope:\n", pd.crosstab(lab["scope"], lab["label_shutdown"]))
    print("shutdown countries:", lab.loc[lab["label_shutdown"] == True, "country_code"].value_counts().head(10).to_dict())
    print("recur_24h:", int(df["recur_24h"].sum()), "| tz_ambiguous:", int(df["tz_ambiguous"].sum()),
          "| overlaps_earlier_record:", int(df["overlaps_earlier_record"].sum()))


if __name__ == "__main__":
    main()
