"""Scope-matched supplementary IODA collection for the existing 68-record cohort.

Preserves structured samples and all subtypes. Does not resample or engineer features.
"""
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import csv
import json
import math
from pathlib import Path

from export_signal_values import read_csv
from ioda_signals import Client, iter_series, save_json, sha, write_csv

SCOPE_POLICY = {
    'gtr': ('country',),
    'mozilla': ('country', 'region'),
    'upstream-delay-penult-asns': ('asn',),
    'upstream-delay-penult-e2e-latency': ('asn',),
}


def plan_requests(events, requests):
    windows = defaultdict(set)
    for row in requests:
        if row['datasource'] == 'bgp':
            windows[row['event_id']].add((int(row['request_from']), int(row['request_until'])))
    plan = []
    for event in events:
        if event['event_id'] not in windows:
            raise ValueError('Missing original measurement window')
        for source, scopes in SCOPE_POLICY.items():
            applicable = event['entity_type'] in scopes
            for start, end in sorted(windows[event['event_id']]) if applicable else [('', '')]:
                plan.append({'event_id':event['event_id'],'country':event['country'],
                             'entity_type':event['entity_type'],'entity_code':event['entity_code'],
                             'datasource':source,'request_from':start,'request_until':end,
                             'plan_status':'scheduled' if applicable else 'not_requested_scope_policy',
                             'scope_relation':'same_entity' if applicable else 'not_applicable_to_documented_scope'})
    return plan


def finite_number(value):
    return isinstance(value,(int,float)) and not isinstance(value,bool) and math.isfinite(value)


def numeric_components(value, prefix=''):
    """Retain named numerical fields; do not invent names/semantics for array positions."""
    if finite_number(value):
        return {prefix or 'value':value}
    if isinstance(value,dict):
        result={}
        for key,item in value.items():
            result.update(numeric_components(item, (prefix+'.' if prefix else '')+str(key)))
        return result
    return {}


def sample_state(value):
    if value is None:return 'null'
    if finite_number(value):return 'numeric_scalar'
    if isinstance(value,(dict,list)):return 'structured'
    return 'invalid'


def inspect_series(series, request, index):
    if not finite_number(series.get('step')) or series['step']<=0 or not finite_number(series.get('from')):
        raise ValueError('Invalid series sampling metadata')
    native=series.get('nativeStep')
    if not finite_number(native) or native<=0:
        raise ValueError('Missing/invalid native step; refusing assumed sampling rate')
    start,end=request['request_from'],request['request_until']
    exported=[]
    for i,value in enumerate(series['values']):
        stamp=series['from']+i*series['step']
        if not start<=stamp<end:continue
        state=sample_state(value)
        exported.append({'timestamp_utc':datetime.fromtimestamp(stamp,timezone.utc).isoformat(),
                         'timestamp_epoch':stamp,'value':value if state=='numeric_scalar' else '',
                         'value_state':state,
                         'structured_value_json':json.dumps(value,separators=(',',':'),ensure_ascii=True) if state=='structured' else '',
                         'numeric_components_json':json.dumps(numeric_components(value),separators=(',',':')) if state=='structured' else '',
                         'subtype':series.get('subtype',''),'step_seconds':series['step'],
                         'native_step_seconds':native,'series_index':index,'sample_index':i})
    counts=Counter(r['value_state'] for r in exported)
    expected=math.ceil((end-start)/native)
    fraction=min(1.0,counts['numeric_scalar']/expected) if expected else 0
    downsampled=series['step']>native
    if counts['structured'] or counts['invalid'] or downsampled:
        status='needs_schema_review'
    elif not counts['numeric_scalar']:
        status='no_numeric_scalar_samples'
    elif fraction>=.95:
        status='covered'
    else:
        status='partial'
    return {'series_index':index,'subtype':series.get('subtype',''),'status':status,
            'returned_sample_rows':len(exported),'numeric_scalar_samples':counts['numeric_scalar'],
            'null_samples':counts['null'],'structured_samples':counts['structured'],'invalid_samples':counts['invalid'],
            'expected_native_samples':expected,'numeric_coverage_fraction':round(fraction,6),
            'step_seconds':series['step'],'native_step_seconds':native,'downsampled':downsampled}, exported


