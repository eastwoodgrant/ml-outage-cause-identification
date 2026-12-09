import sys
from pathlib import Path
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import collect_supplementary_signals as m
from export_mozilla_metrics import extract
import json


def request(source='gtr',kind='country',code='IR'):
    return {'entity_type':kind,'entity_code':code,'datasource':source,'request_from':0,'request_until':5400}


def series(values,**changes):
    return {'entityType':'country','entityCode':'IR','datasource':'gtr','subtype':'WEB_SEARCH',
            'from':0,'step':1800,'nativeStep':1800,'values':values,**changes}


class SupplementaryTests(unittest.TestCase):
    def test_scope_matching_does_not_substitute_country_for_asn(self):
        events=[{'event_id':str(i),'entity_type':kind,'entity_code':str(i),'country':'x'}
                for i,kind in enumerate(('country','region','asn'))]
        requests=[dict(r,datasource='bgp',request_from='0',request_until='5400') for r in events]
        plan=m.plan_requests(events,requests)
        scheduled=[r for r in plan if r['plan_status']=='scheduled']
        self.assertEqual(len(scheduled),5)
        self.assertEqual([r['entity_type'] for r in scheduled if r['datasource']=='gtr'],['country'])
        self.assertEqual([r['entity_type'] for r in scheduled if r['datasource']=='mozilla'],['country','region'])
        self.assertTrue(all(r['entity_type']=='asn' for r in scheduled if r['datasource'].startswith('upstream')))

    def test_preserve_numeric_zero_null_and_native_interval(self):
        summary,values=m.inspect_series(series([0,None,3]),request(),0)
        self.assertEqual([r['value_state'] for r in values],['numeric_scalar','null','numeric_scalar'])
        self.assertEqual(values[0]['value'],0)
        self.assertEqual(values[1]['value'],'')
        self.assertEqual(summary['numeric_coverage_fraction'],.666667)
        self.assertEqual(summary['status'],'partial')

    def test_structured_samples_preserved_without_scalar_coercion(self):
        summary,values=m.inspect_series(series([{'median':0,'p95':2.5},[3,4],None]),request(),0)
        self.assertEqual(summary['structured_samples'],2)
        self.assertEqual(summary['numeric_scalar_samples'],0)
        self.assertEqual(summary['status'],'needs_schema_review')
        self.assertEqual(values[0]['numeric_components_json'],'{"median":0,"p95":2.5}')
        self.assertEqual(values[1]['structured_value_json'],'[3,4]')
        self.assertEqual(values[1]['numeric_components_json'],'{}')

    def test_subtypes_kept_separate_and_endpoint_excluded(self):
        payload={'data':[[series([1,2,3,4]),series([4,5,6],subtype='YOUTUBE')]]}
        summaries,values=m.inspect_payload(payload,request())
        self.assertEqual([r['subtype'] for r in summaries],['WEB_SEARCH','YOUTUBE'])
        self.assertEqual(len(values),6)
        self.assertTrue(all(r['timestamp_epoch']<5400 for r in values))

    def test_empty_response_is_not_scalar_zero(self):
        self.assertEqual(m.inspect_payload({'data':[[]]},request()),([],[]))

    def test_error_schema_and_wrong_entity_rejected(self):
        for payload in ({'error':'bad','data':[]},{'data':{}},{'data':[[series([1],entityCode='US')]]}):
            with self.assertRaises(ValueError):m.inspect_payload(payload,request())

    def test_native_sampling_required_and_downsampling_flagged(self):
        with self.assertRaises(ValueError):m.inspect_series(series([1],nativeStep=None),request(),0)
        summary,_=m.inspect_series(series([1,2],step=3600),request(),0)
        self.assertEqual(summary['status'],'needs_schema_review')

    def test_numeric_component_names_retained_bool_excluded(self):
        self.assertEqual(m.numeric_components({'latency':{'median':3},'ok':True,'list':[1,2]}),{'latency.median':3})

    def test_mozilla_city_count_zero_and_unverified_proportion_scale(self):
        row={'event_id':'x','source_record':'1','country':'Iran','entity_type':'region','entity_code':'1822',
             'timestamp_utc':'2023-10-01T00:00:00+00:00','units':'Percentage','raw_file':'x.json','raw_sha256':'abc',
             'structured_value_json':json.dumps([{'region_code':'1822','agg_values':{'city_count':0,
                'proportion_timeout':80160320,'proportion_unreachable':None}}])}
        metrics=list(extract(row))
        self.assertEqual(metrics[0]['value'],0)
        self.assertEqual(metrics[0]['metric_units'],'count_as_displayed_by_IODA')
        self.assertEqual(metrics[1]['value'],80160320)
        self.assertEqual(metrics[1]['interpretation'],'raw_scale_unverified')
        self.assertEqual(metrics[2]['value_state'],'null')

    def test_mozilla_geographic_mismatch_and_absent_metric_rejected(self):
        row={'entity_type':'region','entity_code':'1822','structured_value_json':json.dumps([{'region_code':'27','agg_values':{}}])}
        with self.assertRaises(ValueError):list(extract(row))
        row['structured_value_json']=json.dumps([{'region_code':'1822','agg_values':{}}])
        with self.assertRaises(ValueError):list(extract(row))


if __name__=='__main__':unittest.main()
