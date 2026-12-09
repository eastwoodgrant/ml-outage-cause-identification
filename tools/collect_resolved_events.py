"""Collect all newly eligible URL-window events after metadata cleanup."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path

from ioda_signals import Client, aggregate_coverage, collect, make_report, save_json, sha, write_csv


def read_csv(path):
    with path.open(encoding='utf-8', newline='') as handle:
        return list(csv.DictReader(handle))


def newly_eligible(canonical, original):
    previous = {r['event_id']: r['state'] for r in original}
    selected = []
    for row in canonical:
        if row['event_id'] not in previous:
            raise ValueError('Manifest source version mismatch')
        if row['state'] != 'ready_url_window' or previous[row['event_id']] == 'ready_url_window':
            continue
        converted = dict(row)
        converted['year'] = int(row['year'])
        converted['graph_from'] = int(row['graph_from'])
        converted['graph_until'] = int(row['graph_until'])
        converted['country'] = row['country_canonical'] or row['country_raw']
        selected.append(converted)
    return selected


def main(args):
    for source in (args.canonical, args.original):
        if source.resolve().is_relative_to(args.output.resolve()) or source.resolve().is_relative_to(args.cache.resolve()):
            raise ValueError('Input must not be inside output/cache directory')
    digest = json.loads((args.canonical.parent/'summary.json').read_text())['input_sha256']
    original_digest = json.loads((args.original.parent/'configuration.json').read_text())['input_sha256']
    if digest != original_digest:
        raise ValueError('Source dataset checksum differs between manifests')
    canonical = read_csv(args.canonical)
    original = read_csv(args.original)
    selected = newly_eligible(canonical, original)
    if not selected:
        raise ValueError('No newly eligible events')
    args.output.mkdir(parents=True, exist_ok=True)
    write_csv(args.output/'selection.csv', selected, list(selected[0]))
    print('Newly eligible events selected:', len(selected), flush=True)
    client = Client(args.cache, offline=args.offline)
    requests = collect(client, selected, args.output)
    report = make_report(canonical, selected, [], requests, args.output, digest)
    report['cohort'] = 'all_events_newly_eligible_after_metadata_resolution'
    report['historical_probes_repeated'] = False
    save_json(args.output/'summary.json', report)
    save_json(args.output/'configuration.json',
              {'canonical_sha256':sha(args.canonical.read_bytes()),'original_manifest_sha256':sha(args.original.read_bytes()),
               'selection':'ready_url_window in canonical, not ready_url_window in original; all such events',
               'time_basis':'linked graph epochs plus 24 hours each side; not normalized wall times',
               'sources':['bgp','ping-slash24','merit-nt'],'cache_shared_with_original_pilot':True})
    print('Completed:', dict(Counter(r['status'] for r in requests)), 'new HTTP requests:', client.requests, flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--canonical',type=Path,default=Path('data/processed/metadata_v1/canonical_events.csv'))
    parser.add_argument('--original',type=Path,default=Path('data/processed/signal_pilot_v1/retrieval_manifest.csv'))
    parser.add_argument('--cache',type=Path,default=Path('data/raw/ioda_api/pilot_v1'))
    parser.add_argument('--output',type=Path,default=Path('data/processed/signal_metadata_extension_v1'))
    parser.add_argument('--offline',action='store_true')
    main(parser.parse_args())
