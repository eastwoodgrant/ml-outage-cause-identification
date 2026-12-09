"""Supplement bulk measurements using documented UTC outage boundaries."""
import csv
import json
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

repo, out = (Path(x).resolve() for x in sys.argv[1:3])
sys.path.insert(0, str(repo / 'tools'))
from ioda_signals import Client, fetch_window
from bulk_collect_signals import request_id

DAY = 86400
BASELINE = {'bgp': DAY, 'ping-slash24': 7*DAY, 'merit-nt': 7*DAY}
POST = 2*3600
STEPS = {'bgp': 300, 'ping-slash24': 600, 'merit-nt': 300}

def rows(path):
    result = {}
    if path.exists():
        for line in path.read_text(encoding='utf-8').splitlines():
            record = json.loads(line)
            result[record['request_id']] = record
    return result

def merge(intervals):
    merged = []
    for a,b in sorted(intervals):
        if merged and a <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(b,merged[-1][1]))
        else:
            merged.append((a,b))
    return merged

def missing(a,b,intervals):
    for x,y in intervals:
        if y <= a: continue
        if x >= b: break
        if a < x: yield a,x
        a = max(a,y)
    if a < b: yield a,b

def group(records):
    result = defaultdict(list)
    for r in records:
        if r['status'] != 'request_failed':
            result[r['entity_type'],r['entity_code'],r['datasource']].append(r)
    return result

out.mkdir(parents=True,exist_ok=True)
with (repo/'data/processed/IODA-outage-features.csv').open(encoding='utf-8-sig',newline='') as f:
    events = list(csv.DictReader(f))
assert len(events) == len({e['event_id'] for e in events}) == 4915
original = rows(repo/'data/processed/bulk_signals_v1/request_results.jsonl')
assert len(original) == 15642
checkpoint = out/'request_results.jsonl'
cached = group(original.values())
covered = {k:merge((r['request_from'],r['request_until']) for r in rr) for k,rr in cached.items()}
gaps = defaultdict(list)
gap_events = Counter()
requested = []
for e in events:
    start,end = [int(datetime.fromisoformat(e[k]).timestamp()) for k in ('start_utc','end_utc')]
    for source, baseline in BASELINE.items():
        k = (e['scope'],e['ioda_entity_code'],source)
        a,b = start-baseline,end+POST
        requested.append((e,k,start,end,a,b))
        absent = list(missing(a,b,covered.get(k,[])))
        if absent:
            gap_events[source] += 1
            step = STEPS[source]
            gaps[k].extend((x//step*step, -(-y//step)*step) for x,y in absent)
tasks = []
for k, windows in sorted(gaps.items()):
    for a,b in merge(windows):
        for x in range(a,b,28*DAY):
            tasks.append((*k,x,min(b,x+28*DAY)))
(out/'request_plan.json').write_text(json.dumps(tasks,indent=2),encoding='utf-8')
print('Event windows',len(requested),'events requiring follow-up by source',dict(gap_events),'requests',len(tasks),flush=True)
if sys.argv[3]=='plan':
    sys.exit()

prior = rows(checkpoint)
client = Client(out/'raw')
with checkpoint.open('a',encoding='utf-8') as f:
    for i,(scope,code,source,a,b) in enumerate(tasks,1):
        rid = request_id(scope,code,a,b,source)
        if rid in prior and prior[rid]['status'] != 'request_failed':continue
        event = {'event_id':rid,'entity_type':scope,'entity_code':code}
        result = fetch_window(client,event,source,a,b,'documented_utc_gap')
        result['request_id'] = rid
        prior[rid] = result
        f.write(json.dumps(result)+'\n')
        f.flush()
        if i%20==0 or result['status']=='request_failed':
            print(i,result['status'],result['error'],flush=True)
new = group(prior.values())
details = []
for e,k,start,end,a,b in requested:
    intervals = merge([*covered.get(k,[]),*((r['request_from'],r['request_until']) for r in new.get(k,[]))])
    details.append({'event_id':e['event_id'],'scope':k[0],'entity_code':k[1],'signal':k[2],
                    'requested_from_utc_epoch':a,'requested_until_utc_epoch':b,
                    'unqueried_seconds':sum(y-x for x,y in missing(a,b,intervals))})
with (out/'coverage.csv').open('w',encoding='utf-8',newline='') as f:
    writer=csv.DictWriter(f,list(details[0]))
    writer.writeheader()
    writer.writerows(details)
print('Follow-up results',dict(Counter(r['status'] for r in prior.values())),
      'remaining uncovered event-signal windows',sum(bool(r['unqueried_seconds']) for r in details),flush=True)

