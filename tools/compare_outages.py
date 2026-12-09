"""Compare outage documentation without modifying inputs. Python standard library only."""
import argparse
from collections import Counter, defaultdict
import csv
from datetime import datetime
import hashlib
import json
from pathlib import Path


def normalize(value):
    return ' '.join((value or '').split()).casefold()


def column(name):
    name = normalize(name)
    if name.startswith('scope'):
        return 'scope'
    if name in ('notes', 'notes - dataworks'):
        return 'notes'
    return name


def parse_time(value):
    """Parse documented local wall time; never infer UTC or repair date order."""
    text = ' '.join((value or '').strip().split())
    if not text:
        return None, 'blank'
    if normalize(text) in ('na', 'n/a', 'unknown', 'none', 'null'):
        return None, 'missing_marker'
    if any(term in normalize(text) for term in ('ongoing', 'unrecovered', 'not recovered')):
        return None, 'open_ended'
    # Weekday labels are not trusted: some source rows contain incorrect weekdays.
    if ',' in text and text.split(',', 1)[0].casefold() in (
            'monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday'):
        text = text.split(',', 1)[1].strip()
    text = ' '.join(text.replace(',', ' ').split())
    for fmt in ('%B %d %Y %I:%M:%S %p', '%B %d %Y %I:%M %p',
                '%Y-%m-%d %H:%M:%S', '%m/%d/%Y %H:%M'):
        try:
            return datetime.strptime(text, fmt), 'parsed'
        except ValueError:
            pass
    return None, 'unrecognized'


def load(path):
    with Path(path).open(encoding='utf-8-sig', newline='') as handle:
        reader = csv.reader(handle)
        raw_headers = next(reader)
        headers = [column(h) for h in raw_headers if h.strip()]
        if len(headers) != len(set(headers)):
            raise ValueError('Duplicate named columns after normalization')
        rows = []
        for record, values in enumerate(reader, 2):
            if not any(v.strip() for v in values):
                continue
            if any(v.strip() for v in values[len(raw_headers):]):
                raise ValueError(f'Unexpected extra values at record {record}')
            row = {column(h): values[i].strip() if i < len(values) else ''
                   for i, h in enumerate(raw_headers) if h.strip()}
            row['_record'] = record
            rows.append(row)
    return rows, headers


def event_key(row):
    start, _ = parse_time(row.get('begin time'))
    end, _ = parse_time(row.get('end time'))
    country = normalize(row.get('country'))
    return (country, start, end) if country and start and end else None


def profile(rows):
    quality, starts, ids = [], [], Counter()
    start_status, end_status = Counter(), Counter()
    for row in rows:
        start, ss = parse_time(row.get('begin time'))
        end, es = parse_time(row.get('end time'))
        start_status[ss] += 1
        end_status[es] += 1
        if start:
            starts.append(start)
        if normalize(row.get('id')):
            ids[normalize(row['id'])] += 1
        flags = []
        if ss != 'parsed':
            flags.append('begin_' + ss)
        if es != 'parsed':
            flags.append('end_' + es)
        if start and end and end < start:
            flags.append('end_before_begin')
        if start and end and end == start:
            flags.append('zero_duration')
        for name, parsed in [('begin time', start), ('end time', end)]:
            text = row.get(name, '')
            supplied = text.split(',', 1)[0].strip()
            if parsed and supplied.casefold() in ('monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday'):
                if supplied.casefold() != parsed.strftime('%A').casefold():
                    flags.append(name.replace(' ', '_') + '_weekday_mismatch')
        for flag in flags:
            quality.append({'record': row['_record'], 'id': row.get('id', ''),
                            'flag': flag, 'begin': row.get('begin time', ''), 'end': row.get('end time', '')})
    return {'rows': len(rows), 'begin_min': min(starts).isoformat() if starts else None,
            'begin_max': max(starts).isoformat() if starts else None,
            'begin_status': dict(start_status), 'end_status': dict(end_status),
            'quality_flag_counts': dict(Counter(q['flag'] for q in quality)),
            'duplicate_id_values': sum(n > 1 for n in ids.values()),
            'cause_counts': dict(Counter(r.get('cause') or '(blank)' for r in rows))}, quality