def inspect_payload(payload, request):
    if payload.get('error') or not isinstance(payload.get('data'),list):
        raise ValueError('Unexpected/error API payload')
    returned=list(iter_series(payload['data']))
    selected=[r for r in returned if (r.get('entityType'),str(r.get('entityCode')),r.get('datasource')) ==
              (request['entity_type'],request['entity_code'],request['datasource'])]
    if returned and not selected:
        raise ValueError('Returned entity/datasource does not match request')
    summaries,samples=[],[]
    for i,series in enumerate(selected):
        summary,values=inspect_series(series,request,i)
        summaries.append(summary)
        samples.extend(values)
    return summaries,samples


VALUE_FIELDS=['event_id','source_record','country','entity_type','entity_code','datasource','scope_relation',
              'timestamp_utc','timestamp_epoch','value','value_state','units','subtype','step_seconds','native_step_seconds',
              'structured_value_json','numeric_components_json','raw_file','raw_sha256','series_index','sample_index']
REQUEST_FIELDS=['event_id','country','entity_type','entity_code','datasource','request_from','request_until',
                'scope_relation','status','series_count','numeric_scalar_samples','null_samples','structured_samples',
                'request_url','raw_file','raw_sha256','error']
SERIES_FIELDS=['event_id','datasource','request_from','request_until','raw_file','series_index','subtype','status',
               'returned_sample_rows','numeric_scalar_samples','null_samples','structured_samples','invalid_samples',
               'expected_native_samples','numeric_coverage_fraction','step_seconds','native_step_seconds','downsampled']


