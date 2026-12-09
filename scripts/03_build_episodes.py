"""Merge per-signal IODA events into country-level outage episodes and label them with KIO.

Inputs : data/interim/ioda_events_raw.csv (01), data/processed/kio_2022_2025.csv (02)
Output : data/processed/episodes.csv

Episode rule
  - Network signals only (bgp, ping-slash24, merit-nt), median/multiple methods; sarima is
    dropped, as in the team's documentation tool (ignoreMethods=*.sarima).
  - Per country, intervals that overlap or are within MERGE_GAP of each other merge.
  - n_signals = distinct network datasources in the episode. IODA's documentation bar is a
    drop clearly visible in >=2 signals, so `documented_like` = n_signals >= 2.
  - gtr (Google traffic, sarima-only) is kept as a separate overlap flag, not used to merge.

KIO match (Destination Unreachable rule, NOTES.md)
  same country AND kio.full_network AND kio.start - 1d <= ep.start <= (kio.end + 1d, or
  kio.start + 2d when the end date is missing). Matching is by calendar date (KIO has no
  times), so ep.start is compared at day resolution.
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
NET = ["bgp", "ping-slash24", "merit-nt"]
MERGE_GAP = pd.Timedelta(hours=1)


def build_episodes(ev: pd.DataFrame) -> pd.DataFrame:
    net = ev[ev["datasource"].isin(NET) & (ev["method"] != "sarima")].copy()
    net = net.sort_values(["country_code", "start_utc"])
    eps = []
    for cc, g in net.groupby("country_code", sort=False):
        cur = None
        for r in g.itertuples(index=False):
            if cur is not None and r.start_utc <= cur["end_utc"] + MERGE_GAP:
                cur["end_utc"] = max(cur["end_utc"], r.end_utc)
                cur["sources"].add(r.datasource)
                cur["max_score"] = max(cur["max_score"], r.score)
                cur["n_events"] += 1
            else:
                if cur is not None:
                    eps.append(cur)
                cur = dict(country_code=cc, country_name=r.location_name, start_utc=r.start_utc,
                           end_utc=r.end_utc, sources={r.datasource}, max_score=r.score, n_events=1)
        if cur is not None:
            eps.append(cur)

    df = pd.DataFrame(eps)
    for s in NET:
        df[f"has_{s}"] = df["sources"].map(lambda x, s=s: s in x)
    df["n_signals"] = df["sources"].map(len)
    df["sources"] = df["sources"].map(lambda x: "|".join(sorted(x)))
    df["duration_h"] = (df["end_utc"] - df["start_utc"]).dt.total_seconds() / 3600
    df["documented_like"] = df["n_signals"] >= 2
    return df


def flag_gtr(eps: pd.DataFrame, ev: pd.DataFrame) -> pd.Series:
    gtr = ev[ev["datasource"] == "gtr"]
    by_cc = {cc: g[["start_utc", "end_utc"]].to_numpy() for cc, g in gtr.groupby("country_code")}
    out = []
    for r in eps.itertuples(index=False):
        iv = by_cc.get(r.country_code)
        out.append(bool(iv is not None and ((iv[:, 0] <= r.end_utc) & (iv[:, 1] >= r.start_utc)).any()))
    return pd.Series(out, index=eps.index)


def match_kio(eps: pd.DataFrame, kio: pd.DataFrame) -> pd.DataFrame:
    kio = kio[kio["full_network"]].copy()
    kio["win_lo"] = kio["start"] - pd.Timedelta(days=1)
    kio["win_hi"] = np.where(kio["end"].notna(), kio["end"] + pd.Timedelta(days=1),
                             kio["start"] + pd.Timedelta(days=2))
    kio["win_hi"] = pd.to_datetime(kio["win_hi"])
    kio = kio.reset_index().rename(columns={"index": "kio_idx"})

    ep_day = eps["start_utc"].dt.tz_localize(None).dt.normalize()
    m = eps.assign(ep_day=ep_day).reset_index().merge(kio, on="country_code", how="inner")
    m = m[(m["ep_day"] >= m["win_lo"]) & (m["ep_day"] <= m["win_hi"])]
    # An episode can fall in several KIO windows; prefer nationwide, then the closest start.
    m["start_gap"] = (m["ep_day"] - m["start"]).abs()
    m = m.sort_values(["index", "nationwide", "start_gap"], ascending=[True, False, True])
    best = m.drop_duplicates("index").set_index("index")

    eps = eps.copy()
    eps["kio_match"] = eps.index.isin(best.index)
    eps["kio_nationwide"] = best["nationwide"].reindex(eps.index).fillna(False).astype(bool)
    for c in ["kio_idx", "area_name", "actual_cause", "shutdown_type"]:
        eps[f"kio_{c}"] = best[c].reindex(eps.index)
    return eps


def main():
    ev = pd.read_csv(ROOT / "data" / "interim" / "ioda_events_raw.csv",
                     parse_dates=["start_utc", "end_utc"])
    kio = pd.read_csv(ROOT / "data" / "processed" / "kio_2022_2025.csv", parse_dates=["start", "end"])

    eps = build_episodes(ev)
    eps["gtr_overlap"] = flag_gtr(eps, ev)
    eps = match_kio(eps, kio)
    eps.insert(0, "episode_id", [f"{r.country_code}-{r.start_utc:%Y%m%d%H%M}" for r in eps.itertuples()])

    out = ROOT / "data" / "processed" / "episodes.csv"
    eps.to_csv(out, index=False)

    doc = eps[eps["documented_like"]]
    print(f"{len(eps)} episodes ({eps.country_code.nunique()} countries) -> {out}")
    print(f"documented_like (>=2 signals): {len(doc)}")
    print("\nn_signals distribution:\n" + eps["n_signals"].value_counts().sort_index().to_string())
    print("\nsignal combos among documented_like:\n" + doc["sources"].value_counts().to_string())
    print("\nduration_h quantiles (documented_like):")
    print(doc["duration_h"].quantile([.1, .25, .5, .75, .9, .99]).round(2).to_string())
    print(f"\nKIO-matched: all={eps.kio_match.sum()}  documented_like={doc.kio_match.sum()}  "
          f"(nationwide {doc.kio_nationwide.sum()})")

    # How many full-network KIO records are hit by >=1 documented_like episode?
    fn = kio[kio["full_network"]]
    hit = set(doc.loc[doc.kio_match, "kio_kio_idx"].astype(int))
    for nat in [True, False]:
        sub = fn[fn["nationwide"] == nat]
        print(f"KIO full-network {'nationwide' if nat else 'subnational'}: "
              f"{sub.index.isin(hit).sum()}/{len(sub)} records matched")
    print("\nTop matched countries:\n" + doc[doc.kio_match].country_code.value_counts().head(12).to_string())


if __name__ == "__main__":
    main()
