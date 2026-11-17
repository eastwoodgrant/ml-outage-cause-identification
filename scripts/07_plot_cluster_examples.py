"""Plot typical BGP / Active Probing traces for each country-scope cluster.

Input:  data/processed/observations_labeled.csv, data/processed/clusters.csv
Output: results/figures/cluster_examples_shape_country_{typical,labeled}.png
        results/cluster_examples.csv  (the plotted events)

For each cluster in `cluster_shape_country`, picks the observations closest to the cluster
centroid in the same scaled feature space 05_cluster.py uses, preferring different
countries: once among all members ("typical") and once among labeled members only ("labeled"). It pulls raw signals from the IODA API (cached in data/cache/) for 12 h before
to 12 h after the documented window and plots each signal as % of its pre-event median.
"""
import importlib.util
from pathlib import Path
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import ioda_client  # noqa: E402

RUN = "shape_country"
PER_CLUSTER = 3
PAD = pd.Timedelta(hours=12)
SIGNALS = {"bgp": ("BGP", "#2a78d6"), "ping-slash24": ("Active Probing", "#eb6834")}  # validated palette, as in 10


def _cluster_module():
    spec = importlib.util.spec_from_file_location("cluster", ROOT / "scripts" / "05_cluster.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def pick_examples(data, X, clusters, per_cluster, labeled_only=False) -> pd.DataFrame:
    picks = []
    for c in sorted(np.unique(clusters)):
        members = np.flatnonzero(clusters == c)
        centroid = X[members].mean(axis=0)
        idx = members[data.loc[members, "label_shutdown"].notna().to_numpy()] if labeled_only else members
        if len(idx) == 0:
            continue
        dist = np.linalg.norm(X[idx] - centroid, axis=1)
        order = idx[np.argsort(dist)]
        chosen, seen = [], set()
        for i in order:  # nearest first, one per country, then fill
            if data.loc[i, "country_code"] not in seen:
                chosen.append(i)
                seen.add(data.loc[i, "country_code"])
            if len(chosen) == per_cluster:
                break
        for i in order:
            if len(chosen) == per_cluster:
                break
            if i not in chosen:
                chosen.append(i)
        picks += [(c, rank, i) for rank, i in enumerate(chosen)]
    rows = data.loc[[i for _, _, i in picks]].copy()
    rows["cluster"] = [c for c, _, _ in picks]
    rows["rank"] = [r for _, r, _ in picks]
    return rows


def series(entity_code, start, end) -> dict:
    out = {}
    for s in ioda_client.raw_signals("country", entity_code, start - PAD, end + PAD, max_points=5000):
        if s.get("datasource") in SIGNALS and s.get("values"):
            t = pd.to_datetime(s["from"] + s["step"] * np.arange(len(s["values"])), unit="s", utc=True)
            out[s["datasource"]] = pd.Series(pd.to_numeric(pd.Series(s["values"]), errors="coerce").to_numpy(), index=t)
    return out


def cluster_title(table_row, c) -> str:
    lab, shut = int(table_row["labeled"]), int(table_row["shutdowns"])
    return f"C{c}  n={int(table_row['n'])}  labeled: {shut} shutdown / {lab - shut} outage"


def main():
    cl = _cluster_module()
    obs = cl.engineer(pd.read_csv(ROOT / "data" / "processed" / "observations_labeled.csv",
                                  parse_dates=["start_utc", "end_utc"]))
    clusters = pd.read_csv(ROOT / "data" / "processed" / "clusters.csv")
    data = obs.merge(clusters[["event_id", f"cluster_{RUN}"]], on="event_id")
    data = data[data[f"cluster_{RUN}"].notna()].reset_index(drop=True)
    labels = data[f"cluster_{RUN}"].astype(int).to_numpy()
    X = cl.scale(data, cl.SHAPE)
    table = cl.cluster_table(data, labels, cl.SHAPE)

    figs = {
        "typical": (pick_examples(data, X, labels, PER_CLUSTER),
                    "Typical outages per country-scope cluster (nearest the centroid)"),
        "labeled": (pick_examples(data, X, labels, PER_CLUSTER, labeled_only=True),
                    "Labeled outages per country-scope cluster (nearest the centroid)"),
    }
    frames = []
    for kind, (ex, title) in figs.items():
        out = ROOT / "results" / "figures" / f"cluster_examples_{RUN}_{kind}.png"
        plot(ex, table, title, out)
        frames.append(ex.assign(figure=kind))
        print(f"wrote {out.relative_to(ROOT)}")
    pd.concat(frames)[["figure", "cluster", "rank", "event_id", "country_code", "start_utc", "end_utc",
                       "label_shutdown", "doc_cause", "kio_actual_cause"]].to_csv(
        ROOT / "results" / "cluster_examples.csv", index=False)
    print("wrote results/cluster_examples.csv")


def plot(ex, table, title, out):
    ks = sorted(table.index)
    fig, axes = plt.subplots(len(ks), PER_CLUSTER, figsize=(4.2 * PER_CLUSTER, 2.4 * len(ks)),
                             sharey=True, squeeze=False)
    for r, c in enumerate(ks):
        axes[r, 0].annotate(cluster_title(table.loc[c], c), xy=(0, 1.18), xycoords="axes fraction",
                            fontsize=10, fontweight="bold")
        rows = ex[ex["cluster"] == c]
        for rank in range(len(rows), PER_CLUSTER):
            axes[r, rank].text(0.5, 0.5, "no labeled example", ha="center", va="center",
                               transform=axes[r, rank].transAxes, color="0.5", fontsize=8)
        for _, e in rows.iterrows():
            ax = axes[r, e["rank"]]
            sig = series(e["country_code"], e["start_utc"], e["end_utc"])
            for ds, (name, color) in SIGNALS.items():
                s = sig.get(ds)
                if s is None or s.empty:
                    continue
                base = s[s.index < e["start_utc"]].median()
                if base and base > 0:
                    hours = (s.index - e["start_utc"]).total_seconds() / 3600
                    ax.plot(hours, 100 * s.to_numpy() / base, color=color, lw=1.2, label=name)
            ax.axvspan(0, e["duration_h"], color="0.85", zorder=0)
            lbl = {True: "shutdown", False: "outage"}.get(e["label_shutdown"], "unlabeled")
            cause = e["doc_cause"] if isinstance(e["doc_cause"], str) else e["kio_actual_cause"]
            cause = f": {cause}" if isinstance(cause, str) and lbl != "unlabeled" else ""
            ax.set_title(f"{e['country_code']} {e['start_utc']:%Y-%m-%d %H:%M} UTC ({lbl}{cause})", fontsize=8)
    for ax in axes.flat:
        ax.set_ylim(-5, 125)
        ax.axhline(100, color="0.6", lw=0.6, ls=":")
        ax.tick_params(labelsize=7)
    for ax in axes[-1]:
        ax.set_xlabel("hours from documented start", fontsize=8)
    for ax in axes[:, 0]:
        ax.set_ylabel("% of pre-event median", fontsize=8)
    axes[0, -1].legend(fontsize=7, loc="lower right")
    fig.suptitle(f"{title}; grey = documented window", fontsize=12)
    fig.tight_layout(rect=(0, 0, 1, 0.97), h_pad=2.5)
    fig.savefig(out, dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    main()
