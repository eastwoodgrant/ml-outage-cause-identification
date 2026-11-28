"""Demo: describe one documented outage the way the project would.

Usage:
  .venv/bin/python scripts/11_demo.py --event 612072a4abaf-r3658
  .venv/bin/python scripts/11_demo.py --country IQ --date 2023-06-21
  .venv/bin/python scripts/11_demo.py --slides     # the three cards used in the deck

For the chosen outage it prints and plots:
  1. its real BGP / Active Probing trace (IODA API, cached),
  2. its signature cluster (country-scope Ward, k = 5, as in 05_cluster.py),
  3. a shutdown probability from the timing-only logistic model, trained on labeled
     country-level outages from **every other country** (so the model has never seen
     this country, as in the leave-one-country-out evaluation),
  4. its label (documented cause / #KeepItOn), revealed last.

Output: results/figures/demo/<event_id>.png
"""
import argparse
import importlib.util
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.cluster.hierarchy import fcluster, linkage
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "figures" / "demo"
K = 5
SLIDE_EVENTS = {
    "612072a4abaf-r3658": "Iraq, documented exam shutdown",
    "612072a4abaf-r3856": "Egypt, documented cable cut",
    "612072a4abaf-r1890": "Chad, unlabeled",
}
SURFACE, INK, INK_2, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#e4e3df"
BLUE, ORANGE = "#2a78d6", "#eb6834"


def _load(name, file):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / file)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def signature_name(med: pd.Series, n: int) -> str:
    """Name a country-scope cluster from its median drops (matches NOTES.md)."""
    if n < 10:
        return "Outlasts the documented window"
    if med["bgp_drop"] >= 80:
        return "Total blackout"
    if med["ap_drop"] < 12:
        return "Barely visible"
    if med["bgp_drop"] >= 15:
        return "Partial step cut"
    return "Active Probing–only dip"


def build(cl, sup):
    obs = cl.engineer(pd.read_csv(ROOT / "data" / "processed" / "observations_labeled.csv",
                                  parse_dates=["start_utc", "end_utc"]))
    pop = obs[(obs["duration_h"] <= cl.MAX_DURATION_H) & ~obs["overlaps_earlier_record"]].dropna(subset=cl.TIMING)
    country = pop[pop["scope"] == "country"].reset_index(drop=True)
    labels = fcluster(linkage(cl.scale(country, cl.SHAPE), method="ward"), K, criterion="maxclust")
    country["cluster"] = labels
    g = country.groupby("cluster")
    names = {c: signature_name(g.get_group(c)[["bgp_drop", "ap_drop"]].median(), len(g.get_group(c)))
             for c in g.groups}
    country["signature"] = country["cluster"].map(names)
    return obs, country


def shutdown_probability(sup, country, row) -> float:
    train = country[country["label_shutdown"].notna() & (country["country_code"] != row["country_code"])]
    model = make_pipeline(StandardScaler(), LogisticRegression(class_weight="balanced", max_iter=2000))
    model.fit(train[sup.TIMING_ONLY].to_numpy(float), train["label_shutdown"].astype(bool))
    return float(model.predict_proba(row[sup.TIMING_ONLY].to_numpy(float)[None, :])[0, 1])


def label_text(row) -> str:
    if isinstance(row.get("doc_cause"), str):
        return f"documented: {row['doc_cause']}"
    if row.get("kio_strong"):
        return f"#KeepItOn: {row.get('kio_actual_cause') or 'shutdown'}"
    return "none (undocumented)"


