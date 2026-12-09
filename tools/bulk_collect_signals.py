"""Resumable BGP/AP/IBR measurement collection. No outage features are calculated."""
import argparse
from collections import Counter,defaultdict
from datetime import datetime,timezone
import json
import os
from pathlib import Path
import re
import time
import uuid

from export_signal_values import read_csv
from ioda_signals import BASE,Client,COVERAGE_FIELDS,fetch_window,save_json,sha,write_csv

DAY=86400
WEEK=7*DAY
SOURCES=('bgp','ping-slash24','merit-nt')


def now():return datetime.now(timezone.utc).isoformat()


def bounds(row):
    """Choose supported absolute context; do not reinterpret unverified wall times."""
    kind,code=row.get('entity_type',''),row.get('entity_code','')
    if kind not in ('country','region','asn') or not code:
        return None,'unresolved_entity'
    pattern=r'[A-Z]{2}' if kind=='country' else r'\d+'
    if not re.fullmatch(pattern,code):return None,'unsupported_entity_code'
    if row.get('graph_from') and row.get('graph_until'):
        start,end=int(row['graph_from']),int(row['graph_until'])
        basis='linked_ioda_absolute_window'
    elif row.get('begin_utc') and row.get('end_utc') and row.get('timezone_status')=='UTC_legacy_study_convention':
        a,b=datetime.fromisoformat(row['begin_utc']),datetime.fromisoformat(row['end_utc'])
        if a.utcoffset() is None or b.utcoffset() is None:return None,'unsupported_absolute_time_window'
        start,end=int(a.timestamp()),int(b.timestamp())
        basis='legacy_study_utc_convention'
    else:return None,'unsupported_absolute_time_window'
    if not 0<start<=end<4102444800:return None,'invalid_absolute_time_window'
    return (start-7*DAY,end+2*DAY,basis),''


def coalesce_weeks(weeks):
    """Join adjacent required UTC weeks into <=28-day native-resolution requests."""
    chunks=[]
    for stamp in sorted(set(weeks)):
        if chunks and stamp==chunks[-1][1] and chunks[-1][1]-chunks[-1][0]<4*WEEK:
            chunks[-1]=(chunks[-1][0],stamp+WEEK)
        else:chunks.append((stamp,stamp+WEEK))
    return chunks


def request_id(kind,code,start,end,source):
    # The actual raw cache key remains SHA-256 of the canonical API URL.
    return sha(f'{kind}/{code}/{start}/{end}/{source}'.encode())


