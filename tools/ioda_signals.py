"""Reproducible IODA signal availability pilot; Python standard library only.

Use API URL epochs for collection. Documentation wall times remain unverified.
"""
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import re
import time
import urllib.error
import urllib.parse
import urllib.request

from compare_outages import load, normalize, parse_time, write_csv

BASE = 'https://api.ioda.inetintel.cc.gatech.edu/v2'
SOURCES = ('bgp', 'ping-slash24', 'merit-nt')
NATIVE_STEPS = {'bgp': 300, 'ping-slash24': 600, 'merit-nt': 300}


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def save_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=True) + '\n', encoding='utf-8')


class Client:
    def __init__(self, root, offline=False, pause=1.0, attempts=3):
        self.root = Path(root)
        self.offline = offline
        self.pause = pause
        self.attempts = attempts
        self.requests = 0

    def get(self, path, parameters=None):
        url = BASE + path
        if parameters:
            url += '?' + urllib.parse.urlencode(sorted(parameters.items()))
        key = sha(url.encode())
        body_path = self.root / (key + '.json')
        meta_path = self.root / (key + '.meta.json')
        if body_path.exists() and meta_path.exists():
            body = body_path.read_bytes()
            meta = json.loads(meta_path.read_text())
            if sha(body) != meta['sha256']:
                raise ValueError('Cached response checksum mismatch: ' + key)
            return json.loads(body), meta
        if self.offline:
            raise RuntimeError('Not cached: ' + url)
        self.root.mkdir(parents=True, exist_ok=True)
        failures = []
        for attempt in range(1, self.attempts + 1):
            time.sleep(self.pause)
            try:
                request = urllib.request.Request(url, headers={'User-Agent': 'IODA-research-signal-pilot/1.0'})
                with urllib.request.urlopen(request, timeout=30) as response:
                    body = response.read()
                    headers = dict(response.headers.items())
                    status = response.status
                parsed = json.loads(body)
                if not isinstance(parsed, dict) or parsed.get('error'):
                    raise ValueError('API error payload: ' + str(parsed.get('error') if isinstance(parsed, dict) else parsed)[:300])
                meta = {'url': url, 'retrieved_at_utc': utc_now(), 'http_status': status,
                        'sha256': sha(body), 'bytes': len(body), 'headers': headers,
                        'attempts': attempt, 'previous_failures': failures}
                # Successful raw bytes are never rewritten on subsequent runs.
                body_path.write_bytes(body)
                save_json(meta_path, meta)
                self.requests += 1
                return parsed, meta
            except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
                failures.append({'attempt': attempt, 'at_utc': utc_now(), 'error': str(exc)[:600]})
                save_json(self.root / (key + '.failure.json'), {'url': url, 'failures': failures})
                if isinstance(exc, urllib.error.HTTPError) and 400 <= exc.code < 500 and exc.code not in (408, 429):
                    break
                if attempt < self.attempts:
                    retry_after = exc.headers.get('Retry-After', '') if isinstance(exc, urllib.error.HTTPError) else ''
                    time.sleep(min(30, max(2 ** attempt, int(retry_after) if retry_after.isdigit() else 0)))
        raise RuntimeError('Request failed: ' + url + ': ' + failures[-1]['error'])


def iter_series(value):
    if isinstance(value, list):
        for item in value:
            yield from iter_series(item)
    elif isinstance(value, dict) and isinstance(value.get('values'), list):
        yield value


