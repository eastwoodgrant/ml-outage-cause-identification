import bisect
import collections as C
import csv
import datetime as D
import hashlib
import json
import math
import sys
from pathlib import Path

repo, out = map(Path, sys.argv[1:3])
p = repo / 'data/processed'
bulk = p / 'bulk_signals_v1'
source = 'merit-nt'

def read(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))

def epoch(s):
    t = D.datetime.fromisoformat(s)
    return int((t if t.tzinfo else t.replace(tzinfo=D.timezone.utc)).timestamp())

def dump(path, obj):
    path.write_text(json.dumps(obj, indent=2) + '\n', encoding='utf-8')

def samples(payload, scope, code, a, b):
    numbers, nulls = set(), set()
    count = 0
    for group in payload['data']:
        for item in group:
            if (item['entityType'], str(item['entityCode']), item['datasource']) != (scope, code, source):
                continue
            count += 1
            start, step = item['from'], item['step']
            for i, value in enumerate(item['values']):
                t = start + i * step
                if a <= t < b:
                    if type(value) in (int, float) and math.isfinite(value):
                        numbers.add(t)
                    elif value is None:
                        nulls.add(t)
    return sorted(numbers), sorted(nulls - numbers), count

def uncovered(a, b, intervals):
    gaps = []
    for x, y in sorted(intervals):
        if x > a:
            gaps.append((a, x))
        a = max(a, y)
    if a < b:
        gaps.append((a, b))
    return gaps

def merge(intervals):
    combined = []
    for a, b in sorted(intervals):
        if combined and a <= combined[-1][1]:
            combined[-1] = (combined[-1][0], max(b, combined[-1][1]))
        else:
            combined.append((a, b))
    return combined

def count_in(stamps, a, b):
    return bisect.bisect_left(stamps, b) - bisect.bisect_left(stamps, a)

def audit():
    raw = read(repo / 'data/raw/investigated_ioda/Investigated IODA outages - Combined.csv')
    meta = read(p / 'metadata_v1/canonical_events.csv')
    groups = json.loads((p / 'metadata_v1/possible_duplicate_groups.json').read_text())
    group = {eid:i for i,x in enumerate(groups) for eid in x['event_ids']}
    flags = [k for k in raw[0] if k.strip().lower().startswith('ioda ') and ('alert' in k.lower() or 'human' in k.lower())]
    core = ('country_code','entity_type','entity_code','scope_canonical','begin_normalized','end_normalized')
    events, exact, seen = {}, set(), set()
    for r in meta:
        if not (r['year'].isdigit() and int(r['year']) >= 2022 and r['entity_code']):
            continue
        eid = r['event_id']
        o = raw[int(r['source_record'])-2]
        full = tuple(o.values())
        key = (group.get(eid),) + tuple(r[k] for k in core) + tuple(o[k].strip().lower() for k in flags)
        if full in exact or (eid in group and key in seen):
            continue
        exact.add(full)
        seen.add(key)
        if not (r['begin_normalized'] and r['end_normalized']):
            continue
        a,b = map(epoch, (r['begin_normalized'],r['end_normalized']))
        if a < b:
            events[eid] = dict(event_id=eid, scope=r['entity_type'], code=r['entity_code'],
                               year=r['year'], start=a, end=b, numeric=0, nulls=0,
                               requested=[], numeric_in_overlapping_chunks=False)
    assert len(events) == 4915
    results = {}
    for line in (bulk/'request_results.jsonl').open(encoding='utf-8'):
        r=json.loads(line)
        if r['datasource'] == source:
            results[r['request_id']] = r
    assert len(results) == 5214
    by_entity = C.defaultdict(list)
    for e in events.values():
        by_entity[e['scope'],e['code']].append(e)
    for i, r in enumerate(results.values(), 1):
        scope,code = r['entity_type'],r['entity_code']
        a,b = r['request_from'],r['request_until']
        overlap = [e for e in by_entity[scope,code] if a < e['end'] and e['start'] < b]
        if not overlap or r['status'] == 'request_failed':
            continue
        for e in overlap:
            e['requested'].append((max(a,e['start']), min(b,e['end'])))
        if not (r['numeric_samples'] or r['null_values']):
            continue
        key = hashlib.sha256(r['request_url'].encode()).hexdigest()
        body = (repo/'data/raw/ioda_api/bulk_v1'/f'{key}.json').read_bytes()
        assert hashlib.sha256(body).hexdigest() == r['raw_sha256']
        nums,nulls,_ = samples(json.loads(body),scope,code,a,b)
        for e in overlap:
            e['numeric_in_overlapping_chunks'] |= bool(nums)
            e['numeric'] += count_in(nums,e['start'],e['end'])
            e['nulls'] += count_in(nulls,e['start'],e['end'])
        if i % 500 == 0:
            print(f'Processed {i} request positions', flush=True)
    gaps = C.defaultdict(list)
    counts = C.Counter()
    for e in events.values():
        e['gaps'] = uncovered(e['start'],e['end'],e.pop('requested'))
        state = 'incomplete time window' if e['gaps'] else 'numeric' if e['numeric'] else 'null samples only' if e['nulls'] else 'no in-event samples'
        e['cached_status'] = state
        counts[e['scope'],state] += 1
        gaps[e['scope'],e['code']].extend(e['gaps'])
    tasks = []
    limit = 28 * 86400
    for (scope,code), ranges in sorted(gaps.items()):
        for a,b in merge(ranges):
            for start in range(a,b,limit):
                tasks.append(dict(scope=scope,code=code,start=start,end=min(b,start+limit),purpose='gap'))
    for scope in ('country','region','asn'):
        candidates = [e for e in events.values() if e['scope']==scope and not e['gaps'] and not e['numeric'] and e['end']-e['start']>=900]
        candidates.sort(key=lambda e:(e['numeric_in_overlapping_chunks'],e['event_id']))
        picked = set()
        for e in candidates:
            if e['code'] in picked:
                continue
            tasks.append(dict(scope=scope,code=e['code'],start=e['start'],end=e['end'],purpose='spot check',event_id=e['event_id']))
            picked.add(e['code'])
            if len(picked)==3:
                break
    dump(out/'cached-audit.json', dict(events=list(events.values()), tasks=tasks))
    print('Cached audit:', sorted(counts.items()), flush=True)
    print('Planned follow-ups:', dict(C.Counter(x['purpose'] for x in tasks)), flush=True)