def build_plan(rows):
    ledger=[]
    needed=defaultdict(set)
    for row in rows:
        chosen,reason=bounds(row)
        record={'event_id':row['event_id'],'source_record':row['source_record'],
                'country':row.get('country_canonical') or row.get('country_raw',''),
                'entity_type':row.get('entity_type',''),'entity_code':row.get('entity_code',''),
                'previous_state':row.get('state',''),'metadata_flags':row.get('flags',''),
                'collection_eligibility':'scheduled' if chosen else 'blocked',
                'block_reason':reason,'window_basis':chosen[2] if chosen else '',
                'context_from':chosen[0] if chosen else '', 'context_until':chosen[1] if chosen else '',
                'event_alignment_verified':False}
        ledger.append(record)
        if chosen:
            start,end,_=chosen
            needed[(record['entity_type'],record['entity_code'])].update(range((start//WEEK)*WEEK,end,WEEK))
    chunks={entity:coalesce_weeks(stamps) for entity,stamps in needed.items()}
    requests=[]
    for (kind,code),intervals in sorted(chunks.items()):
        for start,end in intervals:
            for source in SOURCES:
                requests.append({'request_id':request_id(kind,code,start,end,source),'entity_type':kind,'entity_code':code,
                                 'datasource':source,'request_from':start,'request_until':end,
                                 'priority':'primary' if source!='merit-nt' else 'ibr'})
    cutoff=int(datetime(2022,1,1,tzinfo=timezone.utc).timestamp())
    # BGP/AP first, with modern contexts before purely historical contexts; then IBR.
    requests.sort(key=lambda r:(r['priority']=='ibr',r['request_until']<=cutoff,
                               ('country','region','asn').index(r['entity_type']),r['entity_code'],r['request_from'],
                               SOURCES.index(r['datasource'])))
    links=[]
    for row in ledger:
        if row['collection_eligibility']!='scheduled':continue
        for start,end in chunks[(row['entity_type'],row['entity_code'])]:
            if start<row['context_until'] and end>row['context_from']:
                for source in SOURCES:
                    links.append({'event_id':row['event_id'],'datasource':source,
                                  'request_id':request_id(row['entity_type'],row['entity_code'],start,end,source)})
    return ledger,requests,links


def prepare(repo):
    source=repo/'data/processed/metadata_v1/canonical_events.csv'
    rows=read_csv(source)
    ledger,requests,links=build_plan(rows)
    output=repo/'data/processed/bulk_signals_v1'
    output.mkdir(parents=True,exist_ok=True)
    config={'canonical_sha256':sha(source.read_bytes()),'collector_sha256':sha(Path(__file__).read_bytes()),
            'all_documentation_records':len(rows),'scheduled_records':sum(r['collection_eligibility']=='scheduled' for r in ledger),
            'blocked_records':sum(r['collection_eligibility']=='blocked' for r in ledger),
            'block_reasons':dict(Counter(r['block_reason'] for r in ledger if r['block_reason'])),
            'window_basis_counts':dict(Counter(r['window_basis'] for r in ledger if r['window_basis'])),
            'planned_unique_requests':len(requests),'sources':list(SOURCES),
            'time_policy':'Absolute linked context or legacy-supported UTC only; 7 days before and 2 days after.',
            'chunk_policy':'Required UTC weeks coalesced into at most 28 days; context edges may have extra measurements.',
            'maxPoints':10000,'minimum_request_pause_seconds':1,'maximum_attempts_per_request':3,
            'feature_engineering':False,'event_alignment_verified':False,
            'legacy_policy':'Attempt supported historical windows; empty pilot responses do not exclude individual records.'}
    config_path=output/'configuration.json'
    if config_path.exists():
        existing=json.loads(config_path.read_text())
        if existing!=config:raise ValueError('Existing bulk plan differs; refusing to change a running/resumable plan')
    else:
        save_json(config_path,config)
        write_csv(output/'collection_ledger.csv',ledger,list(ledger[0]))
        write_csv(output/'request_plan.csv',requests,list(requests[0]))
        write_csv(output/'event_request_map.csv',links,['event_id','datasource','request_id'])
    return output,ledger,requests,links,config


def read_results(path):
    result={}
    if path.exists():
        with path.open(encoding='utf-8') as handle:
            lines=handle.readlines()
        for i,line in enumerate(lines):
            if not line.strip():continue
            try:row=json.loads(line)
            except json.JSONDecodeError:
                if i==len(lines)-1 and not line.endswith('\n'):continue
                raise
            result[row['request_id']]=row
    return result


def recover_interrupted_tail(path):
    if not path.exists():return
    data=path.read_bytes()
    if not data or data.endswith(b'\n'):return
    head,separator,tail=data.rpartition(b'\n')
    try:json.loads(tail)
    except (json.JSONDecodeError,UnicodeDecodeError):
        # Preserve the interrupted bytes as evidence; only an incomplete final
        # record is removed from the mutable checkpoint, never raw API data.
        path.with_name(path.name+'.interrupted-'+uuid.uuid4().hex+'.txt').write_bytes(tail)
        recovered=path.with_suffix('.recovered')
        recovered.write_bytes(head+separator)
        os.replace(recovered,path)
    else:
        with path.open('ab') as handle:handle.write(b'\n')


def publish_snapshot(path,writer,attempts=6):
    """A locked progress/report file must never stop measurement collection."""
    temporary=path.with_name(path.stem+'.snapshot-'+uuid.uuid4().hex+'.tmp')
    try:
        writer(temporary)
    except OSError as exc:
        print(now(),'STATUS WARNING: could not write',str(path),str(exc),flush=True)
        return False
    for attempt in range(attempts):
        try:
            os.replace(temporary,path)
            return True
        except OSError as exc:
            if attempt+1==attempts:
                # Retain the complete fresh snapshot for inspection. The durable
                # request checkpoint and raw responses do not depend on this file.
                print(now(),'STATUS WARNING: could not publish',str(path),
                      '; latest snapshot retained at',str(temporary),'; collection continues;',str(exc),flush=True)
                return False
            time.sleep(min(1.0,.1*2**attempt))


def atomic_json(path,value):
    return publish_snapshot(path,lambda temporary:save_json(temporary,value))


def write_progress(output,ledger,requests,links,results,stage,run_started,completed_this_run,error=''):
    statuses=Counter(r['status'] for r in results.values())
    by_source={source:{'planned':sum(r['datasource']==source for r in requests),
                       'finished':sum(r['datasource']==source for r in results.values())} for source in SOURCES}
    progress={'stage':stage,'updated_at_utc':now(),'worker_pid':os.getpid(),'requests_planned':len(requests),
              'requests_finished':len(results),'requests_remaining':len(requests)-len(results),
              'request_status_counts':dict(statuses),'by_source':by_source,
              'completed_this_run':completed_this_run,'elapsed_seconds_this_run':round(time.monotonic()-run_started,1),
              'error':error,'feature_engineering':False,
              'note':'Request completion is not evidence of event alignment or complete measurements.'}
    atomic_json(output/'progress.json',progress)


def write_event_status(output,ledger,links,results):
    mapping=defaultdict(list)
    for link in links:mapping[(link['event_id'],link['datasource'])].append(link['request_id'])
    rows=[]
    for event in ledger:
        row=dict(event)
        for source in SOURCES:
            ids=mapping.get((row['event_id'],source),[])
            finished=[results[key] for key in ids if key in results]
            if not ids:state='blocked'
            elif len(finished)<len(ids):state='pending' if not finished else 'in_progress'
            elif any(r['status']=='request_failed' for r in finished):state='finished_with_request_failure'
            else:state='requests_finished'
            row[source+'_collection_status']=state
        rows.append(row)
    return publish_snapshot(output/'event_collection_status.csv',
                            lambda temporary:write_csv(temporary,rows,list(rows[0])))


class WorkerLock:
    def __init__(self,path):self.path=path
    def __enter__(self):
        self.handle=self.path.open('a+b')
        if os.fstat(self.handle.fileno()).st_size==0:self.handle.write(b'0');self.handle.flush()
        self.handle.seek(0)
        try:
            if os.name=='nt':
                import msvcrt
                msvcrt.locking(self.handle.fileno(),msvcrt.LK_NBLCK,1)
            else:
                import fcntl
                fcntl.flock(self.handle,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except OSError:
            self.handle.close()
            raise RuntimeError('A bulk worker already holds the collection lock')
        return self
    def __exit__(self,*args):self.handle.close()


def run(repo,max_requests=None,retry_failed=False):
    output,ledger,requests,links,config=prepare(repo)
    with WorkerLock(output/'worker.lock'):
        recover_interrupted_tail(output/'request_results.jsonl')
        results=read_results(output/'request_results.jsonl')
        planned_ids={r['request_id'] for r in requests}
        if not set(results).issubset(planned_ids):raise ValueError('Checkpoint contains requests outside the current plan')
        client=Client(repo/'data/raw/ioda_api/bulk_v1')
        started=time.monotonic()
        completed=0
        consecutive_failures=0
        write_progress(output,ledger,requests,links,results,'running',started,completed)
        write_event_status(output,ledger,links,results)
        try:
            with (output/'request_results.jsonl').open('a',encoding='utf-8') as checkpoint:
                for request in requests:
                    previous=results.get(request['request_id'])
                    if previous and (previous['status']!='request_failed' or not retry_failed):continue
                    if (output/'STOP_AFTER_CURRENT_REQUEST').exists():
                        stage='stopped_by_control_file';break
                    if max_requests is not None and completed>=max_requests:
                        stage='batch_limit_reached';break
                    event={'event_id':request['request_id'],'entity_type':request['entity_type'],
                           'entity_code':request['entity_code'],'year':datetime.fromtimestamp(request['request_from'],timezone.utc).year,
                           'country':''}
                    record=fetch_window(client,event,request['datasource'],request['request_from'],request['request_until'],
                                        'coalesced_absolute_context_no_event_alignment_claim')
                    record['request_id']=request['request_id']
                    record['completed_at_utc']=now()
                    checkpoint.write(json.dumps(record,ensure_ascii=True,separators=(',',':'))+'\n')
                    checkpoint.flush()
                    os.fsync(checkpoint.fileno())
                    results[request['request_id']]=record
                    completed+=1
                    consecutive_failures=consecutive_failures+1 if record['status']=='request_failed' else 0
                    if consecutive_failures>=3:
                        stage='stopped_after_repeated_request_failures'
                        break
                    if completed%10==0:
                        write_progress(output,ledger,requests,links,results,'running',started,completed)
                        print(now(),len(results),'/',len(requests),dict(Counter(r['status'] for r in results.values())),flush=True)
                    if completed%100==0:write_event_status(output,ledger,links,results)
                else:stage='completed_with_request_failures' if any(r['status']=='request_failed' for r in results.values()) else 'completed'
            write_event_status(output,ledger,links,results)
            write_progress(output,ledger,requests,links,results,stage,started,completed)
            print('Bulk worker:',stage,len(results),'/',len(requests),flush=True)
        except BaseException as exc:
            write_progress(output,ledger,requests,links,results,'failed',started,completed,str(exc))
            raise


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo',type=Path,default=Path('.'))
    parser.add_argument('--run',action='store_true')
    parser.add_argument('--max-requests',type=int)
    parser.add_argument('--retry-failed',action='store_true')
    args=parser.parse_args()
    if args.max_requests is not None and args.max_requests<1:parser.error('--max-requests must be positive')
    if args.run:run(args.repo.resolve(),args.max_requests,args.retry_failed)
    else:
        output,_,_,_,config=prepare(args.repo.resolve())
        print(json.dumps(config,indent=2))
