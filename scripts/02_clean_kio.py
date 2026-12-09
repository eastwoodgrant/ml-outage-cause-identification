"""Clean and dedupe #KeepItOn 2022-2025 into one table with ISO-2 country codes.

Each yearly KIO file also repeats older shutdowns that were still ongoing, so records are
deduped across years. Output: data/processed/kio_2022_2025.csv
"""
import sys
from pathlib import Path

import pandas as pd
import pycountry

ROOT = Path(__file__).resolve().parents[1]
YEARS = [2022, 2023, 2024, 2025]

# KIO names pycountry's fuzzy search gets wrong or can't resolve.
MANUAL = {
    "Iran (Islamic Republic of)": "IR", "Iran": "IR", "Russia": "RU", "Russian Federation": "RU",
    "Syria": "SY", "Syrian Arab Republic": "SY", "Palestine": "PS", "Palestine, State of": "PS",
    "Myanmar": "MM", "Myanmar/Burma": "MM", "Burma": "MM", "Venezuela": "VE",
    "Tanzania": "TZ", "United Republic of Tanzania": "TZ", "Democratic Republic of the Congo": "CD",
    "DRC": "CD", "Republic of the Congo": "CG", "Congo": "CG", "Turkey": "TR", "Türkiye": "TR",
    "South Korea": "KR", "North Korea": "KP", "Laos": "LA", "Vietnam": "VN", "Bolivia": "BO",
    "Ivory Coast": "CI", "Côte d'Ivoire": "CI", "Cote d'Ivoire": "CI", "Swaziland": "SZ",
    "Eswatini": "SZ", "Kosovo": "XK", "Moldova": "MD", "Gambia": "GM", "The Gambia": "GM",
    "Somaliland": "SO", "Western Sahara": "EH", "Nagorno-Karabakh": "AZ",
    "Congo (Democratic Republic of the)": "CD", "Venezuela (Bolivarian Republic of)": "VE",
    # Single cross-border record; attributed to the first-listed country.
    "Cameroon; Central African Republic": "CM",
}


def to_iso2(name: str):
    if not isinstance(name, str) or not name.strip():
        return None
    name = name.strip()
    if name in MANUAL:
        return MANUAL[name]
    try:
        return pycountry.countries.lookup(name).alpha_2
    except LookupError:
        try:
            return pycountry.countries.search_fuzzy(name)[0].alpha_2
        except LookupError:
            return None


def parse_date(s):
    # KIO dates are m/d/Y; "ongoing"/"unknown"/blank -> NaT
    return pd.to_datetime(s, format="%m/%d/%Y", errors="coerce")


def main():
    frames = []
    for y in YEARS:
        df = pd.read_csv(ROOT / "data" / "raw" / "kio" / f"kio_{y}.csv", dtype=str)
        df["kio_file_year"] = y
        frames.append(df)
    kio = pd.concat(frames, ignore_index=True)

    kio["start"] = parse_date(kio["start_date"])
    kio["end"] = parse_date(kio["end_date"])
    kio["country_code"] = kio["country"].map(to_iso2)

    unresolved = sorted(kio.loc[kio["country_code"].isna(), "country"].dropna().unique())
    if unresolved:
        print("WARNING: unresolved country names:", unresolved, file=sys.stderr)

    key = ["start_date", "country_code", "area_name", "shutdown_type", "affected_network", "shutdown_extent"]
    before = len(kio)
    # Keep the latest file's version of a record (it has the most up-to-date end date).
    kio = kio.sort_values("kio_file_year").drop_duplicates(subset=key, keep="last")
    print(f"dedup across yearly files: {before} -> {len(kio)} records")

    # Keep shutdowns that overlap the public-signal era (2022-01-18+).
    era = pd.Timestamp("2022-01-18")
    kio = kio[(kio["start"] >= era) | (kio["end"].isna() & (kio["start"] >= "2021-01-01")) | (kio["end"] >= era)]

    ext = kio["shutdown_extent"].fillna("")
    kio["full_network"] = ext.str.contains("Full network", case=False)
    kio["service_based"] = ext.str.contains("Service-based", case=False)
    kio["nationwide"] = kio["area_name"].fillna("").str.strip().str.lower().eq("nationwide")

    cols = ["country_code", "country", "start", "end", "area_name", "nationwide", "geo_scope",
            "shutdown_type", "shutdown_extent", "full_network", "service_based", "affected_network",
            "actual_cause", "ordered_by", "election", "violence", "event", "kio_file_year"]
    kio = kio[cols].sort_values(["start", "country_code"]).reset_index(drop=True)
    out = ROOT / "data" / "processed" / "kio_2022_2025.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    kio.to_csv(out, index=False)

    print(f"{len(kio)} records -> {out}")
    print("\nfull-network x nationwide:")
    print(pd.crosstab(kio["full_network"], kio["nationwide"]).to_string())
    fn = kio[kio["full_network"]]
    print("\nfull-network nationwide by start year:")
    print(fn[fn["nationwide"]].groupby(fn["start"].dt.year).size().to_string())


if __name__ == "__main__":
    main()
