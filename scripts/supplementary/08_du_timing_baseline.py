"""Timing-only shutdown-vs-not on Destination Unreachable (2018-21), and transfer to 2022+.

Input:  data/raw/destination_unreachable/ioda_investigated_outages_cleaned_phase1+2.csv
        data/processed/observations_labeled.csv (2022+, from 04_label_observations.py)
Output: data/processed/du_2018_2021.csv
        results/supplementary/timing_baseline_report.md

This historical comparison uses metadata features for the older DU cohort; it does not
establish that every pre-2022 API measurement is unavailable. We use the same four timing
features as the 2022+ table (local start hour sin/cos, 24 h
recurrence on the same entity, log duration) so the two eras can be compared directly:

1. Within DU: leave-one-country-out AUC.
2. Transfer: train on all of DU 2018-21, test on the 2022+ labeled observations.

Labels: Government-Ordered / Exams = shutdown; any other named cause = outage;
blank / Unknown = unlabeled. DU begin and end times are IODA dashboard times, taken as UTC.
"""
import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import LeaveOneGroupOut, cross_val_predict

ROOT = Path(__file__).resolve().parents[2]
DU = ROOT / "data" / "raw" / "destination_unreachable" / "ioda_investigated_outages_cleaned_phase1+2.csv"
SEED = 0

EXTRA_ISO = {
    "Democratic Republic of (DRC)": "CD", "Timor Leste": "TL", "Kyrgyz Republic (Kyrgyzstan)": "KG",
    "Bosnia & Herzegovina": "BA", "United States of America (USA)": "US",
    "Ivory Coast (Cote d'Ivoire)": "CI", "Palestinian Territories": "PS", "Antigua & Barbuda": "AG",
    "Cape Verde": "CV", "Bonaire/Sint Eustatius/Saba": "BQ",
    # "European Union" is not a country; those rows are dropped.
}
TIME_FORMATS = ["%A, %B %d, %Y, %I:%M:%S %p", "%A, %B %d, %Y, %I:%M %p"]
SHUTDOWN = {"Government-Ordered", "Exams"}
UNLABELED = {"Unknown"}


