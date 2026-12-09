"""Normalize outage metadata with provenance; never overwrite raw documentation.

Semantic timestamp repairs remain proposals. Current metadata is not historical truth.
"""
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import re
import unicodedata

from compare_outages import load, normalize, parse_time, write_csv
from ioda_signals import Client, expected_scope, manifest_rows, save_json, sha, url_details

COUNTRY_ALIASES = {
    'Iran': 'IR', 'United States of America (USA)': 'US', 'Syria': 'SY',
    'Myanmar/Burma': 'MM', 'Taiwan': 'TW', 'Bosnia & Herzegovina': 'BA',
    'Vietnam': 'VN', 'United Kingdom (UK)': 'GB', "Ivory Coast (Cote d'Ivoire)": 'CI',
    'Democratic Republic of (DRC)': 'CD', 'Congo, Democratic Republic of (DRC)': 'CD',
    'Timor Leste': 'TL', 'Great Britain': 'GB', 'Kyrgyz Republic (Kyrgyzstan)': 'KG',
    'Palenstine': 'PS', 'Palestine': 'PS', 'Republic of (South Korea)': 'KR',
    'Antigua & Barbuda': 'AG', 'Macedonia, Republic of': 'MK', 'The Netherlands': 'NL',
    'Moldova, Republic of': 'MD', 'Korea, Republic of (South Korea)': 'KR',
    'Columbia': 'CO', 'Slovak Republic (Slovakia)': 'SK', 'Isreal': 'IL',
    'Trinidad & Tobago': 'TT', 'Libya': 'LY', 'Laos': 'LA', 'Russinan federation': 'RU',
    'Afganistan': 'AF', 'Saint Luca': 'LC', 'Slovakia': 'SK', 'bonsnia and herzegovina': 'BA',
    'Hong Kong, China': 'HK', 'Ukriane': 'UA', 'Micronesia': 'FM', 'Angentina': 'AR',
    'Bosnia': 'BA', 'Phillipines': 'PH', 'Bonaire, St Eustatius, Saba': 'BQ',
    'Bonaire, Sint Eustatius and Saba': 'BQ',
}
AMBIGUOUS_COUNTRIES = {'china hong kong macau', 'korea', 'israel and the occupied territories',
                       'eu european union', 'european union', 'kherson'}


def name_key(value):
    value = unicodedata.normalize('NFKD', value or '')
    value = ''.join(c for c in value if not unicodedata.combining(c))
    return ' '.join(re.sub(r'[^\w]+', ' ', value.casefold()).split())


def country_resolver(countries):
    by_code = {r['code']: r for r in countries}
    exact = defaultdict(set)
    for row in countries:
        exact[name_key(row['name'])].add(row['code'])
        exact[name_key(row['code'])].add(row['code'])
    aliases = {name_key(k): v for k, v in COUNTRY_ALIASES.items()}
    if not set(aliases.values()).issubset(by_code):
        raise ValueError('Alias target not present in IODA country metadata')
    def resolve(value):
        key = name_key(value)
        if not key:
            return '', 'missing'
        if key in AMBIGUOUS_COUNTRIES:
            return '', 'ambiguous_composite_or_subnational'
        if len(exact[key]) == 1:
            return next(iter(exact[key])), 'normalized_exact_metadata'
        if key in aliases:
            return aliases[key], 'explicit_alias'
        return '', 'unresolved'
    return resolve, by_code