def analyze(payload, source, entity_type, entity_code, start, end):
    if payload.get('error'):
        raise ValueError('API error payload')
    if not isinstance(payload.get('data'), list):
        raise ValueError('Unexpected signal data schema')
    returned = list(iter_series(payload['data']))
    series = [s for s in returned
              if s.get('datasource') == source and s.get('entityType') == entity_type
              and str(s.get('entityCode')) == str(entity_code)]
    expected_step = NATIVE_STEPS[source]
    numeric, observed = set(), Counter()
    nulls = invalid = out_of_window = 0
    steps, native_steps, subtypes = set(), set(), set()
    for item in series:
        step = item.get('step')
        if not isinstance(step, (int, float)) or step <= 0 or not math.isfinite(step):
            raise ValueError('Invalid series step')
        steps.add(step)
        native_steps.add(item.get('nativeStep', expected_step))
        subtypes.add(str(item.get('subtype', '')))
        for i, value in enumerate(item['values']):
            stamp = item['from'] + i * step
            if not start <= stamp < end:
                out_of_window += 1
                continue
            observed[stamp] += 1
            if value is None:
                nulls += 1
            elif isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value):
                numeric.add(stamp)
            else:
                invalid += 1
    # Count on the native grid, even if an API response has been downsampled.
    expected = math.ceil((end - start) / expected_step)
    fraction = min(1.0, len(numeric) / expected) if expected else 0
    downsampled = any(s > expected_step for s in steps)
    if returned and not series:
        raise ValueError('Returned series does not match requested entity/datasource')
    if not series:
        status = 'empty_response'
    elif not numeric:
        status = 'no_numeric_samples'
    elif downsampled or invalid or len(subtypes) > 1 or any(n > 1 for n in observed.values()) or native_steps != {expected_step}:
        status = 'needs_review'
    elif fraction >= .95:
        status = 'covered'
    else:
        status = 'partial'
    return {'status': status, 'series_count': len(series), 'numeric_samples': len(numeric),
            'expected_native_samples': expected, 'numeric_coverage_fraction': round(fraction, 6),
            'null_values': nulls, 'invalid_values': invalid,
            'duplicate_timestamps': sum(n - 1 for n in observed.values()),
            'out_of_window_values': out_of_window, 'steps': ';'.join(map(str, sorted(steps))),
            'native_steps': ';'.join(map(str, sorted(native_steps))), 'downsampled': downsampled,
            'first_numeric_epoch': min(numeric) if numeric else '',
            'last_numeric_epoch': max(numeric) if numeric else ''}


def url_details(value):
    parsed = urllib.parse.urlparse(value.strip())
    if parsed.hostname not in ('ioda.inetintel.cc.gatech.edu', 'ioda.caida.org', 'internal.ioda.inetintel.cc.gatech.edu'):
        return None
    match = re.fullmatch(r'/(country|region|asn)/([A-Za-z0-9_-]+)/?', parsed.path)
    params = urllib.parse.parse_qs(parsed.query)
    try:
        start, end = int(params['from'][0]), int(params['until'][0])
    except (KeyError, ValueError):
        return None
    # Legacy Grafana epochs are milliseconds. Only use them as window provenance.
    if start > 10**11 and end > 10**11:
        start, end = start // 1000, end // 1000
    if not 0 < start < end < 4102444800:
        return None
    return {'entity_type': match[1] if match else '', 'entity_code': match[2] if match else '',
            'graph_from': start, 'graph_until': end}


def expected_scope(scope):
    scope = normalize(scope)
    if scope.startswith('region'):
        return 'region'
    if scope in ('as', 'asn') or scope.startswith('as '):
        return 'asn'
    if scope.startswith('country'):
        return 'country'
    return ''