def card(ex, row, sig, p, title):
    fig = plt.figure(figsize=(10, 4.2), facecolor=SURFACE)
    ax = fig.add_axes([0.06, 0.16, 0.56, 0.68], facecolor=SURFACE)
    for ds, (name, color) in {"bgp": ("BGP", BLUE), "ping-slash24": ("Active Probing", ORANGE)}.items():
        s = sig.get(ds)
        if s is None or s.empty:
            continue
        base = s[s.index < row["start_utc"]].median()
        hours = (s.index - row["start_utc"]).total_seconds() / 3600
        ax.plot(hours, 100 * s.to_numpy() / base, color=color, lw=2, label=name)
    ax.axvspan(0, row["duration_h"], color="#ecebe7", zorder=0)
    ax.axhline(100, color=INK_2, lw=0.6, ls=":")
    ax.set_ylim(-5, 125)
    ax.set_xlabel("hours from documented start", color=INK_2)
    ax.set_ylabel("% of pre-event median", color=INK_2)
    for sp in ["top", "right"]:
        ax.spines[sp].set_visible(False)
    for sp in ["left", "bottom"]:
        ax.spines[sp].set_color(GRID)
    ax.tick_params(colors=INK_2)
    ax.grid(color=GRID, lw=0.8)
    ax.legend(frameon=False, loc="lower left")
    fig.text(0.06, 0.92, title, fontsize=14, fontweight="bold", color=INK)
    fig.text(0.06, 0.865, f"{row['country']} · {row['start_utc']:%Y-%m-%d %H:%M} UTC · "
             f"{int(row['local_start_hour'])}:00 local · {row['duration_h']:.1f} h",
             fontsize=10, color=INK_2)

    x = 0.67
    rows = [
        ("1  Signature cluster", ex["signature"], None),
        ("2  Timing", f"{int(row['local_start_hour']):02d}:00 local · "
                      f"{'recurs daily' if row['recur_24h'] else 'no daily repeat'}", None),
        ("3  Shutdown probability", f"{p:.0%}", f"timing model trained without {row['country']}"),
        ("4  Label (revealed last)", label_text(row), None),
    ]
    y = 0.79
    for head, value, note in rows:
        fig.text(x, y, head, fontsize=10, color=INK_2)
        fig.text(x + 0.018, y - 0.055, value, fontsize=12, fontweight="bold", color=INK)
        if note:
            fig.text(x + 0.018, y - 0.1, note, fontsize=9, color=INK_2)
        y -= 0.19
    return fig


def run(event_id, title, cl, sup, plots, obs, country):
    row = obs.set_index("event_id").loc[event_id]
    row = row.copy()
    row["event_id"] = event_id
    in_country = country.set_index("event_id")
    if event_id not in in_country.index:
        raise SystemExit(f"{event_id} is not in the country-scope clustering population "
                         f"(scope = {row['scope']}); the demo covers country-level outages.")
    ex = in_country.loc[event_id]
    p = shutdown_probability(sup, country, row)
    sig = plots.series(row["country_code"], row["start_utc"], row["end_utc"])
    fig = card(ex, row, sig, p, title)
    OUT.mkdir(parents=True, exist_ok=True)
    out = OUT / f"{event_id}.png"
    fig.savefig(out, dpi=200, facecolor=SURFACE)
    plt.close(fig)
    print(f"{title}\n  signature: {ex['signature']}\n  start: {int(row['local_start_hour']):02d}:00 local,"
          f" recur_24h={bool(row['recur_24h'])}, duration {row['duration_h']:.1f} h\n"
          f"  shutdown probability (model never saw {row['country_code']}): {p:.0%}\n"
          f"  label: {label_text(row)}\n  wrote {out.relative_to(ROOT)}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--event")
    ap.add_argument("--country")
    ap.add_argument("--date", help="YYYY-MM-DD (UTC); with --country picks the first country-scope outage that day")
    ap.add_argument("--slides", action="store_true")
    args = ap.parse_args()

    cl, sup, plots = _load("cluster", "05_cluster.py"), _load("sup", "06_supervised_baseline.py"), \
        _load("plots", "07_plot_cluster_examples.py")
    obs, country = build(cl, sup)

    if args.slides:
        for e, t in SLIDE_EVENTS.items():
            run(e, t, cl, sup, plots, obs, country)
        return
    event = args.event
    if not event:
        day = country[(country["country_code"] == args.country)
                      & (country["start_utc"].dt.strftime("%Y-%m-%d") == args.date)]
        if day.empty:
            raise SystemExit(f"No country-scope outage for {args.country} on {args.date}.")
        event = day.sort_values("start_utc")["event_id"].iloc[0]
    run(event, "Demo outage", cl, sup, plots, obs, country)


if __name__ == "__main__":
    main()