def compare(old, new, shared):
    project = lambda r: tuple(normalize(r.get(h)) for h in shared)
    inventory = Counter(project(r) for r in new)
    exact = 0
    for row in old:
        signature = project(row)
        if inventory[signature]:
            exact += 1
            inventory[signature] -= 1
    by_id, by_event = defaultdict(list), defaultdict(list)
    old_ids = Counter(normalize(r.get('id')) for r in old if normalize(r.get('id')))
    for row in new:
        if normalize(row.get('id')):
            by_id[normalize(row['id'])].append(row)
        if event_key(row):
            by_event[event_key(row)].append(row)
    matches, differences = [], []
    for row in old:
        identity = normalize(row.get('id'))
        ids = by_id.get(identity, [])
        # Repeated IDs (including investigator names) cannot independently identify events.
        if old_ids[identity] == 1 and len(ids) == 1:
            candidates, method = ids, 'unique_id'
        else:
            candidates = by_event.get(event_key(row), []) if event_key(row) else []
            method = 'country_and_times'
            if len(candidates) > 1:
                exact_candidates = [c for c in candidates if project(c) == project(row)]
                context = [c for c in candidates if all(normalize(c.get(h)) == normalize(row.get(h))
                                                       for h in ('scope', 'region', 'as'))]
                candidates = exact_candidates or context or candidates
        status = 'candidate' if len(candidates) == 1 else 'ambiguous' if candidates else 'unmatched'
        matches.append({'old_record': row['_record'], 'old_id': row.get('id', ''), 'status': status,
                        'method': method, 'new_records': ';'.join(str(c['_record']) for c in candidates)})
    # Ensure two old rows cannot silently claim one new row.
    claims = Counter(m['new_records'] for m in matches if m['status'] == 'candidate')
    new_lookup = {str(r['_record']): r for r in new}
    old_lookup = {r['_record']: r for r in old}
    for match in matches:
        if match['status'] == 'candidate':
            match['status'] = 'matched' if claims[match['new_records']] == 1 else 'collision'
        if match['status'] != 'matched':
            continue
        row, candidate = old_lookup[match['old_record']], new_lookup[match['new_records']]
        for name in shared:
            if normalize(row.get(name)) != normalize(candidate.get(name)):
                differences.append({'old_record': row['_record'], 'new_record': candidate['_record'],
                                    'field': name, 'old': row.get(name, ''), 'new': candidate.get(name, '')})
    return {'old_rows_preserved_on_shared_columns_multiset': exact,
            'lossless_superset_on_shared_columns': exact == len(old),
            'match_status_counts': dict(Counter(m['status'] for m in matches)),
            'field_difference_counts': dict(Counter(d['field'] for d in differences)),
            'legacy_notes_blank_in_new': sum(d['field'] == 'notes' and bool(d['old']) and not d['new'] for d in differences)}, matches, differences


def write_csv(path, rows, fields):
    with path.open('w', encoding='utf-8', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--old', type=Path, required=True)
    parser.add_argument('--new', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    # Prevent reports from overwriting either source, including through aliases.
    output = args.output.resolve()
    for source in (args.old.resolve(), args.new.resolve()):
        if source.is_relative_to(output):
            raise ValueError('Report output directory must not contain either input')
    old, oh = load(args.old)
    new, nh = load(args.new)
    shared = sorted(set(oh) & set(nh))
    if not {'id', 'country', 'begin time', 'end time'}.issubset(shared):
        raise ValueError('Missing required identity/time columns')
    report, matches, differences = compare(old, new, shared)
    op, oq = profile(old)
    np, nq = profile(new)
    report.update({'old': op, 'new': np, 'shared_columns': shared,
                   'old_only_columns': sorted(set(oh) - set(nh)), 'new_only_columns': sorted(set(nh) - set(oh)),
                   'inputs': {label: {'path': str(path), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}
                              for label, path in [('old', args.old), ('new', args.new)]},
                   'limitations': ['Candidate event matches require review; no causal or geographic equivalence is inferred.',
                                   'Times are local wall times with unverified timezone; no UTC conversion.',
                                   'Notes and Notes - DataWorks are compared but may have different provenance.',
                                   'No source records repaired, removed, or merged. No IODA API requests made.']})
    output.mkdir(parents=True, exist_ok=True)
    (output / 'comparison.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    write_csv(output / 'row_matches.csv', matches, ['old_record', 'old_id', 'status', 'method', 'new_records'])
    write_csv(output / 'field_differences.csv', differences, ['old_record', 'new_record', 'field', 'old', 'new'])
    for label, quality in [('old', oq), ('new', nq)]:
        write_csv(output / (label + '_quality.csv'), quality, ['record', 'id', 'flag', 'begin', 'end'])
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