def parse_extended(value):
    """Apply reversible syntax repairs; never swap fields or infer a day/year."""
    parsed, status = parse_time(value)
    if status != 'unrecognized':
        rules = []
        if parsed:
            weekday = re.match(r'^(Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)\b', value.strip(), re.I)
            if weekday and weekday[1].casefold() != parsed.strftime('%A').casefold():
                rules.append('weekday_label_disagrees_with_numeric_date')
        return parsed, status, rules
    text = ' '.join((value or '').strip().split())
    rules = []
    # Remove a redundant weekday token. Numeric calendar dates remain authoritative.
    text = re.sub(r'^(Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)\b,?\s*', '', text, flags=re.I)
    if re.search(r'\d:\d{1,2}:\s*[AP]M$', text, re.I):
        text = re.sub(r':\s*([AP]M)$', r' \1', text, flags=re.I)
        rules.append('remove_empty_seconds_separator')
    if '-:' in text:
        text = text.replace('-:', ':')
        rules.append('remove_stray_hyphen_before_seconds')
    # Explicitly record conflicting 24-hour numeric clock and AM/PM suffix.
    clock = re.search(r'(\d{1,2}):\d{1,2}(?::\d{1,2})?\s*([AP]M)$', text, re.I)
    clock24 = bool(clock and int(clock[1]) > 12)
    if clock24:
        text = re.sub(r'\s*[AP]M$', '', text, flags=re.I)
        rules.append('interpret_13_to_23_as_24h_clock_ignore_invalid_meridiem')
    # A duplicated explicit year is redundant only when both year values agree.
    duplicate_year = re.match(r'^(\d{1,2}/\d{1,2}/(\d{2}|\d{4})),\s*(\d{4}),\s*(.*)$', text)
    if duplicate_year:
        a, b = int(duplicate_year[2]), int(duplicate_year[3])
        a = a + 2000 if a < 100 else a
        if a == b:
            text = duplicate_year[1] + ' ' + duplicate_year[4]
            rules.append('remove_matching_duplicate_year')
    cleaned = ' '.join(text.replace(',', ' ').split())
    formats = ('%B %d %Y %I:%M:%S %p', '%B %d %Y %I:%M %p',
               '%b %d %Y %I:%M:%S %p', '%b %d %Y %I:%M %p',
               '%B %d %Y %H:%M:%S', '%B %d %Y %H:%M',
               '%m/%d/%Y %H:%M:%S', '%m/%d/%Y %H:%M',
               '%m/%d/%y %H:%M:%S', '%m/%d/%y %H:%M',
               '%m/%d/%Y %I:%M:%S %p', '%m/%d/%y %I:%M:%S %p')
    for fmt in formats:
        try:
            parsed = datetime.strptime(cleaned, fmt)
            if not 2010 <= parsed.year <= 2030:
                continue
            return parsed, 'parsed', rules or ['additional_explicit_datetime_format']
        except ValueError:
            pass
    if normalize(value) == 'did not go back up':
        return None, 'open_ended', ['explicit_unrecovered_end_marker']
    return None, 'unrecognized', []


def repair_candidates(start, end):
    """Plausible alternatives, never accepted based solely on positive duration."""
    if not start or not end or end >= start:
        return []
    choices = []
    if start.date() == end.date():
        choices.append(('end_next_day', start, end + timedelta(days=1)))
        choices.append(('toggle_end_meridiem', start, end + timedelta(hours=12) if end.hour < 12 else end - timedelta(hours=12)))
        choices.append(('toggle_begin_meridiem', start - timedelta(hours=12) if start.hour >= 12 else start + timedelta(hours=12), end))
    for rule, changes in [('end_month_matches_begin', {'year': start.year, 'month': start.month}),
                          ('end_year_matches_begin', {'year': start.year})]:
        try:
            candidate = end.replace(**changes)
            if candidate != end:
                choices.append((rule, start, candidate))
        except ValueError:
            pass
    seen, result = set(), []
    for rule, begin, finish in choices:
        if timedelta(0) < finish-begin <= timedelta(days=7) and (begin, finish) not in seen:
            seen.add((begin, finish))
            result.append({'rule': rule, 'proposed_begin': begin.isoformat(), 'proposed_end': finish.isoformat(),
                           'duration_minutes': (finish-begin).total_seconds()/60, 'decision': 'requires_review'})
    return result


