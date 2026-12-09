import collections as C
from bisect import bisect_left
import csv
import datetime as D
import hashlib
import json
import math
import statistics
import sys
from pathlib import Path

repo, out = map(Path, sys.argv[1:3])
metadata = repo / 'data/processed/metadata_v1'
bulk = repo / 'data/processed/bulk_signals_v1'
raw = repo / 'data/raw'
cache = raw / 'ioda_api/bulk_v1'
settings = {'bgp': ('bgp', 300, 86400), 'ap': ('ping-slash24', 600, 604800)}
drop_ratio = 0.8
recovery_ratio = 0.9
coverage_ratio = 0.8
half_hour = 1800
post_seconds = 7200
metrics = ('relative_drop_pct', 'deepest_sustained_drop_pct',
           'longest_drop_minutes', 'drop_persistence_fraction',
           'post_event_recovery_pct_of_baseline', 'recovery_minutes')

def csv_rows(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))

def utc(epoch):
    return D.datetime.fromtimestamp(epoch, D.timezone.utc).isoformat()

def expected(a, b, step):
    return -(-b // step) - -(-a // step)

def phase(samples, a, b):
    timestamp = lambda item: item[0]
    return samples[bisect_left(samples,a,key=timestamp):bisect_left(samples,b,key=timestamp)]

def coverage(rows, a, b, step):
    n = expected(a, b, step)
    return min(1, len(rows) / n) if n else 0.0

def contiguous_runs(samples, step, condition):
    run = []
    for t, v in samples:
        if run and (t - run[-1][0] != step or not condition(v)):
            yield run
            run = []
        if condition(v):
            run.append((t, v))
    if run:
        yield run

def features(samples, a, b, step, before_seconds):
    pre = phase(samples, a-before_seconds, a)
    event = phase(samples, a, b)
    post = phase(samples, b, b+post_seconds)
    base_cov = coverage(pre,a-before_seconds,a,step)
    event_cov = coverage(event,a,b,step)
    post_cov = coverage(post,b,b+post_seconds,step)
    result = dict.fromkeys(metrics)
    result.update(baseline_numeric_fraction=base_cov, event_numeric_fraction=event_cov,
                  post_numeric_fraction=post_cov, recovery_status='insufficient_baseline')
    if base_cov < coverage_ratio:
        return result, None
    baseline = statistics.median(v for _,v in pre)
    if baseline <= 0:
        result['recovery_status'] = 'nonpositive_baseline'
        return result, None
    if post_cov >= coverage_ratio:
        result['post_event_recovery_pct_of_baseline'] = 100 * statistics.median(v for _,v in post) / baseline
    if event_cov < coverage_ratio or len(event) < 3:
        result['recovery_status'] = 'insufficient_event_coverage'
        return result, None
    result['relative_drop_pct'] = 100 * (1-statistics.median(v for _,v in event)/baseline)
    depressed = lambda v: v < drop_ratio*baseline
    runs = list(contiguous_runs(event,step,depressed))
    result['longest_drop_minutes'] = max((min(b,r[-1][0]+step)-r[0][0] for r in runs),default=0)/60
    observed_duration = sum(min(b,t+step)-t for t,v in event)
    result['drop_persistence_fraction'] = sum(min(b,t+step)-t for t,v in event if depressed(v))/observed_duration
    width = half_hour//step
    troughs = []
    for run in contiguous_runs(event,step,lambda v: True):
        for i in range(len(run)-width+1):
            window = run[i:i+width]
            if window[0][0]+half_hour <= b:
                troughs.append((statistics.median(v for _,v in window),window[-1][0]))
    if not troughs:
        result['recovery_status'] = 'no_complete_30min_trough_window'
        return result, baseline
    trough, trough_time = min(troughs)
    result['deepest_sustained_drop_pct'] = 100*(1-trough/baseline)
    if not depressed(trough):
        result['recovery_status'] = 'no_sustained_drop'
        return result, baseline
    later = [(t,v) for t,v in event+post if t > trough_time]
    for run in contiguous_runs(later,step,lambda v: v >= recovery_ratio*baseline):
        if len(run) >= width and run[0][0]+half_hour <= b+post_seconds:
            result['recovery_minutes'] = (run[0][0]-trough_time)/60
            result['recovery_status'] = 'observed'
            break
    else:
        result['recovery_status'] = 'return_not_observed'
    return result, baseline

def overlap_score(bgp, ap, bgp_base, ap_base, a, b):
    if bgp_base is None or ap_base is None:
        return None, 0
    bmap, amap = dict(phase(bgp,a,b)), dict(phase(ap,a,b))
    starts = range(-(-a//600)*600,b-600+1,600)
    bins = [(statistics.median([bmap[t],bmap[t+300]]) < drop_ratio*bgp_base,
             amap[t] < drop_ratio*ap_base)
            for t in starts if t in bmap and t+300 in bmap and t in amap]
    if not starts or len(bins) < max(3,math.ceil(coverage_ratio*len(starts))):
        return None,len(bins)
    union = sum(x or y for x,y in bins)
    return (sum(x and y for x,y in bins)/union if union else None),len(bins)

def flag(value):
    return {'true':True,'false':False}.get(value.strip().lower())

def signal_points(requests, source, scope, code, step):
    points = {}
    for r in requests:
        if not r.get('numeric_samples'):
            continue
        key=hashlib.sha256(r['request_url'].encode()).hexdigest()
        body=(cache/f'{key}.json').read_bytes()
        if hashlib.sha256(body).hexdigest()!=r['raw_sha256']:
            raise ValueError(f'Cache checksum mismatch for {key}')
        a,b=r['request_from'],r['request_until']
        for group in json.loads(body)['data']:
            for s in group:
                if (s['datasource'],s['entityType'],str(s['entityCode']),s['step']) != (source,scope,code,step):
                    continue
                for i,v in enumerate(s['values']):
                    t=s['from']+i*step
                    if a<=t<b and type(v) in (int,float) and math.isfinite(v):
                        if t in points and points[t]!=v:
                            raise ValueError(f'Conflicting cached samples at {scope}/{code}/{source}/{t}')
                        points[t]=v
    return sorted(points.items())

def main():
    audit=json.loads((out/'ioda-ibr-window-audit/event-results.json').read_text(encoding='utf-8'))
    if len(audit)!=4915:
        raise ValueError('Unexpected event cohort size')
    candidates=C.defaultdict(list)
    for e in audit:
        candidates[e['scope'],e['code']].append(e)
    canon={r['event_id']:r for r in csv_rows(metadata/'canonical_events.csv')}
    docs=csv_rows(raw/'investigated_ioda/Investigated IODA outages - Combined.csv')
    columns={k.strip():k for k in docs[0]}
    by_request={}
    with (bulk/'request_results.jsonl').open(encoding='utf-8') as f:
        for line in f:
            r=json.loads(line)
            by_request[r['request_id']]=r
    requests=C.defaultdict(list)
    for r in by_request.values():
        requests[r['entity_type'],r['entity_code'],r['datasource']].append(r)
    rows, disagreements=C.defaultdict(list),C.Counter()
    for i,((scope,code),events) in enumerate(sorted(candidates.items()),1):
        signal={}
        for name,(source,step,pre) in settings.items():
            used=[r for r in requests[scope,code,source] if any(r['request_from'] < e['end']+post_seconds and e['start']-pre < r['request_until'] for e in events)]
            signal[name]=signal_points(used,source,scope,code,step)
        for e in events:
            a,b=e['start'],e['end']
            m=canon[e['event_id']]
            original=docs[int(m['source_record'])-2]
            row=dict(event_id=e['event_id'],source_record=m['source_record'],country=m['country_canonical'] or m['country_raw'],
                     country_code=m['country_code'],scope=scope,ioda_entity_code=code,
                     asn=code if scope=='asn' else m['as_raw'],
                     region=m['region_raw'],start_utc=utc(a),end_utc=utc(b))
            for label, abbr in [('BGP','bgp'),('AP','ap'),('IBR','ibr')]:
                human=flag(original[columns[f'IODA {label} visible by human']])
                auto=flag(original[columns[f'IODA {label} Auto Alert']])
                row[f'{abbr}_human_visible']=human
                row[f'{abbr}_auto_alert']=auto
                mismatch=None if human is None or auto is None else human!=auto
                row[f'{abbr}_human_auto_disagree']=mismatch
                if mismatch:
                    disagreements[abbr,'human_only' if human else 'alert_only']+=1
            baselines={}
            for name,(_,step,pre) in settings.items():
                vals,baselines[name]=features(signal[name],a,b,step,pre)
                row.update({f'{name}_{k}':v for k,v in vals.items()})
            row['bgp_ap_drop_overlap'],row['bgp_ap_joint_observed_bins']=overlap_score(signal['bgp'],signal['ap'],baselines['bgp'],baselines['ap'],a,b)
            row['ibr_in_event_numeric_samples']=e['numeric']+e.get('followup_numeric_samples',0)
            rows[scope].append(row)
        if i%200==0:
            print(f'Processed {i} entities',flush=True)
    result=sorted((r for rr in rows.values() for r in rr),key=lambda r:int(r['source_record']))
    fields=[f'{s}_{k}' for s in settings for k in metrics]+['bgp_ap_drop_overlap']
    assert len(result)==len({r['event_id'] for r in result})==4915 and len(fields)==13
    assert all(r[k] is None or math.isfinite(r[k]) for r in result for k in fields)
    with (out/'IODA-outage-features.csv').open('w',encoding='utf-8',newline='') as f:
        writer=csv.DictWriter(f,list(result[0]))
        writer.writeheader()
        for r in result:
            writer.writerow({k:round(v,6) if type(v) is float else v for k,v in r.items()})
    print('Feature availability', {k:sum(r[k] is not None for r in result) for k in fields},flush=True)
    print('Complete rows by scope', {s:sum(all(r[k] is not None for k in fields) for r in rr) for s,rr in rows.items()},flush=True)
    print('Rows with any feature',sum(any(r[k] is not None for k in fields) for r in result),flush=True)
    print('Rows with disagreement',sum(any(r[f'{s}_human_auto_disagree'] for s in ('bgp','ap','ibr')) for r in result),flush=True)
    print('Disagreements', sorted(disagreements.items()),flush=True)
    print('Recovery status', {s:dict(C.Counter(r[f'{s}_recovery_status'] for r in result)) for s in settings},flush=True)

if __name__=='__main__':
    main()

