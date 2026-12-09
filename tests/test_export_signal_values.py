import sys
from pathlib import Path
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from export_signal_values import unpack


class ExportTests(unittest.TestCase):
    def test_timestamps_nulls_zero_and_exclusive_endpoint(self):
        payload={'data':[[{'entityType':'asn','entityCode':'123','datasource':'bgp',
                           'from':0,'step':300,'nativeStep':300,'values':[0,None,4,9]}]]}
        request={'entity_type':'asn','entity_code':'123','datasource':'bgp','request_from':'0','request_until':'900'}
        rows=list(unpack(payload,request))
        self.assertEqual([r['value'] for r in rows],[0,'',4])
        self.assertEqual([r['value_state'] for r in rows],['numeric','null','numeric'])
        self.assertEqual(rows[1]['timestamp_utc'],'1970-01-01T00:05:00+00:00')

    def test_empty_or_other_entity_does_not_invent_samples(self):
        request={'entity_type':'asn','entity_code':'123','datasource':'bgp','request_from':'0','request_until':'900'}
        self.assertEqual(list(unpack({'data':[[]]},request)),[])
        other={'data':[[{'entityType':'asn','entityCode':'456','datasource':'bgp','from':0,'step':300,'values':[3]}]]}
        self.assertEqual(list(unpack(other,request)),[])