def main(args):
    repo=args.repo.resolve()
    output=repo/'data/processed/supplementary_signals_v1'
    output.mkdir(parents=True,exist_ok=True)
    cache=repo/'data/raw/ioda_api/supplementary_v1'
    client=Client(cache,offline=args.offline)
    metadata,_=client.get('/datasources/')
    units={r['datasource']:r['units'] for r in metadata['data']}
    if not set(SCOPE_POLICY).issubset(units):
        raise ValueError('Selected source is absent from current datasource metadata')
    events=read_csv(repo/'data/processed/signal_values_68/event_index.csv')
    requests=[]
    for folder in ('signal_pilot_v1','signal_metadata_extension_v1'):
        requests.extend(read_csv(repo/'data/processed'/folder/'pilot_coverage.csv'))
    plan=plan_requests(events,requests)
    write_csv(output/'collection_plan.csv',plan,list(plan[0]))
    write_csv(output/'event_index.csv',events,list(events[0]))
    lookup={r['event_id']:r for r in events}
    save_json(output/'configuration.json',{'input_event_index_sha256':sha((repo/'data/processed/signal_values_68/event_index.csv').read_bytes()),
              'collector_sha256':sha(Path(__file__).read_bytes()),'scope_policy':SCOPE_POLICY,
              'gtr_choice':'gtr default WEB_SEARCH observed in discovery; actual returned subtypes preserved',
              'gtr_norm_not_selected':'Default BLENDED subtype in discovery; avoid treating it as the same product or an independent source',
              'scope_fallbacks':'None: country GTR is not substituted for region/global-ASN measurements',
              'time_windows':'Reuse original BGP request windows including existing padding and chunking',
              'structured_sample_policy':'Preserve JSON and named numeric components; require schema review before features',
              'imputation':'None','maxPoints':10000})
    results,series_rows=[],[]
    states=Counter()
    scheduled=[r for r in plan if r['plan_status']=='scheduled']
    with (output/'signal_values.csv').open('w',encoding='utf-8',newline='') as handle:
        writer=csv.DictWriter(handle,fieldnames=VALUE_FIELDS)
        writer.writeheader()
        for i,request in enumerate(scheduled,1):
            record={k:request[k] for k in ('event_id','country','entity_type','entity_code','datasource','request_from','request_until','scope_relation')}
            record.update({'status':'request_failed','series_count':0,'numeric_scalar_samples':0,'null_samples':0,'structured_samples':0,
                           'request_url':'','raw_file':'','raw_sha256':'','error':''})
            try:
                payload,meta=client.get(f'/signals/raw/{request["entity_type"]}/{request["entity_code"]}',
                                        {'from':request['request_from'],'until':request['request_until'],
                                         'datasource':request['datasource'],'maxPoints':10000})
                raw_file=(cache/(sha(meta['url'].encode())+'.json')).relative_to(repo).as_posix()
                record.update({'request_url':meta['url'],'raw_sha256':meta['sha256'],'raw_file':raw_file})
                summaries,samples=inspect_payload(payload,request)
                record['series_count']=len(summaries)
                for key in ('numeric_scalar_samples','null_samples','structured_samples'):
                    record[key]=sum(r[key] for r in summaries)
                if not summaries:record['status']='empty_response'
                elif any(r['status']=='needs_schema_review' for r in summaries):record['status']='needs_schema_review'
                elif all(r['status']=='covered' for r in summaries):record['status']='covered'
                elif record['numeric_scalar_samples']:record['status']='partial'
                else:record['status']='no_numeric_scalar_samples'
                for summary in summaries:
                    series_rows.append(dict({k:request[k] for k in ('event_id','datasource','request_from','request_until')},
                                            raw_file=raw_file,**summary))
                for sample in samples:
                    base={k:request[k] for k in ('event_id','country','entity_type','entity_code','datasource','scope_relation')}
                    base.update({'source_record':lookup[request['event_id']]['source_record'],'units':units[request['datasource']],
                                 'raw_file':raw_file,'raw_sha256':meta['sha256']})
                    writer.writerow(dict(base,**sample))
                    states[(request['datasource'],sample['value_state'])]+=1
            except (RuntimeError,ValueError,KeyError,TypeError,OverflowError) as exc:
                record['error']=str(exc)
            results.append(record)
            write_csv(output/'request_coverage.csv',results,REQUEST_FIELDS)
            if i%10==0 or i==len(scheduled):
                handle.flush()
                print(f'Supplementary requests {i}/{len(scheduled)}:',dict(Counter(r['status'] for r in results)),flush=True)
    write_csv(output/'series_coverage.csv',series_rows,SERIES_FIELDS)
    event_sources=defaultdict(list)
    for record in results:event_sources[(record['event_id'],record['datasource'])].append(record)
    event_coverage=[]
    for event in events:
        for source in SCOPE_POLICY:
            records=event_sources.get((event['event_id'],source),[])
            numeric=sum(r['numeric_scalar_samples'] for r in records)
            structured=sum(r['structured_samples'] for r in records)
            if not records:status='not_requested_scope_policy'
            elif any(r['status']=='request_failed' for r in records):status='request_failure_present'
            elif any(r['status']=='needs_schema_review' for r in records):status='needs_schema_review'
            elif all(r['status']=='covered' for r in records):status='covered'
            elif numeric:status='partial'
            elif all(r['status']=='empty_response' for r in records):status='empty_response'
            else:status='no_numeric_scalar_samples'
            event_coverage.append({'event_id':event['event_id'],'source_record':event['source_record'],'country':event['country'],
                                   'entity_type':event['entity_type'],'entity_code':event['entity_code'],'datasource':source,
                                   'status':status,'requests':len(records),'numeric_scalar_samples':numeric,'structured_samples':structured})
    write_csv(output/'event_signal_coverage.csv',event_coverage,list(event_coverage[0]))
    per_source={}
    for source in SCOPE_POLICY:
        covered=[r for r in event_coverage if r['datasource']==source]
        per_source[source]={'event_status_counts':dict(Counter(r['status'] for r in covered)),
                            'numeric_scalar_samples':states[(source,'numeric_scalar')],
                            'null_samples':states[(source,'null')],'structured_samples':states[(source,'structured')],
                            'returned_subtypes':sorted({r['subtype'] for r in series_rows if r['datasource']==source})}
    summary={'cohort_records':len(events),'scope_policy':SCOPE_POLICY,'scheduled_request_records':len(scheduled),
             'request_status_counts':dict(Counter(r['status'] for r in results)),
             'export_sample_rows':sum(states.values()),'per_source':per_source,
             'limitations':['Empty responses establish only results for these particular entities/windows.',
                            'Skipped scopes are not missing measurements or proof of unsupported API combinations.',
                            'Coverage is tracked separately for each returned subtype; structured samples require review.',
                            'Existing BGP/AP/IBR exports unchanged. No interpolation, resampling, or outage feature extraction.']}
    save_json(output/'summary.json',summary)
    print(json.dumps(summary,indent=2),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo',type=Path,default=Path('.'))
    parser.add_argument('--offline',action='store_true')
    main(parser.parse_args())
