"""Optional offline visual review using matplotlib; no IODA requests."""
import argparse
import csv
from datetime import datetime, timezone
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np

from ioda_signals import SOURCES, iter_series, sha


def records(path):
    with path.open(encoding='utf-8', newline='') as handle:
        return list(csv.DictReader(handle))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report', type=Path, default=Path('data/processed/signal_pilot_v1'))
    parser.add_argument('--cache', type=Path, default=Path('data/raw/ioda_api/pilot_v1'))
    args = parser.parse_args()
    output = args.report / 'plots'
    output.mkdir(parents=True, exist_ok=True)
    selection_path = args.report / 'pilot_selection.csv'
    if not selection_path.exists():
        selection_path = args.report / 'selection.csv'
    pilot = records(selection_path)
    coverage = records(args.report / 'pilot_coverage.csv')
    grid = np.full((len(pilot), len(SOURCES)), np.nan)
    for i, event in enumerate(pilot):
        for j, source in enumerate(SOURCES):
            selected = [r for r in coverage if r['event_id'] == event['event_id'] and r['datasource'] == source]
            if selected and all(r['numeric_coverage_fraction'] for r in selected):
                numerator = sum(int(r['numeric_samples']) for r in selected)
                denominator = sum(int(r['expected_native_samples']) for r in selected)
                grid[i, j] = numerator / denominator if denominator else np.nan
    fig, ax = plt.subplots(figsize=(10, 12), layout='constrained')
    image = ax.imshow(grid, vmin=0, vmax=1, aspect='auto', cmap='YlGnBu')
    ax.set_xticks(range(3), ['BGP', 'Active Probing', 'IBR'])
    labels = [f'{r["year"]} | {r["entity_type"]} {r["entity_code"]} | {r["country"]}' for r in pilot]
    ax.set_yticks(range(len(labels)), labels, fontsize=8)
    ax.set_title('IODA pilot: numeric sample coverage\nLinked dashboard windows + 24 hours on each side')
    fig.colorbar(image, ax=ax, label='Fraction of expected native samples')
    fig.savefig(output / 'coverage.png', dpi=160)
    plt.close(fig)

    # Review one event per scope; choose the lowest-coverage event to expose issues.
    for kind in ('country', 'region', 'asn'):
        indices = [i for i, row in enumerate(pilot) if row['entity_type'] == kind]
        i = min(indices, key=lambda i: np.nanmean(grid[i]) if not np.isnan(grid[i]).all() else -1)
        event = pilot[i]
        fig, axes = plt.subplots(3, 1, figsize=(12, 8), sharex=True, layout='constrained')
        for ax, source in zip(axes, SOURCES):
            selected = [r for r in coverage if r['event_id'] == event['event_id'] and r['datasource'] == source]
            plotted = False
            for record in selected:
                if not record['request_url']:
                    continue
                key = sha(record['request_url'].encode())
                body = (args.cache / (key + '.json')).read_bytes()
                if sha(body) != record['raw_sha256']:
                    raise ValueError('Raw response checksum mismatch')
                payload = json.loads(body)
                for series in iter_series(payload.get('data', [])):
                    if series.get('datasource') != source or str(series.get('entityCode')) != event['entity_code'] or series.get('entityType') != kind:
                        continue
                    times, values = [], []
                    for n, value in enumerate(series['values']):
                        stamp = series['from'] + n * series['step']
                        if int(record['request_from']) <= stamp < int(record['request_until']):
                            times.append(datetime.fromtimestamp(stamp, timezone.utc))
                            values.append(value if isinstance(value, (int, float)) and not isinstance(value, bool) else np.nan)
                    ax.plot(times, values, linewidth=.8, color='#125e83')
                    plotted = True
            if not plotted:
                ax.text(.5, .5, 'No numeric series returned', ha='center', transform=ax.transAxes)
            ax.axvspan(datetime.fromtimestamp(int(event['graph_from']), timezone.utc),
                       datetime.fromtimestamp(int(event['graph_until']), timezone.utc), color='#e5ac37', alpha=.13)
            ax.set_ylabel({'bgp': 'BGP\nVisible /24s', 'ping-slash24': 'Active Probing\nUp /24s', 'merit-nt': 'IBR\nUnique source IPs'}[source])
            ax.grid(alpha=.2)
        axes[-1].xaxis.set_major_formatter(mdates.DateFormatter('%b %d\n%H:%M', tz=timezone.utc))
        axes[-1].set_xlabel('UTC measurement timestamps. Shading = linked dashboard window, not verified outage boundaries.')
        fig.suptitle(f'{event["country"]} | {kind}/{event["entity_code"]} | {event["year"]}\n{event["event_id"]}')
        fig.savefig(output / f'example_{kind}.png', dpi=150)
        plt.close(fig)
    print('Saved coverage heatmap and three raw-signal examples to', output)


if __name__ == '__main__':
    main()