def live():
    sys.path.insert(0,str(repo/'tools'))
    from ioda_signals import Client
    obj = json.loads((out/'cached-audit.json').read_text())
    by_entity = C.defaultdict(list)
    events = {e['event_id']:e for e in obj['events']}
    for e in events.values():
        by_entity[e['scope'],e['code']].append(e)
    client = Client(out/'raw-responses')
    results = []
    new_numeric = C.defaultdict(set)
    successful = C.defaultdict(list)
    for task in obj['tasks']:
        scope,code,a,b = (task[k] for k in ('scope','code','start','end'))
        row = dict(task)
        try:
            payload, metadata = client.get(f'/signals/raw/{scope}/{code}', dict(datasource=source, **{'from':a,'until':b,'maxPoints':10000}))
            nums,nulls,series_count = samples(payload,scope,code,a,b)
            row.update(numeric=len(nums),nulls=len(nulls),series_count=series_count, url=metadata['url'],
                       data_shape='[[]]' if payload['data']==[[]] else '[]' if payload['data']==[] else 'series data')
            if task['purpose']=='gap':
                for e in by_entity[scope,code]:
                    for x,y in e['gaps']:
                        lo,hi=max(a,x),min(b,y)
                        if lo < hi:
                            successful[e['event_id']].append((lo,hi))
                            new_numeric[e['event_id']].update(nums[bisect.bisect_left(nums,lo):bisect.bisect_left(nums,hi)])
        except (RuntimeError, ValueError, KeyError, OSError) as exc:
            row['error']=str(exc)
        results.append(row)
        dump(out/'follow-up-results.json',results)
        print(task['purpose'],scope,code,row.get('numeric'),row.get('nulls'),row.get('error',''),flush=True)
    total=C.Counter()
    for eid,e in events.items():
        if e['gaps']:
            resolved=all(not uncovered(a,b,[(max(a,x),min(b,y)) for x,y in successful[eid] if x<b and a<y]) for a,b in e['gaps'])
            total['gap events']+=1
            total['all gaps queried']+=resolved
            total['events with new numeric samples']+=bool(new_numeric[eid])
            total['events newly gaining any numeric']+=bool(new_numeric[eid]) and not e['numeric']
            e['followup_numeric_samples']=len(new_numeric[eid])
            e['gaps_queried']=resolved
    total['final events with any numeric']=sum(bool(e['numeric'] or new_numeric[eid]) for eid,e in events.items())
    total['cached numeric outside event but none inside']=sum(e['numeric_in_overlapping_chunks'] and not e['numeric'] and not e['gaps'] for e in events.values())
    dump(out/'event-results.json',list(events.values()))
    print('TOTALS', dict(total),flush=True)

out.mkdir(parents=True,exist_ok=True)
(audit if sys.argv[3]=='audit' else live)()