def fetch_metadata(client, rows):
    countries = client.get('/entities/query', {'entityType': 'country', 'limit': 500})[0]['data']
    regions, seen = [], set()
    for page in range(50):
        data = client.get('/entities/query', {'entityType': 'region', 'limit': 500, 'page': page})[0]['data']
        if data and any(r['code'] in seen for r in data):
            if page == 1 and {r['code'] for r in data} == seen:
                print('API page 0 and 1 refer to the same first page; continuing at page 2', flush=True)
                continue
            raise ValueError('Region pagination returned duplicates; refusing incomplete metadata')
        regions.extend(data)
        seen.update(r['code'] for r in data)
        print('Region metadata page', page, 'rows', len(data), flush=True)
        if len(data) < 500:
            break
    else:
        raise ValueError('Region pagination limit exceeded')
    asn_codes = set()
    for row in rows:
        details = url_details(row.get('ioda url', ''))
        if details and details['entity_type'] == 'asn':
            asn_codes.add(details['entity_code'])
        asn_codes.update(re.findall(r'\bAS(\d+)\b', row.get('as', ''), re.I))
    codes = sorted(asn_codes, key=int)
    asns = []
    for i in range(0, len(codes), 100):
        data = client.get('/entities/query', {'entityType': 'asn', 'entityCode': ','.join(codes[i:i+100]), 'limit': 500})[0]['data']
        asns.extend(data)
        print('ASN metadata batch', i//100+1, 'rows', len(data), flush=True)
    return countries, regions, asns


def resolve_rows(rows, digest, countries, regions, asns):
    resolve_country, by_country = country_resolver(countries)
    by_region = {r['code']: r for r in regions}
    by_asn = {r['code']: r for r in asns}
    region_names = defaultdict(set)
    for region in regions:
        if not region['name'].startswith('[Invalid'):
            region_names[(region.get('attrs', {}).get('country_code'), name_key(region['name']))].add(region['code'])
    canonical, audit, proposals = [], [], []
    for row in rows:
        event_id = f'{digest[:12]}-r{row["_record"]}'
        changes, flags = [], []
        code, country_basis = resolve_country(row.get('country', ''))
        if country_basis == 'explicit_alias':
            changes.append(('country', row.get('country', ''), code, 'explicit_country_alias'))
        if not code:
            flags.append('country_' + country_basis)
        start, ss, start_rules = parse_extended(row.get('begin time', ''))
        end, es, end_rules = parse_extended(row.get('end time', ''))
        for field, parsed, rules in [('begin', start, start_rules), ('end', end, end_rules)]:
            for rule in rules:
                changes.append((field, row.get(field+' time', ''), parsed.isoformat() if parsed else '', rule))
            if any('ignore_invalid_meridiem' in rule for rule in rules):
                flags.append(field + '_clock_convention_repair_requires_review')
        if ss != 'parsed':
            flags.append('begin_' + ss)
        if es != 'parsed':
            flags.append('end_' + es)
        if start and end and end < start:
            flags.append('end_before_begin')
            proposals.extend(dict(event_id=event_id, source_record=row['_record'], **p) for p in repair_candidates(start, end))
        if start and end and end == start:
            flags.append('zero_duration')
        details = url_details(row.get('ioda url', '')) or url_details(row.get('grafana urls', ''))
        scope = expected_scope(row.get('scope', ''))
        link_type = details['entity_type'] if details else ''
        link_code = details['entity_code'] if details else ''
        asn_numbers = set(re.findall(r'\bAS(\d+)\b', row.get('as', ''), re.I))
        region_label = row.get('region', '').strip()
        if not region_label:
            inline = re.match(r'^Region\s*\((.+)\)$', row.get('scope', '').strip(), re.I)
            region_label = inline[1] if inline else ''
        region_candidates = region_names.get((code, name_key(region_label)), set())
        entity_type, entity_code, entity_basis = link_type, link_code, 'ioda_url' if link_type else ''
        if link_type == 'country' and code and link_code != code:
            flags.append('country_url_conflict')
        if entity_type == 'country' and entity_code not in by_country:
            flags.append('country_code_not_in_current_metadata')
        if link_type == 'region' and link_code in by_region:
            linked = by_region[link_code]
            country_from_region = linked.get('attrs', {}).get('country_code', '')
            if code and code != country_from_region:
                flags.append('region_country_conflict_current_metadata')
            if linked['name'].startswith('[Invalid'):
                flags.append('region_invalid_in_current_metadata')
            if region_label and name_key(region_label) != name_key(linked['name']):
                flags.append('region_name_differs_current_metadata')
        if link_type == 'asn' and asn_numbers and link_code not in asn_numbers:
            flags.append('asn_url_conflict')
        if scope and link_type and scope != link_type:
            # Correct scope only with an independent corroborating field.
            if link_type == 'asn' and asn_numbers == {link_code} and not region_label:
                scope = 'asn'
                changes.append(('scope', row.get('scope', ''), 'asn', 'url_and_single_asn_field_agree'))
            elif link_type == 'region' and region_candidates == {link_code} and not asn_numbers:
                scope = 'region'
                changes.append(('scope', row.get('scope', ''), 'region', 'url_and_country_region_field_agree'))
            elif scope == 'asn' and len(asn_numbers) == 1 and link_type == 'country' and code == link_code:
                entity_type, entity_code = 'asn', next(iter(asn_numbers))
                entity_basis = 'documented_scope_and_single_asn_field'
                changes.append(('entity', link_type+'/'+link_code, 'asn/'+entity_code, 'country_context_url_replaced_by_documented_asn'))
            else:
                flags.append('entity_scope_conflict')
        if not entity_type and scope == 'country' and code:
            entity_type, entity_code, entity_basis = 'country', code, 'canonical_country'
        elif not entity_type and scope == 'asn' and len(asn_numbers) == 1:
            entity_type, entity_code, entity_basis = 'asn', next(iter(asn_numbers)), 'single_documented_asn'
        elif not entity_type and scope == 'region' and len(region_candidates) == 1:
            entity_type, entity_code, entity_basis = 'region', next(iter(region_candidates)), 'country_and_region_exact_metadata'
            changes.append(('entity', region_label, 'region/'+entity_code, 'country_and_region_exact_metadata'))
        if not entity_code:
            flags.append('unresolved_entity')
        if entity_type == 'asn' and entity_code not in by_asn:
            flags.append('asn_not_in_current_metadata_historical_status_unknown')
        if not details:
            flags.append('no_absolute_url_window')
        elif details['graph_until']-details['graph_from'] > 7*86400:
            flags.append('graph_window_over_7_days')
        if details and start:
            graph_start = datetime.fromtimestamp(details['graph_from'], timezone.utc).replace(tzinfo=None)
            if abs((start-graph_start).total_seconds()) > 8*86400:
                flags.append('graph_and_documented_dates_far_apart')
        # Current names and sparse/unknown history are warning metadata, not silently
        # substituted facts. Keep all conflict flags available for review.
        # A current-name discrepancy may be a rename or an incorrect URL; neither
        # explanation can be assumed without historical evidence.
        blocking = list(flags)
        state = 'ready_url_window' if details and entity_code and not blocking else 'needs_metadata_review'
        if start and start.year < 2022:
            archive_blockers = [f for f in blocking if f != 'no_absolute_url_window']
            state = 'pre2022_archive_candidate' if entity_code and not archive_blockers else 'pre2022_metadata_review'
        canonical.append({'event_id': event_id, 'source_record': row['_record'], 'source_id': row.get('id', ''),
                          'ioda_url': row.get('ioda url',''), 'grafana_urls': row.get('grafana urls',''),
                          'notes_raw': row.get('notes',''), 'cause_raw': row.get('cause',''),
                          'confirmation_status_raw': row.get('confirmation status',''),
                          'manually_verified_raw': row.get('manually verified',''),
                          'country_raw': row.get('country', ''), 'country_code': code,
                          'country_canonical': by_country[code]['name'] if code else '', 'country_basis': country_basis,
                          'scope_raw': row.get('scope', ''), 'scope_canonical': scope,
                          'region_raw': region_label, 'as_raw': row.get('as', ''),
                          'entity_type': entity_type, 'entity_code': entity_code, 'entity_basis': entity_basis,
                          'measurement_scope': {'asn':'global_asn','country':'geographic_country','region':'geographic_region'}.get(entity_type,''),
                          'begin_raw': row.get('begin time', ''), 'end_raw': row.get('end time', ''),
                          'begin_normalized': start.isoformat() if start else '', 'end_normalized': end.isoformat() if end else '',
                          'timezone_status': 'unverified_for_combined_export',
                          'year': start.year if start else '', 'graph_from': details['graph_from'] if details else '',
                          'graph_until': details['graph_until'] if details else '', 'state': state, 'flags': ';'.join(flags)})
        audit.extend({'event_id': event_id, 'source_record': row['_record'], 'field': f, 'original': before,
                      'normalized': after, 'rule': rule,
                      'status': 'review_required' if 'ignore_invalid_meridiem' in rule else 'applied_to_derived_table'}
                     for f, before, after, rule in changes)
    return canonical, audit, proposals


def attach_legacy_provenance(canonical, legacy, countries):
    resolve_country, _ = country_resolver(countries)
    old_ids = Counter(normalize(r.get('id')) for r in legacy if normalize(r.get('id')))
    new_ids = Counter(normalize(r.get('source_id')) for r in canonical if normalize(r.get('source_id')))
    lookup = {normalize(r.get('id')): r for r in legacy if old_ids[normalize(r.get('id'))] == 1}
    for row in canonical:
        row.update({'legacy_record': '', 'legacy_notes': '', 'legacy_match_basis': '', 'begin_utc': '', 'end_utc': ''})
        identity = normalize(row.get('source_id'))
        old = lookup.get(identity) if new_ids[identity] == 1 else None
        if not old:
            continue
        start, _, rules_a = parse_extended(old.get('begin time', ''))
        end, _, rules_b = parse_extended(old.get('end time', ''))
        country, _ = resolve_country(old.get('country', ''))
        if not start or not end or not country or country != row['country_code']:
            continue
        if (start.isoformat(), end.isoformat()) != (row['begin_normalized'], row['end_normalized']):
            continue
        row['legacy_record'] = old['_record']
        row['legacy_notes'] = old.get('notes', '')
        row['legacy_match_basis'] = 'unique_id_country_and_normalized_times'
        row['timezone_status'] = 'UTC_legacy_study_convention'
        if end >= start and not any('ignore_invalid_meridiem' in r for r in rules_a+rules_b):
            row['begin_utc'] = start.replace(tzinfo=timezone.utc).isoformat()
            row['end_utc'] = end.replace(tzinfo=timezone.utc).isoformat()


def main(args):
    for source in (args.input,args.legacy):
        if source.resolve().is_relative_to(args.output.resolve()) or source.resolve().is_relative_to(args.cache.resolve()):
            raise ValueError('Input must not be inside cache/output directories')
    rows, _ = load(args.input)
    digest = sha(args.input.read_bytes())
    client = Client(args.cache, offline=args.offline)
    countries, regions, asns = fetch_metadata(client, rows)
    canonical, audit, proposals = resolve_rows(rows, digest, countries, regions, asns)
    legacy, _ = load(args.legacy)
    attach_legacy_provenance(canonical, legacy, countries)
    args.output.mkdir(parents=True, exist_ok=True)
    write_csv(args.output/'canonical_events.csv', canonical, list(canonical[0]))
    write_csv(args.output/'normalization_audit.csv', audit, ['event_id','source_record','field','original','normalized','rule','status'])
    write_csv(args.output/'timestamp_repair_candidates.csv', proposals,
              ['event_id','source_record','rule','proposed_begin','proposed_end','duration_minutes','decision'])
    review = [r for r in canonical if r['state'] not in ('ready_url_window', 'pre2022_archive_candidate')]
    write_csv(args.output/'metadata_review_queue.csv', review, list(canonical[0]))
    alias_usage = Counter((r['country_raw'],r['country_code'],r['country_canonical'],r['country_basis']) for r in canonical)
    write_csv(args.output/'country_alias_usage.csv',
              [dict(zip(('source_label','country_code','canonical_name','basis','records'),(*key,n))) for key,n in sorted(alias_usage.items())],
              ['source_label','country_code','canonical_name','basis','records'])
    groups = defaultdict(list)
    for row in canonical:
        if row['begin_normalized'] and row['end_normalized'] and row['entity_code']:
            groups[(row['entity_type'],row['entity_code'],row['begin_normalized'],row['end_normalized'])].append(row['event_id'])
    save_json(args.output/'possible_duplicate_groups.json', [dict(signature=key,event_ids=values) for key,values in groups.items() if len(values)>1])
    summary = {'input_sha256': digest, 'records':len(canonical), 'country_resolved':sum(bool(r['country_code']) for r in canonical),
               'country_alias_records':sum(r['country_basis']=='explicit_alias' for r in canonical),
               'entities_resolved':sum(bool(r['entity_code']) for r in canonical),
               'legacy_timezone_supported_records':sum(r['timezone_status']=='UTC_legacy_study_convention' for r in canonical),
               'legacy_notes_preserved_records':sum(bool(r['legacy_notes']) for r in canonical),
               'legacy_input_sha256':sha(args.legacy.read_bytes()),
               'states':dict(Counter(r['state'] for r in canonical)),
               'applied_rules':dict(Counter(r['rule'] for r in audit if r['status']=='applied_to_derived_table')),
               'flag_counts':dict(Counter(f for r in canonical for f in r['flags'].split(';') if f)),
               'timestamp_proposal_records':len(set(r['event_id'] for r in proposals)),
               'timestamp_proposals':len(proposals),
               'semantic_timestamp_repairs_automatically_accepted':0,
               'metadata_counts':{'countries':len(countries),'regions':len(regions),'asns':len(asns)},
               'limits':['Raw documentation and prior pilot outputs unchanged.',
                         'Current entity metadata may differ from historical names/ownership/geolocation.',
                         'UTC is documented for the legacy IODA study; its applicability to every Combined row is unverified.',
                         'Positive-duration or graph-contained candidates are not sufficient proof of corrected event times.']}
    save_json(args.output/'summary.json',summary)
    save_json(args.output/'normalization_configuration.json',
              {'normalizer_sha256':sha(Path(__file__).read_bytes()), 'combined_sha256':digest,
               'legacy_sha256':summary['legacy_input_sha256'], 'explicit_country_aliases':COUNTRY_ALIASES,
               'ambiguous_country_keys':sorted(AMBIGUOUS_COUNTRIES),
               'timezone_policy':'UTC only for strict legacy provenance matches; other rows unverified',
               'semantic_time_repair_policy':'propose only; no automatic swaps or calendar changes',
               'metadata_policy':'current metadata is not historical ground truth; mismatches held for review',
               'study_source':'https://estcarisimo.github.io/assets/pdf/papers/2023-sigcomm-shutdowns.pdf',
               'api_source':'https://api.ioda.inetintel.cc.gatech.edu/v2/'})
    print(json.dumps(summary,indent=2),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input',type=Path,default=Path('data/raw/investigated_ioda/Investigated IODA outages - Combined.csv'))
    parser.add_argument('--legacy',type=Path,default=Path('data/raw/destination_unreachable/ioda_investigated_outages_cleaned_phase1+2.csv'))
    parser.add_argument('--cache',type=Path,default=Path('data/raw/ioda_api/metadata_v1'))
    parser.add_argument('--output',type=Path,default=Path('data/processed/metadata_v1'))
    parser.add_argument('--offline',action='store_true')
    main(parser.parse_args())
