"""Rebuild the frozen IODA signal features offline from recovered measurement caches.

The calculation functions below are recovered from the original builder. The CLI
adds UTC backfill, source-cohort reconstruction, provenance and complete comparison.
No network access or model fitting is performed. Existing feature/model files are inputs only.
"""
import argparse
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

def signal_points(requests, source, scope, code, step, cache, verified=None):
    points = {}
    for r in requests:
        if not r.get('numeric_samples'):
            continue
        key=hashlib.sha256(r['request_url'].encode()).hexdigest()
        body=(cache/f'{key}.json').read_bytes()
        if hashlib.sha256(body).hexdigest()!=r['raw_sha256']:
            raise ValueError(f'Cache checksum mismatch for {key}')
        if verified is not None:
            verified[str((cache/f'{key}.json').resolve())] = r['raw_sha256']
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


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def epoch(text):
    value = D.datetime.fromisoformat(text)
    # Original documentation timestamps are UTC even when no offset is written.
    if value.tzinfo is None:
        value = value.replace(tzinfo=D.timezone.utc)
    return int(value.timestamp())


def source_cohort(repo):
    """Recreate the original cohort using documented times, never dashboard bounds."""
    processed = repo/'data/processed/metadata_v1'
    docs = csv_rows(repo/'data/raw/investigated_ioda/Investigated IODA outages - Combined.csv')
    canonical = csv_rows(processed/'canonical_events.csv')
    groups = json.loads((processed/'possible_duplicate_groups.json').read_text(encoding='utf8'))
    group = {eid:i for i,item in enumerate(groups) for eid in item['event_ids']}
    flags = [k for k in docs[0] if k.strip().lower().startswith('ioda ')
             and ('alert' in k.lower() or 'human' in k.lower())]
    core = ('country_code','entity_type','entity_code','scope_canonical','begin_normalized','end_normalized')
    exact, seen, events = set(), set(), []
    for row in canonical:
        if not (row['year'].isdigit() and int(row['year'])>=2022 and row['entity_code']):
            continue
        eid = row['event_id']; original = docs[int(row['source_record'])-2]
        full = tuple(original.values())
        key = (group.get(eid),)+tuple(row[k] for k in core)+tuple(original[k].strip().lower() for k in flags)
        if full in exact or (eid in group and key in seen):
            continue
        exact.add(full); seen.add(key)
        if not (row['begin_normalized'] and row['end_normalized']):
            continue
        a,b = map(epoch,(row['begin_normalized'],row['end_normalized']))
        if a<b:
            events.append(dict(event_id=eid,scope=row['entity_type'],code=row['entity_code'],start=a,end=b))
    return events,{row['event_id']:row for row in canonical},docs


def request_index(path):
    """Keep the last durable record for each request, including retry outcomes."""
    latest = {}
    with path.open(encoding='utf8') as stream:
        for line in stream:
            if line.strip():
                record = json.loads(line); latest[record['request_id']] = record
    grouped = C.defaultdict(list)
    for record in latest.values():
        grouped[record['entity_type'],record['entity_code'],record['datasource']].append(record)
    return grouped,len(latest)


def merged_points(base_requests, extra_requests, source, scope, code, step,
                  bulk_cache, utc_cache, verified, conflicts):
    """UTC backfill fills gaps; original numeric values win shared timestamps."""
    newer = dict(signal_points(extra_requests,source,scope,code,step,utc_cache,verified))
    original = dict(signal_points(base_requests,source,scope,code,step,bulk_cache,verified))
    conflicts[source] += sum(t in newer and newer[t]!=v for t,v in original.items())
    newer.update(original)
    return sorted(newer.items()),sorted(original.items())


def gap_ibr_points(requests,scope,code,folder,verified):
    points = {}
    for record in requests:
        if record.get('purpose')!='gap' or not record.get('numeric'):
            continue
        if (record['scope'],record['code'])!=(scope,code):
            continue
        key=hashlib.sha256(record['url'].encode()).hexdigest()
        path=folder/f'{key}.json'; body=path.read_bytes()
        metadata=json.loads((folder/f'{key}.meta.json').read_text(encoding='utf8'))
        actual=hashlib.sha256(body).hexdigest()
        if actual!=metadata['sha256']:
            raise ValueError('Targeted IBR checksum mismatch: '+str(path))
        verified[str(path.resolve())]=actual
        for group in json.loads(body)['data']:
            for series in group:
                if (series['entityType'],str(series['entityCode']),series['datasource'])!=(scope,code,'merit-nt'):
                    continue
                if series['step']!=300:
                    raise ValueError('Unexpected targeted IBR sampling interval')
                for i,value in enumerate(series['values']):
                    t=series['from']+i*series['step']
                    if record['start']<=t<record['end'] and type(value) in (int,float) and math.isfinite(value):
                        if t in points and points[t]!=value:
                            raise ValueError('Conflicting targeted IBR measurements')
                        points[t]=value
    return sorted(points.items())


def normalized(row):
    return {k:'' if v is None else str(round(v,6)) if type(v) is float else str(v) for k,v in row.items()}