def manifest_rows(rows, digest, countries):
    country_names = {normalize(r['name']): r['code'] for r in countries}
    result = []
    for row in rows:
        start, ss = parse_time(row.get('begin time'))
        end, es = parse_time(row.get('end time'))
        flags = []
        if ss != 'parsed':
            flags.append('begin_' + ss)
        if es != 'parsed':
            flags.append('end_' + es)
        if start and end and end < start:
            flags.append('end_before_begin')
        details = url_details(row.get('ioda url', '')) or url_details(row.get('grafana urls', ''))
        scope = expected_scope(row.get('scope', ''))
        entity_type = details['entity_type'] if details else ''
        entity_code = details['entity_code'] if details else ''
        entity_basis = 'ioda_url' if entity_type else ''
        if not entity_type and scope == 'country':
            entity_code = country_names.get(normalize(row.get('country')), '')
            entity_type = 'country' if entity_code else ''
            entity_basis = 'country_metadata_exact_name' if entity_code else ''
        if not entity_type and scope == 'asn':
            asns = set(re.findall(r'\bAS(\d+)\b', row.get('as', ''), re.I))
            if len(asns) == 1:
                entity_type, entity_code = 'asn', next(iter(asns))
                entity_basis = 'documented_asn'
        if scope and entity_type and scope != entity_type:
            flags.append('entity_scope_conflict')
        if not entity_code:
            flags.append('unresolved_entity')
        if not details:
            flags.append('no_absolute_url_window')
        if details and details['graph_until'] - details['graph_from'] > 7 * 86400:
            flags.append('graph_window_over_7_days')
        if details and start and abs(details['graph_from'] - int(start.replace(tzinfo=timezone.utc).timestamp())) > 8 * 86400:
            # Diagnostic only: this comparison does NOT establish the CSV timezone.
            flags.append('graph_and_documented_dates_far_apart')
        state = 'ready_url_window' if details and entity_code and not flags else 'needs_metadata_review'
        year = start.year if start else ''
        if state == 'ready_url_window' and year and year < 2022:
            state = 'pre2022_hold_for_coverage'
        event_id = f'{digest[:12]}-r{row["_record"]}'
        result.append({'event_id': event_id, 'source_record': row['_record'], 'source_id': row.get('id', ''),
                       'year': year, 'country': row.get('country', ''), 'scope': row.get('scope', ''),
                       'entity_type': entity_type, 'entity_code': entity_code, 'entity_basis': entity_basis,
                       'documented_begin': row.get('begin time', ''), 'documented_end': row.get('end time', ''),
                       'documented_timezone': 'unverified', 'ioda_url': row.get('ioda url', ''),
                       'graph_from': details['graph_from'] if details else '',
                       'graph_until': details['graph_until'] if details else '',
                       'duration_hours': (end-start).total_seconds()/3600 if start and end else '',
                       'state': state, 'flags': ';'.join(flags)})
    return result


def select_pilot(manifest, size=36):
    eligible = [r for r in manifest if r['state'] == 'ready_url_window' and r['year'] in (2022, 2023, 2024)]
    buckets = defaultdict(list)
    for row in eligible:
        buckets[(row['year'], row['entity_type'])].append(row)
    selected, seen_windows, country_counts = [], set(), Counter()
    def rank(row):
        return hashlib.sha256(row['event_id'].encode()).hexdigest()
    for rows in buckets.values():
        rows.sort(key=rank)
    # Round robin year x scope; prefer new countries and varied duration bins.
    duration_counts = Counter()
    while len(selected) < size:
        added = False
        for bucket in sorted(buckets):
            choices = [r for r in buckets[bucket] if (r['entity_type'], r['entity_code'], r['graph_from'], r['graph_until']) not in seen_windows]
            if not choices:
                continue
            def preference(row):
                duration_bin = 'short' if row['duration_hours'] <= 1 else 'medium' if row['duration_hours'] <= 12 else 'long'
                return country_counts[row['country']], duration_counts[duration_bin], rank(row)
            chosen = min(choices, key=preference)
            selected.append(chosen)
            seen_windows.add((chosen['entity_type'], chosen['entity_code'], chosen['graph_from'], chosen['graph_until']))
            country_counts[chosen['country']] += 1
            duration_counts['short' if chosen['duration_hours'] <= 1 else 'medium' if chosen['duration_hours'] <= 12 else 'long'] += 1
            added = True
            if len(selected) == size:
                break
        if not added:
            break
    return selected


QUALITY_FIELDS = ['status', 'series_count', 'numeric_samples', 'expected_native_samples', 'numeric_coverage_fraction',
                  'null_values', 'invalid_values', 'duplicate_timestamps', 'out_of_window_values', 'steps', 'native_steps',
                  'downsampled', 'first_numeric_epoch', 'last_numeric_epoch']
COVERAGE_FIELDS = ['event_id', 'year', 'country', 'entity_type', 'entity_code', 'datasource', 'request_from', 'request_until',
                   'window_basis', 'raw_sha256', 'request_url', 'error'] + QUALITY_FIELDS


def fetch_window(client, event, source, start, end, basis):
    record = {k: event.get(k, '') for k in ('event_id', 'year', 'country', 'entity_type', 'entity_code')}
    record.update({'datasource': source, 'request_from': start, 'request_until': end, 'window_basis': basis,
                   'error': '', 'request_url': '', 'raw_sha256': ''})
    try:
        payload, meta = client.get(f'/signals/raw/{event["entity_type"]}/{event["entity_code"]}',
                                   {'from': start, 'until': end, 'datasource': source, 'maxPoints': 10000})
        record.update({'request_url': meta['url'], 'raw_sha256': meta['sha256']})
        record.update(analyze(payload, source, event['entity_type'], event['entity_code'], start, end))
    except (RuntimeError, ValueError, KeyError, TypeError) as exc:
        record.update({'status': 'request_failed', 'error': str(exc)})
    return record


