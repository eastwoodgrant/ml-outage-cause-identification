"""Rebuild features for observations affected by documented UTC backfill."""
import csv
import hashlib
import json
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

from build_ioda_features import features, overlap_score, phase, settings, signal_points, metrics
import build_ioda_features as builder

repo, out = (Path(x).resolve() for x in sys.argv[1:3])
bulk = repo/'data/processed/bulk_signals_v1/request_results.jsonl'
utc = out/'ioda-utc'
supplement = utc/'request_results.jsonl'

def index(path):
    latest = {}
    for line in path.read_text(encoding='utf-8').splitlines():
        record = json.loads(line)
        latest[record['request_id']] = record
    result = defaultdict(list)
    for r in latest.values():
        result[r['entity_type'],r['entity_code'],r['datasource']].append(r)
    return result

original = index(bulk)
additional = index(supplement)
with (repo/'data/processed/IODA-outage-features.csv').open(encoding='utf-8-sig',newline='') as f:
    reader = csv.DictReader(f)
    rows = list(reader)
    fields = reader.fieldnames
audit = {e['event_id']:e for e in json.loads((out/'ioda-ibr-window-audit/event-results.json').read_text(encoding='utf-8'))}
prior_ibr = defaultdict(list)
for r in json.loads((out/'ioda-ibr-window-audit/follow-up-results.json').read_text(encoding='utf-8')):
    if r['purpose'] == 'gap' and r.get('numeric'):
        prior_ibr[r['scope'],r['code']].append(r)
changed = Counter()
features_columns = [f'{name}_{metric}' for name in settings for metric in metrics]+['bgp_ap_drop_overlap']

def select(records,a,b):
    return [r for r in records if r['request_from'] < b and a < r['request_until']]

def load(records, root, source, scope, code, step):
    builder.cache = root
    return signal_points(records,source,scope,code,step)

bulk_cache = repo/'data/raw/ioda_api/bulk_v1'
for row in rows:
    scope, code = row['scope'],row['ioda_entity_code']
    a,b = [int(datetime.fromisoformat(row[k]).timestamp()) for k in ('start_utc','end_utc')]
    supplemental = {name:select(additional[scope,code,s],a-pre,b+7200)
                    for name,(s,_,pre) in settings.items()}
    edited = dict(row)
    if any(supplemental.values()):
        signals,bases = {},{}
        for name,(source,step,pre) in settings.items():
            old = select(original[scope,code,source],a-pre,b+7200)
            values = dict(load(supplemental[name],utc/'raw',source,scope,code,step))
            # Preserve original measurements on shared timestamps.
            values.update(load(old,bulk_cache,source,scope,code,step))
            signals[name] = sorted(values.items())
            vals,bases[name] = features(signals[name],a,b,step,pre)
            edited.update({f'{name}_{k}':v for k,v in vals.items()})
        edited['bgp_ap_drop_overlap'],edited['bgp_ap_joint_observed_bins'] = overlap_score(
            signals['bgp'],signals['ap'],bases['bgp'],bases['ap'],a,b)
    e = audit[row['event_id']]
    if e['gaps']:
        extras = load(select(additional[scope,code,'merit-nt'],a,b),utc/'raw','merit-nt',scope,code,300)
        stamps = {t for x,y in e['gaps'] for t,_ in phase(extras,x,y)}
        for request in prior_ibr[scope,code]:
            if request['start'] >= b or request['end'] <= a:
                continue
            key = hashlib.sha256(request['url'].encode()).hexdigest()
            folder = out/'ioda-ibr-window-audit/raw-responses'
            body = (folder/f'{key}.json').read_bytes()
            meta = json.loads((folder/f'{key}.meta.json').read_text(encoding='utf-8'))
            assert hashlib.sha256(body).hexdigest() == meta['sha256']
            for group in json.loads(body)['data']:
                for item in group:
                    if (item['entityType'], str(item['entityCode']), item['datasource']) != (scope,code,'merit-nt'):
                        continue
                    for i,value in enumerate(item['values']):
                        t = item['from']+i*item['step']
                        if type(value) in (int,float) and request['start'] <= t < request['end'] and any(x<=t<y for x,y in e['gaps']):
                            stamps.add(t)
        edited['ibr_in_event_numeric_samples'] = e['numeric']+len(stamps)
    normalized = {k:'' if v is None else str(round(v,6)) if type(v) is float else str(v)
                  for k,v in edited.items()}
    def different(k):
        x,y = normalized[k],row[k]
        if x == y:return False
        try:return abs(float(x)-float(y)) > 0.0000001
        except ValueError:return True
    changed['observations_with_changed_features'] += any(different(k) for k in features_columns)
    changed['observations_with_changed_ibr_count'] += different('ibr_in_event_numeric_samples')
    row.update(normalized)
target = utc/'IODA-outage-features-utc.csv'
with target.open('w',encoding='utf-8',newline='') as f:
    writer = csv.DictWriter(f,fields,lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
assert len(rows)==len({r['event_id'] for r in rows})==4915
print(dict(changed))
print('Complete rows',sum(all(r[k] for k in features_columns) for r in rows))
print('Rows with any feature',sum(any(r[k] for k in features_columns) for r in rows))
print('Rows with numeric in-event IBR',sum(int(r['ibr_in_event_numeric_samples'])>0 for r in rows))

