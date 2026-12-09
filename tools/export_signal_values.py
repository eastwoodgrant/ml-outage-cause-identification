"""Export readable timestamped values from the two existing collections, offline."""
import argparse
from collections import Counter, defaultdict
import csv
from datetime import datetime, timezone
import json
import math
from pathlib import Path

from ioda_signals import iter_series, sha, save_json, write_csv


def read_csv(path):
    with path.open(encoding='utf-8', newline='') as handle:
        return list(csv.DictReader(handle))


def unpack(payload, request):
    start, end = int(request['request_from']), int(request['request_until'])
    for series_index, series in enumerate(iter_series(payload.get('data', []))):
        if (series.get('entityType'), str(series.get('entityCode')), series.get('datasource')) != (
                request['entity_type'], request['entity_code'], request['datasource']):
            continue
        for sample_index, value in enumerate(series['values']):
            stamp = series['from'] + sample_index * series['step']
            if not start <= stamp < end:
                continue
            state = 'null' if value is None else 'numeric' if isinstance(value, (int,float)) and not isinstance(value,bool) and math.isfinite(value) else 'invalid'
            yield {'timestamp_utc':datetime.fromtimestamp(stamp,timezone.utc).isoformat(),
                   'timestamp_epoch':stamp, 'value':value if state=='numeric' else '', 'value_state':state,
                   'step_seconds':series['step'],'native_step_seconds':series.get('nativeStep',''),
                   'subtype':series.get('subtype',''),'series_index':series_index,'sample_index':sample_index}


def main(args):
    root=args.repo.resolve()
    cache=root/'data/raw/ioda_api/pilot_v1'
    output=root/'data/processed/signal_values_68'
    output.mkdir(parents=True,exist_ok=True)
    events,requests=[],[]
    for name,selection in [('signal_pilot_v1','pilot_selection.csv'),('signal_metadata_extension_v1','selection.csv')]:
        folder=root/'data/processed'/name
        selected=read_csv(folder/selection)
        for row in selected:
            events.append({'collection':name,'event_id':row['event_id'],'source_record':row['source_record'],
                           'source_id':row.get('source_id',''),'country':row['country'],'year':row['year'],
                           'entity_type':row['entity_type'],'entity_code':row['entity_code'],
                           'documented_begin':row.get('documented_begin',row.get('begin_raw','')),
                           'documented_end':row.get('documented_end',row.get('end_raw','')),
                           'documented_timezone_status':row.get('documented_timezone',row.get('timezone_status',''))})
        requests.extend(dict(row,collection=name) for row in read_csv(folder/'pilot_coverage.csv'))
    if len({r['event_id'] for r in events})!=len(events):
        raise ValueError('Event IDs overlap between collections')
    lookup={r['event_id']:r for r in events}
    units={'bgp':'Visible /24s','ping-slash24':'Up /24s','merit-nt':'Unique Source IPs'}
    fields=['collection','event_id','source_record','source_id','country','entity_type','entity_code',
            'datasource','timestamp_utc','timestamp_epoch','value','value_state','units',
            'step_seconds','native_step_seconds','subtype','raw_file','raw_sha256','series_index','sample_index']
    counts=Counter()
    per_event=Counter()
    with (output/'signal_values.csv').open('w',encoding='utf-8',newline='') as handle:
        writer=csv.DictWriter(handle,fieldnames=fields)
        writer.writeheader()
        for request in requests:
            event=lookup[request['event_id']]
            if not request['request_url']:
                continue
            key=sha(request['request_url'].encode())
            raw_path=cache/(key+'.json')
            body=raw_path.read_bytes()
            if sha(body)!=request['raw_sha256']:
                raise ValueError('Raw response checksum mismatch')
            payload=json.loads(body)
            base={k:event[k] for k in ('collection','event_id','source_record','source_id','country','entity_type','entity_code')}
            base.update({'datasource':request['datasource'],'units':units[request['datasource']],
                         'raw_file':raw_path.relative_to(root).as_posix(),'raw_sha256':request['raw_sha256']})
            for sample in unpack(payload,request):
                writer.writerow(dict(base,**sample))
                counts[sample['value_state']]+=1
                per_event[event['event_id']]+=1
    for event in events:
        event['exported_sample_rows']=per_event[event['event_id']]
    write_csv(output/'event_index.csv',events,list(events[0]))
    request_fields=['collection','event_id','entity_type','entity_code','datasource','request_from','request_until','status','raw_file','request_url']
    index=[]
    for row in requests:
        exported={k:row[k] for k in request_fields if k!='raw_file'}
        exported['raw_file']=('data/raw/ioda_api/pilot_v1/'+sha(row['request_url'].encode())+'.json') if row['request_url'] else ''
        index.append(exported)
    write_csv(output/'request_index.csv',index,request_fields)
    summary={'documentation_records':len(events),'records_with_sample_rows':sum(bool(r['exported_sample_rows']) for r in events),
             'request_records':len(requests),'sample_rows':sum(counts.values()),'sample_states':dict(counts),
             'notes':['One row per event, source, and returned timestamp inside the requested half-open window.',
                      'Null values have blank value cells and value_state=null; zeros remain numeric zero.',
                      'Empty responses have no sample rows; they remain visible in request_index.csv.',
                      'No resampling, interpolation, feature engineering, or UTC inference for documentation dates.',
                      'Repeated documentation records may share a cached measurement window.']}
    save_json(output/'summary.json',summary)
    (output/'README.md').write_text(
        '# Signal values for the 68 collected documentation records\n\n'
        'Open signal_values.csv and filter event_id, source_record, country, or datasource. '
        'The value column contains the actual returned measurement. timestamp_utc is its measurement time.\n\n'
        'event_index.csv lists all 68 documentation records and their documented boundaries. '
        'These boundaries may have an unverified timezone. Measurement timestamps are UTC.\n\n'
        'Blank value cells with value_state=null preserve API nulls. Empty API responses produce no sample rows; '
        'consult request_index.csv to see these cases. No missing values were filled with zero.\n\n'
        'raw_file identifies the original cached JSON relative to the repository root. '
        'The raw API values are in the nested data arrays, with timestamps calculated as from + index * step.\n\n'
        'Reproduce offline from the repository root: python -B tools/export_signal_values.py\n',encoding='utf-8')
    print(json.dumps(summary,indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo',type=Path,default=Path('.'))
    main(parser.parse_args())