def probes(client, output):
    dates = ('2019-06-01', '2021-06-01', '2022-01-01', '2022-01-17', '2022-01-18', '2022-06-01', '2023-06-01', '2024-06-01')
    records = []
    for code in ('US', 'IR'):
        for date in dates:
            start = int(datetime.fromisoformat(date).replace(tzinfo=timezone.utc).timestamp())
            event = {'event_id': f'coverage-{code}-{date}', 'year': int(date[:4]), 'country': code,
                     'entity_type': 'country', 'entity_code': code}
            for source in SOURCES:
                records.append(fetch_window(client, event, source, start, start+86400, 'explicit_utc_probe'))
                write_csv(output / 'historical_probes.csv', records, COVERAGE_FIELDS)
            print('Historical probe:', code, date, [r['status'] for r in records[-3:]], flush=True)
    return records


def collect(client, pilot, output):
    records = []
    for i, event in enumerate(pilot, 1):
        # Padding is relative to the absolute graph window, not inferred outage boundaries.
        start, end = event['graph_from']-86400, event['graph_until']+86400
        # Chunk long graph windows to keep native-resolution request sizes modest.
        for source in SOURCES:
            for chunk_start in range(start, end, 7 * 86400):
                chunk_end = min(end, chunk_start + 7 * 86400)
                records.append(fetch_window(client, event, source, chunk_start, chunk_end, 'url_window_plus_24h_each_side'))
                write_csv(output / 'pilot_coverage.csv', records, COVERAGE_FIELDS)
        print(f'Pilot event {i}/{len(pilot)}:', event['event_id'], event['year'], event['entity_type'], event['country'], flush=True)
    return records


def aggregate_coverage(records):
    groups = defaultdict(list)
    for record in records:
        groups[(record['event_id'], record['datasource'])].append(record)
    result = []
    for (event_id, source), group in groups.items():
        total = sum(r['request_until'] - r['request_from'] for r in group)
        expected = sum(math.ceil((r['request_until']-r['request_from'])/NATIVE_STEPS[source]) for r in group)
        numeric = sum(r.get('numeric_samples', 0) for r in group)
        statuses = Counter(r['status'] for r in group)
        if all(r['status'] == 'covered' for r in group):
            status = 'covered'
        elif statuses['request_failed']:
            status = 'partial_with_failure' if numeric else 'request_failed'
        elif statuses['needs_review']:
            status = 'needs_review'
        elif numeric:
            status = 'partial'
        elif statuses['no_numeric_samples']:
            status = 'no_numeric_samples'
        else:
            status = 'empty_response'
        result.append({'event_id': event_id, 'year': group[0]['year'], 'country': group[0]['country'],
                       'entity_type': group[0]['entity_type'], 'entity_code': group[0]['entity_code'],
                       'datasource': source, 'status': status, 'request_count': len(group),
                       'requested_hours': total/3600, 'numeric_samples': numeric, 'expected_native_samples': expected,
                       'numeric_coverage_fraction': round(numeric/expected, 6) if expected else 0,
                       'request_failures': statuses['request_failed']})
    return result