def write_csv(path,rows,fields=None):
    with path.open('w',encoding='utf8',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=fields or list(rows[0]),lineterminator='\n')
        writer.writeheader(); writer.writerows(rows)


def compare(rebuilt,published,output):
    expected={r['event_id']:r for r in published}
    actual={r['event_id']:r for r in rebuilt}
    if len(expected)!=len(published) or len(actual)!=len(rebuilt):
        raise ValueError('Duplicate event IDs in comparison')
    if expected.keys()!=actual.keys():
        raise ValueError('Rebuilt and published event IDs differ')
    if set(published[0])!=set(rebuilt[0]):
        raise ValueError('Rebuilt and published columns differ')
    numeric={f'{name}_{metric}' for name in settings for metric in metrics}
    numeric.update(f'{name}_{phase}_numeric_fraction' for name in settings for phase in ('baseline','event','post'))
    numeric.update(['bgp_ap_drop_overlap','bgp_ap_joint_observed_bins','ibr_in_event_numeric_samples'])
    differences=[]; summary=[]
    for column in published[0]:
        missing_mismatches,value_mismatches=0,0; largest=0.0
        for eid,old in expected.items():
            x,y=old[column],actual[eid][column]
            if bool(x)!=bool(y):
                missing_mismatches+=1
            elif column in numeric and x:
                delta=abs(float(x)-float(y));largest=max(largest,delta)
                if not math.isfinite(delta) or delta>1e-6:value_mismatches+=1
                else:continue
            elif x==y:
                continue
            else:
                value_mismatches+=1
            differences.append(dict(event_id=eid,column=column,published=x,rebuilt=y))
        summary.append(dict(column=column,observations=len(expected),published_available=sum(bool(r[column]) for r in published),
                            rebuilt_available=sum(bool(r[column]) for r in rebuilt),missing_mismatches=missing_mismatches,
                            value_mismatches=value_mismatches,max_absolute_difference=largest if column in numeric else ''))
    write_csv(output/'column_comparison.csv',summary)
    write_csv(output/'differences.csv',differences,['event_id','column','published','rebuilt'])
    return summary,differences


