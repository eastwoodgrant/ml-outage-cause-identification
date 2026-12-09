import csv
import json
import math
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from statistics import median

import pandas as pd
import build_ioda_features as builder

repo, output = map(Path, sys.argv[1:3])
backfill = output/'ioda-utc'
target = output/'ioda-feature-reliability'
target.mkdir(exist_ok=True)
dataset = repo/'data/processed/IODA-outage-features.csv'
with dataset.open(encoding='utf-8-sig',newline='') as f:
    cohort = list(csv.DictReader(f,strict=True))
by_entity = defaultdict(list)
for e in cohort:
    by_entity[e['scope'],e['ioda_entity_code']].append(e)

def requests(file):
    latest = {}
    with file.open(encoding='utf-8') as f:
        for line in f:
            r = json.loads(line)
            latest[r['request_id']] = r
    grouped = defaultdict(list)
    for r in latest.values():
        grouped[r['entity_type'],r['entity_code'],r['datasource']].append(r)
    return grouped

original = requests(repo/'data/processed/bulk_signals_v1/request_results.jsonl')
extra = requests(backfill/'request_results.jsonl')
roots = [(extra,backfill/'raw'),(original,repo/'data/raw/ioda_api/bulk_v1')]
names = [f'{s}_{m}' for s in builder.settings for m in builder.metrics]+['bgp_ap_drop_overlap']
comparison, extreme, discrepancies = [], [], Counter()

def variants(a,b,step):
    return [(a-step,b),(a+step,b),(a,b-step),(a,b+step)]

def key(t):
    return int(datetime.fromisoformat(t).timestamp())

for i,((scope,code),events) in enumerate(by_entity.items(),1):
    bounds = [(key(e['start_utc']),key(e['end_utc'])) for e in events]
    signals = {}
    for name,(source,step,pre) in builder.settings.items():
        points = {}
        for records,root in roots:
            builder.cache = root
            used = [r for r in records[scope,code,source] if any(r['request_from']<b+builder.post_seconds+600 and a-pre-600<r['request_until'] for a,b in bounds)]
            points.update(builder.signal_points(used,source,scope,code,step))
        signals[name] = sorted(points.items())
    for e,(a,b) in zip(events,bounds):
        nominal, shifted, cache = {}, {}, {}
        def evaluate(name,x,y):
            k = name,x,y
            if k not in cache:
                _,step,pre = builder.settings[name]
                cache[k] = builder.features(signals[name],x,y,step,pre) if x<y else (dict.fromkeys(builder.metrics),None)
            return cache[k]
        for name,(_,step,pre) in builder.settings.items():
            vals,_ = evaluate(name,a,b)
            attempts = [evaluate(name,x,y)[0] for x,y in variants(a,b,step)]
            for m in builder.metrics:
                nominal[f'{name}_{m}'] = vals[m]
                shifted[f'{name}_{m}'] = [r[m] for r in attempts]
            rec = vals['post_event_recovery_pct_of_baseline']
            rel = vals['relative_drop_pct']
            if (rec is not None and (rec>150 or rec<25)) or (rel is not None and rel < -25):
                before = builder.phase(signals[name],a-pre,a)
                during = builder.phase(signals[name],a,b)
                after = builder.phase(signals[name],b,b+builder.post_seconds)
                extreme.append(dict(event_id=e['event_id'], scope=scope, entity=code, signal=name,
                                    baseline=median(v for _,v in before), event=median(v for _,v in during) if during else None,
                                    post=median(v for _,v in after) if after else None, relative_drop_pct=rel,post_pct=rec))
        def overlap(x,y):
            if x>=y:return None
            return builder.overlap_score(signals['bgp'],signals['ap'],evaluate('bgp',x,y)[1],evaluate('ap',x,y)[1],x,y)[0]
        nominal[names[-1]] = overlap(a,b)
        shifted[names[-1]] = [overlap(x,y) for x,y in variants(a,b,600)]
        for feature in names:
            v = nominal[feature]
            published = float(e[feature]) if e[feature] else None
            if (v is None)!=(published is None) or (v is not None and published is not None and abs(v-published)>1e-6):
                discrepancies[feature] += 1
            attempts = shifted[feature]
            valid = [x for x in attempts if x is not None]
            comparison.append(dict(event_id=e['event_id'],scope=scope,feature=feature,nominal=v,
                                   valid_shifts=len(valid),
                                   max_abs_change=max(abs(x-v) for x in valid) if v is not None and valid else None))
    if i%400==0:print('Entities checked',i,flush=True)

details = pd.DataFrame(comparison)
print('Nominal differences',dict(discrepancies),flush=True)
assert not discrepancies
def material(feature):
    return .1 if feature.endswith(('fraction','overlap')) else 10
summary = []
for scope, frames in [('all',details),*details.groupby('scope')]:
    for feature,d in frames.groupby('feature',sort=False):
        base = d[d.nominal.notna()]
        lost = base.valid_shifts.lt(4)
        paired = base[~lost]
        delta = paired.max_abs_change
        summary.append(dict(scope=scope,feature=feature,total=len(d),available=len(base),
                            lost_in_any_shift=int(lost.sum()),all_shifts_valid=len(paired),
                            p50_max_change=delta.median(),p90_max_change=delta.quantile(.9),
                            material_threshold=material(feature),
                            material_change=int(delta.ge(material(feature)).sum())))
result = pd.DataFrame(summary)
result.to_csv(target/'summary.csv',index=False,float_format='%.6g')
outliers = pd.DataFrame(extreme)
outliers.to_csv(target/'ratio-outliers.csv',index=False,float_format='%.6g')
print(result[result.scope=='all'].to_string(index=False))
for signal,d in outliers.groupby('signal'):
    print(signal,len(d),'baseline <= 5',sum(d.baseline<=5),d.nlargest(2,'post_pct').to_dict('records'))
frame = pd.DataFrame(cohort)
for feature in names:
    frame[feature] = pd.to_numeric(frame[feature])
for scope,d in [('all',frame),*frame.groupby('scope')]:
    four = ['bgp_relative_drop_pct','ap_relative_drop_pct','bgp_longest_drop_minutes','ap_longest_drop_minutes']
    print(scope,len(d), 'core four',d[four].notna().all(axis=1).sum(),
          'core + overlap',d[four+[names[-1]]].notna().all(axis=1).sum(),
          'all 13',d[names].notna().all(axis=1).sum(),
          'rho',*[round(d[[a,b]].corr(method='spearman').iloc[0,1],2) for a,b in [
              ('bgp_longest_drop_minutes','bgp_drop_persistence_fraction'),
              ('ap_relative_drop_pct','ap_deepest_sustained_drop_pct'),
              ('bgp_drop_persistence_fraction','bgp_ap_drop_overlap')]])

