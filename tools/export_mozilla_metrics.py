"""Export named Mozilla fields from cached supplementary samples, without decoding unknown scales."""
import argparse
from collections import Counter,defaultdict
import csv
import json
from pathlib import Path

from collect_supplementary_signals import finite_number
from export_signal_values import read_csv
from ioda_signals import save_json,write_csv

METRICS=('city_count','proportion_timeout','proportion_unreachable')


def extract(row):
    point=json.loads(row['structured_value_json'])
    if not isinstance(point,list):raise ValueError('Expected Mozilla list-of-geographic-entries sample')
    key={'country':'country_code','region':'region_code'}.get(row['entity_type'])
    if not key:raise ValueError('Mozilla entry cannot be interpreted for this scope')
    for index,entry in enumerate(point):
        if not isinstance(entry,dict) or str(entry.get(key))!=row['entity_code']:
            raise ValueError('Mozilla geographic entry does not match requested entity')
        values=entry.get('agg_values')
        if not isinstance(values,dict):raise ValueError('Missing Mozilla aggregate object')
        for metric in METRICS:
            if metric not in values:raise ValueError('Expected metric absent; refusing implied null')
            value=values[metric]
            if value is not None and not finite_number(value):raise ValueError('Non-numeric Mozilla aggregate')
            yield {'event_id':row['event_id'],'source_record':row['source_record'],'country':row['country'],
                   'entity_type':row['entity_type'],'entity_code':row['entity_code'],
                   'timestamp_utc':row['timestamp_utc'],'metric':metric,'value':value if value is not None else '',
                   'value_state':'numeric' if value is not None else 'null',
                   'interpretation':'selected_city_count' if metric=='city_count' else 'raw_scale_unverified',
                   'metric_units':'count_as_displayed_by_IODA' if metric=='city_count' else 'unverified_encoded_scale',
                   'api_datasource_unit_label':row['units'], 'entry_index':index,
                   'raw_file':row['raw_file'],'raw_sha256':row['raw_sha256']}


def main(args):
    folder=args.repo.resolve()/'data/processed/supplementary_signals_v1'
    rows=read_csv(folder/'signal_values.csv')
    metrics=[]
    for row in rows:
        if row['datasource']=='mozilla' and row['value_state']=='structured':metrics.extend(extract(row))
    if not metrics:raise ValueError('No structured Mozilla metrics to extract')
    write_csv(folder/'mozilla_metrics.csv',metrics,list(metrics[0]))
    city=[r for r in metrics if r['metric']=='city_count']
    write_csv(folder/'mozilla_city_count.csv',city,list(metrics[0]))
    evidence={'ioda_ui_url':'https://ioda.inetintel.cc.gatech.edu/build/ioda.94a220b0.js',
              'ioda_ui_sha256':'df5d33c0881b997869e2ae888b710ef0d0c52556b6ee358399b9f01785ab028a',
              'observed_display_field':'values[i][0].agg_values.city_count',
              'display_behavior':'Raw view consumes finite city_count numbers directly; normalized view scales by maximum.',
              'selected_mozilla_metric':'city_count',
              'unselected_raw_fields':['proportion_timeout','proportion_unreachable'],
              'reason_for_quarantine':'Returned proportion fields include large integer values; API scaling is not established.',
              'mozilla_producer_documentation':'https://wiki.mozilla.org/Mozilla_Network_Outages_Data_Project',
              'timing_caveat':'Producer documentation describes submission-hour telemetry, not exact local failure time.',
              'coverage_caveat':'Producer documentation describes city population and hourly active-user thresholds; zero/null is not proof of outage.'}
    save_json(folder/'mozilla_schema_evidence.json',evidence)
    grouped=defaultdict(list)
    for row in city:grouped[row['event_id']].append(row)
    summary={'city_count_sample_rows':len(city),'city_count_states':dict(Counter(r['value_state'] for r in city)),
              'events_with_numeric_city_count':sum(any(r['value_state']=='numeric' for r in group) for group in grouped.values()),
              'all_metric_rows':len(metrics),'fields_exported':METRICS,'proportion_scaling_verified':False,
              'notes':['City counts are scalar extractions; values and nulls are not imputed or rescaled.',
                       'API datasource unit label Percentage is generic; city_count is not a percentage.',
                       'Proportion fields remain raw audit data, not clustering features.']}
    save_json(folder/'mozilla_metrics_summary.json',summary)
    print(json.dumps(summary,indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo',type=Path,default=Path('.'))
    main(parser.parse_args())