def rebuild(repo,output,provenance=None):
    repo=repo.resolve();output=output.resolve()
    if output==repo or any(output.is_relative_to(repo/p) for p in ['.git','.venv','data','notebooks','tools','scripts','tests','src','docs','results']):
        raise ValueError('Use a separate output directory outside frozen project inputs and results')
    output.mkdir(parents=True,exist_ok=True)
    provenance=(provenance or repo/'data/processed/feature_provenance').resolve()
    source=repo/'data/processed/IODA-outage-features.csv';source_hash=digest(source)
    published=csv_rows(source)
    receipt=json.loads((provenance/'recovery_manifest.json').read_text(encoding='utf8'))
    # All recovered source files, including empty-response and null-only payloads.
    for item in receipt['files']:
        if digest(repo/item['path'])!=item['sha256']:
            raise ValueError('Recovered input checksum mismatch: '+item['path'])
    recovered=json.loads((provenance/'event-results.json').read_text(encoding='utf8'))
    audit={e['event_id']:e for e in recovered}
    events,canonical,docs=source_cohort(repo)
    if len(audit)!=len(recovered) or {e['event_id'] for e in events}!=audit.keys():
        raise ValueError('Reconstructed source cohort disagrees with recovered event audit')
    for e in events:
        saved=audit[e['event_id']]
        if any(e[k]!=saved[k] for k in ('scope','code','start','end')):
            raise ValueError('Documented UTC bounds/entity disagree with audit: '+e['event_id'])
    bulk_path=repo/'data/processed/bulk_signals_v1/request_results.jsonl'
    utc_path=provenance/'utc_request_results.jsonl'
    base,base_count=request_index(bulk_path);extra,extra_count=request_index(utc_path)
    followups=json.loads((provenance/'follow-up-results.json').read_text(encoding='utf8'))
    grouped=C.defaultdict(list)
    for e in events:grouped[e['scope'],e['code']].append(e)
    columns={k.strip():k for k in docs[0]}
    verified={};conflicts=C.Counter();rows=[];ibr_base_mismatches=[]
    bulk_cache=repo/'data/raw/ioda_api/bulk_v1'
    utc_cache=repo/'data/raw/ioda_api/utc_v1'
    gap_cache=repo/'data/raw/ioda_api/ibr_gap_v1'
    for i,((scope,code),group_events) in enumerate(sorted(grouped.items()),1):
        signals={}
        for name,(source_name,step,pre) in {**settings,'ibr':('merit-nt',300,0)}.items():
            def relevant(records):
                return [r for r in records if any(r['request_from']<e['end']+(post_seconds if name!='ibr' else 0)
                         and e['start']-pre<r['request_until'] for e in group_events)]
            signals[name],original=merged_points(relevant(base[scope,code,source_name]),relevant(extra[scope,code,source_name]),
                source_name,scope,code,step,bulk_cache,utc_cache,verified,conflicts)
            if name=='ibr':original_ibr=original
        prior=gap_ibr_points(followups,scope,code,gap_cache,verified) if any(audit[e['event_id']]['gaps'] for e in group_events) else []
        for e in group_events:
            a,b=e['start'],e['end'];m=canonical[e['event_id']];old=docs[int(m['source_record'])-2]
            row=dict(event_id=e['event_id'],source_record=m['source_record'],country=m['country_canonical'] or m['country_raw'],
                     country_code=m['country_code'],scope=scope,ioda_entity_code=code,asn=code if scope=='asn' else m['as_raw'],
                     region=m['region_raw'],start_utc=utc(a),end_utc=utc(b))
            for label,abbr in [('BGP','bgp'),('AP','ap'),('IBR','ibr')]:
                human=flag(old[columns[f'IODA {label} visible by human']]);auto=flag(old[columns[f'IODA {label} Auto Alert']])
                row.update({f'{abbr}_human_visible':human,f'{abbr}_auto_alert':auto,
                            f'{abbr}_human_auto_disagree':None if human is None or auto is None else human!=auto})
            baselines={}
            for name,(_,step,pre) in settings.items():
                values,baselines[name]=features(signals[name],a,b,step,pre)
                row.update({f'{name}_{k}':v for k,v in values.items()})
            row['bgp_ap_drop_overlap'],row['bgp_ap_joint_observed_bins']=overlap_score(
                signals['bgp'],signals['ap'],baselines['bgp'],baselines['ap'],a,b)
            saved=audit[e['event_id']]
            if len(phase(original_ibr,a,b))!=saved['numeric']:
                ibr_base_mismatches.append(e['event_id'])
            # The original final refinement adds unique numeric timestamps only within
            # the original uncovered gaps. Do not turn spot checks into extra samples.
            stamps={t for t,_ in phase(original_ibr,a,b)}
            stamps.update(t for x,y in saved['gaps'] for t,_ in phase(signals['ibr'],x,y))
            stamps.update(t for x,y in saved['gaps'] for t,_ in phase(prior,x,y))
            row['ibr_in_event_numeric_samples']=len(stamps)
            rows.append(normalized(row))
        if i%400==0:print(f'Processed {i}/{len(grouped)} entities',flush=True)
    rows.sort(key=lambda r:int(r['source_record']))
    target=output/'IODA-outage-features-rebuilt.csv';write_csv(target,rows)
    comparisons,differences=compare(rows,published,output)
    if digest(source)!=source_hash:
        raise ValueError('Published input changed during validation')
    def relative(path):
        path=Path(path)
        return path.relative_to(repo).as_posix() if path.is_relative_to(repo) else str(path)
    input_paths=[repo/'data/raw/investigated_ioda/Investigated IODA outages - Combined.csv',
                 repo/'data/processed/metadata_v1/canonical_events.csv',repo/'data/processed/metadata_v1/possible_duplicate_groups.json',
                 bulk_path,utc_path,provenance/'event-results.json',provenance/'follow-up-results.json',
                 provenance/'recovery_manifest.json',Path(__file__).resolve()]
    manifest={relative(p):digest(p) for p in input_paths}
    manifest.update({relative(p):value for p,value in verified.items()})
    (output/'input_hashes.json').write_text(json.dumps(manifest,indent=2,sort_keys=True),encoding='utf8')
    result=dict(status='passed' if not differences and not ibr_base_mismatches else 'failed',
                observations=len(rows),scopes=dict(C.Counter(r['scope'] for r in rows)),columns_compared=len(comparisons),
                feature_columns=13,feature_cells_checked=13*len(rows),compared_cells=len(comparisons)*len(rows),
                differing_cells=len(differences),ibr_base_count_mismatches=len(ibr_base_mismatches),
                source_cohort_reconstructed=True,documented_utc_bounds_verified=True,
                recovered_files_hash_checked=len(receipt['files']),numeric_raw_payloads_read=len(verified),
                bulk_requests=base_count,utc_requests=extra_count,shared_timestamp_conflicts_preserved_original=dict(conflicts),
                published_sha256=source_hash,rebuilt_sha256=digest(target),
                byte_identical_to_published=digest(target)==source_hash,numeric_tolerance=1e-6,
                no_api_requests=True,no_model_fits=True,published_dataset_modified=False,
                rules=dict(bgp_baseline_hours=24,ap_baseline_days=7,coverage=coverage_ratio,
                    min_event_samples=3,trough_minutes=30,drop_ratio=drop_ratio,recovery_ratio=recovery_ratio,post_hours=2),
                input_hash_manifest='input_hashes.json')
    (output/'verification.json').write_text(json.dumps(result,indent=2),encoding='utf8')
    print(json.dumps(result,indent=2),flush=True)
    if result['status']!='passed':raise ValueError('Feature comparison failed; inspect differences.csv and verification.json')
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo',type=Path,default=Path(__file__).resolve().parents[1])
    parser.add_argument('--output-dir',type=Path,help='Default: <repo>/artifacts/feature_rebuild')
    parser.add_argument('--provenance-dir',type=Path,help='Default: <repo>/data/processed/feature_provenance')
    args=parser.parse_args()
    rebuild(args.repo,args.output_dir or args.repo/'artifacts/feature_rebuild',args.provenance_dir)


if __name__=='__main__':
    main()