def _load(name, file):
    module_path = ROOT / "scripts" / file
    if file == "06_supervised_baseline.py":
        module_path = ROOT / "scripts" / "supplementary" / file
    spec = importlib.util.spec_from_file_location(name, module_path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def parse_time(s: pd.Series) -> pd.Series:
    s = s.astype("string").str.strip()
    out = pd.Series(pd.NaT, index=s.index, dtype="datetime64[ns]")
    for fmt in TIME_FORMATS:
        missing = out.isna()
        out[missing] = pd.to_datetime(s[missing], format=fmt, errors="coerce")
    # A few rows are "4/3/2020  15:15:00 PM": 24-hour clock with a stray AM/PM.
    missing = out.isna()
    alt = s[missing].str.replace(r"\s+[AP]M$", "", regex=True).str.replace(r"\s+", " ", regex=True)
    out[missing] = pd.to_datetime(alt, format="%m/%d/%Y %H:%M:%S", errors="coerce")
    return out.dt.tz_localize("UTC")


def load_du(kio_mod) -> pd.DataFrame:
    raw = pd.read_csv(DU)
    raw = raw.loc[:, ~raw.columns.str.startswith("Unnamed")]
    raw.columns = [c.strip() for c in raw.columns]
    scope_col = next(c for c in raw.columns if c.startswith("Scope"))

    country = raw["Country"].astype("string").str.strip()
    df = pd.DataFrame({
        "du_id": raw["ID"],
        "country": country,
        "country_code": [EXTRA_ISO.get(c) or kio_mod.to_iso2(c) if isinstance(c, str) else None for c in country],
        "scope": raw[scope_col].astype("string").str.split(" ").str[0].str.lower(),
        "entity": raw[scope_col].astype("string").str.strip(),
        "start_utc": parse_time(raw["Begin time"]),
        "end_utc": parse_time(raw["End time"]),
        "cause": raw["Cause"].astype("string").str.strip(),
    })
    df["label_shutdown"] = np.where(df["cause"].isin(SHUTDOWN), True,
                                    np.where(df["cause"].notna() & ~df["cause"].isin(UNLABELED), False, None))
    df["duration_h"] = (df["end_utc"] - df["start_utc"]).dt.total_seconds() / 3600
    # Entity for recurrence = country + scope string (e.g. "Region (Rangpur)", "AS (12345)").
    df["ioda_entity_code"] = df["country_code"].astype(str) + "|" + df["entity"].astype(str)
    return df


def main():
    lab = _load("label_obs", "04_label_observations.py")
    sup = _load("supervised", "06_supervised_baseline.py")
    cl = _load("cluster", "05_cluster.py")
    kio_mod = _load("clean_kio", "02_clean_kio.py")

    du = load_du(kio_mod)
    n_raw = len(du)
    du = du[du["country_code"].notna() & du["start_utc"].notna() & du["end_utc"].notna()
            & (du["duration_h"] > 0)].reset_index(drop=True)
    du = lab.recurrence(lab.local_time(du))
    du["overlaps_earlier_record"] = lab.flag_overlaps(du)
    du = cl.engineer(du.assign(**{c: np.nan for c in [
        "bgp_relative_drop_pct", "ap_relative_drop_pct", "bgp_deepest_sustained_drop_pct",
        "ap_deepest_sustained_drop_pct", "bgp_longest_drop_minutes", "ap_longest_drop_minutes",
        "bgp_post_event_recovery_pct_of_baseline", "ap_post_event_recovery_pct_of_baseline",
        "bgp_ap_drop_overlap"]}))
    du.to_csv(ROOT / "data" / "processed" / "du_2018_2021.csv", index=False)

    feats = sup.TIMING_ONLY
    du_pop = du[(du["duration_h"] <= cl.MAX_DURATION_H) & ~du["overlaps_earlier_record"]
                & du["label_shutdown"].notna()].dropna(subset=feats)
    new = cl.engineer(pd.read_csv(ROOT / "data" / "processed" / "observations_labeled.csv"))
    new_pop = new[(new["duration_h"] <= cl.MAX_DURATION_H) & ~new["overlaps_earlier_record"]
                  & new["label_shutdown"].notna()].dropna(subset=cl.TIMING)

    rows, coef_rows = [], []
    for scope in ["all", "country"]:
        a = du_pop if scope == "all" else du_pop[du_pop["scope"] == "country"]
        b = new_pop if scope == "all" else new_pop[new_pop["scope"] == "country"]
        Xa, ya, ga = a[feats].to_numpy(float), a["label_shutdown"].astype(bool).to_numpy(), a["country_code"].to_numpy()
        Xb, yb = b[feats].to_numpy(float), b["label_shutdown"].astype(bool).to_numpy()
        for m_name, model in sup.models().items():
            auc, lo, hi = sup.loco_auc_ci(model, Xa, ya, ga)
            p = model.fit(Xa, ya).predict_proba(Xb)[:, 1]
            rows.append({"scope": scope, "model": m_name,
                         "du_n": f"{len(a)} ({int(ya.sum())}/{int((~ya).sum())}, {len(set(ga))} countries)",
                         "du_loco_auc": auc, "du_ci_lo": lo, "du_ci_hi": hi,
                         "transfer_n": f"{len(b)} ({int(yb.sum())}/{int((~yb).sum())})",
                         "transfer_auc_2022plus": roc_auc_score(yb, p)})
            if m_name == "logistic" and scope == "all":
                coef = model[-1].coef_[0]
                coef_rows = [{"feature": f, "std_coef": c} for f, c in zip(feats, coef)]
    res = pd.DataFrame(rows).set_index(["scope", "model"])

    def era_stats(d, name):
        g = d.groupby("label_shutdown")
        return pd.DataFrame({
            "era": name, "label": ["shutdown" if k else "outage" for k in g.groups],
            "n": g.size().to_numpy(),
            "median_duration_h": g["duration_h"].median().to_numpy(),
            "share_start_04_08_local": g["local_start_hour"].apply(lambda h: h.between(4, 7).mean()).to_numpy(),
            "share_recur_24h": g["recur_24h"].mean().to_numpy(),
        }).set_index(["era", "label"])

    report = [
        "# Timing-only baseline: Destination Unreachable 2018-21 and transfer to 2022+\n",
        "Generated by `scripts/supplementary/08_du_timing_baseline.py`. Do not edit by hand.\n",
        f"DU: {n_raw} records; {len(du)} with a country code and parseable positive-duration times; "
        f"{len(du_pop)} labeled after the same population rules as 05/06 (<= {cl.MAX_DURATION_H} h, "
        "no overlapping duplicate). Labels: Government-Ordered/Exams = shutdown, other named cause = outage.\n",
        f"Features (same as `timing only` in 06): {', '.join(f'`{f}`' for f in feats)}.\n",
        "`du_loco_auc`: leave-one-country-out within 2018-21 (95% CI resamples countries). "
        "`transfer_auc_2022plus`: trained on all of 2018-21, tested on the 2022+ strict labels.\n",
        cl.fmt(res, 3) + "\n",
        "## Do the timing signatures hold across eras?\n",
        cl.fmt(pd.concat([era_stats(du_pop, "2018-21 (DU)"), era_stats(new_pop, "2022+ (documented)")]), 2) + "\n",
        "Logistic coefficients on standardized features (all scopes, trained on 2018-21):\n",
        cl.fmt(pd.DataFrame(coef_rows).set_index("feature"), 3) + "\n",
    ]
    report_path = ROOT / "results" / "supplementary" / "timing_baseline_report.md"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text("\n".join(report))
    print(res.round(3).to_string())
    print("wrote results/supplementary/timing_baseline_report.md and data/processed/du_2018_2021.csv")


if __name__ == "__main__":
    main()