def make_report(manifest, pilot, historical, coverage, output, digest):
    aggregated = aggregate_coverage(coverage)
    if aggregated:
        write_csv(output / 'event_signal_coverage.csv', aggregated, list(aggregated[0]))
    by_event = defaultdict(list)
    for row in coverage:
        by_event[row['event_id']].append(row)
    all_three = sum(all(any(r['datasource'] == source and r['numeric_samples'] > 0 for r in records if 'numeric_samples' in r)
                        for source in SOURCES) for records in by_event.values())
    all_covered = sum(all(r['status'] == 'covered' for r in records) and set(r['datasource'] for r in records) == set(SOURCES)
                      for records in by_event.values())
    report = {'input_sha256': digest, 'manifest_rows': len(manifest), 'manifest_states': dict(Counter(r['state'] for r in manifest)),
              'manifest_year_counts': dict(Counter(str(r['year']) for r in manifest)),
              'pilot_events': len(pilot), 'pilot_country_label_count': len(set(r['country'] for r in pilot)),
              'pilot_year_scope_counts': dict(Counter(f'{r["year"]}/{r["entity_type"]}' for r in pilot)),
              'historical_requests': len(historical), 'historical_status_counts': dict(Counter(r['status'] for r in historical)),
              'pilot_requests': len(coverage), 'pilot_status_counts': dict(Counter(r['status'] for r in coverage)),
              'event_signal_status_counts': dict(Counter(r['status'] for r in aggregated)),
              'events_with_numeric_samples_all_three': all_three, 'events_all_windows_95pct_covered': all_covered,
              'limitations': ['Coverage describes these entities and dates only; empty responses do not establish universal unavailability.',
                              'Event wall-time timezone is unverified. Collections use linked graph epochs plus padding.',
                              'No outage boundaries, baselines, recoveries, or clustering features are established by coverage alone.',
                              'Pilot selection excludes unresolved/invalid metadata and is not a representative population estimate.',
                              'No raw CSV records were changed or removed.']}
    save_json(output / 'summary.json', report)
    grouped = []
    for label, records in [('historical', historical), ('pilot', coverage)]:
        counts = Counter((r['year'], r['entity_type'], r['datasource'], r['status']) for r in records)
        grouped.extend({'collection': label, 'year': year, 'entity_type': kind, 'datasource': source, 'status': status, 'requests': n}
                       for (year, kind, source, status), n in sorted(counts.items()))
    write_csv(output / 'coverage_by_year_scope_signal.csv', grouped, ['collection', 'year', 'entity_type', 'datasource', 'status', 'requests'])
    return report


def run(args):
    source = args.input.resolve()
    cache = args.cache.resolve()
    output = args.output.resolve()
    if source.is_relative_to(output) or source.is_relative_to(cache):
        raise ValueError('Input must not be inside cache/report directories')
    output.mkdir(parents=True, exist_ok=True)
    client = Client(cache, offline=args.offline, pause=args.pause)
    countries, _ = client.get('/entities/query', {'entityType': 'country', 'limit': 500})
    sources, _ = client.get('/datasources/')
    if not set(SOURCES).issubset({r['datasource'] for r in sources['data']}):
        raise ValueError('Required sources absent from live metadata')
    rows, _ = load(source)
    digest = sha(source.read_bytes())
    manifest = manifest_rows(rows, digest, countries['data'])
    write_csv(output / 'retrieval_manifest.csv', manifest, list(manifest[0]))
    pilot = select_pilot(manifest, args.pilot_size)
    write_csv(output / 'pilot_selection.csv', pilot, list(manifest[0]))
    save_json(output / 'configuration.json', {'schema_version': 1, 'input_sha256': digest, 'api_base': BASE,
              'sources': SOURCES, 'pilot_size': args.pilot_size, 'padding_hours': 24, 'maxPoints': 10000,
              'maximum_chunk_days': 7, 'minimum_inter_request_seconds': args.pause, 'maximum_attempts': 3,
              'selection': 'deterministic year/scope round robin with country/duration diversity',
              'time_basis': 'absolute IODA URL epochs; CSV timezone unverified'})
    print('Manifest ready:', dict(Counter(r['state'] for r in manifest)), 'Pilot events:', len(pilot), flush=True)
    historical = probes(client, output)
    coverage = collect(client, pilot, output)
    report = make_report(manifest, pilot, historical, coverage, output, digest)
    print(json.dumps(report, indent=2), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, default=Path('data/raw/investigated_ioda/Investigated IODA outages - Combined.csv'))
    parser.add_argument('--cache', type=Path, default=Path('data/raw/ioda_api/pilot_v1'))
    parser.add_argument('--output', type=Path, default=Path('data/processed/signal_pilot_v1'))
    parser.add_argument('--pilot-size', type=int, default=36)
    parser.add_argument('--pause', type=float, default=1.0)
    parser.add_argument('--offline', action='store_true')
    options = parser.parse_args()
    if not 1 <= options.pilot_size <= 200 or options.pause < .5:
        parser.error('Pilot size must be 1..200 and pause must be at least 0.5 seconds')
    run(options)
