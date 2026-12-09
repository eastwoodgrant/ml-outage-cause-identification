import sys
from pathlib import Path
import unittest
from datetime import datetime

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import resolve_outage_metadata as m
import collect_resolved_events as collector


def countries():
    codes=set(m.COUNTRY_ALIASES.values())
    result=[{'code':code,'name':code,'type':'country'} for code in codes]
    for row in result:
        if row['code']=='IR':row['name']='Iran (Islamic Republic Of)'
        if row['code']=='US':row['name']='United States'
    return result


class MetadataTests(unittest.TestCase):
    def test_aliases_and_ambiguous_country_labels(self):
        resolve,_=m.country_resolver(countries())
        self.assertEqual(resolve('Iran'),('IR','explicit_alias'))
        self.assertEqual(resolve('UNITED STATES'),('US','normalized_exact_metadata'))
        self.assertEqual(resolve('Korea')[0],'')
        self.assertEqual(resolve('China - Hong Kong / Macau')[0],'')

    def test_alias_target_requires_metadata(self):
        with self.assertRaises(ValueError):m.country_resolver([])

    def test_datetime_syntax_repairs_preserve_calendar_date(self):
        for text in ('4/21/22 21:40','Thursday, April 21, 2022, 9:40: PM'):
            parsed,status,rules=m.parse_extended(text)
            self.assertEqual(parsed,datetime(2022,4,21,21,40))
            self.assertEqual(status,'parsed')
            self.assertTrue(rules)
        self.assertEqual(m.parse_extended('5/16/2023 9:10-:00')[0],datetime(2023,5,16,9,10))
        self.assertEqual(m.parse_extended('Thursday, Aug 8, 2024, 9:25:00 PM')[0],datetime(2024,8,8,21,25))

    def test_24h_meridiem_conflict_is_explicit(self):
        parsed,status,rules=m.parse_extended('Monday, October 17, 2022, 13:25:00 AM')
        self.assertEqual(parsed,datetime(2022,10,17,13,25))
        self.assertTrue(any('ignore_invalid_meridiem' in r for r in rules))

    def test_missing_year_not_invented_and_open_end_distinct(self):
        self.assertIsNone(m.parse_extended('Thursday, June 27, 1:50:00 AM')[0])
        self.assertEqual(m.parse_extended('Did not go back up')[1],'open_ended')

    def test_reversed_times_proposals_not_unique_truth(self):
        start,end=datetime(2024,10,17,23,15),datetime(2024,10,17,0,0)
        choices=m.repair_candidates(start,end)
        self.assertTrue(any(r['rule']=='end_next_day' for r in choices))
        self.assertTrue(all(r['decision']=='requires_review' for r in choices))
        self.assertEqual(end,datetime(2024,10,17,0,0))

    def test_scope_corrected_only_when_independent_fields_agree(self):
        raw={'_record':2,'country':'Iran','scope':'Country','as':'AS123',
             'begin time':'June 1, 2023 1:00 AM','end time':'June 1, 2023 2:00 AM',
             'ioda url':'https://ioda.inetintel.cc.gatech.edu/asn/123?from=1685577600&until=1685664000'}
        canonical,audit,_=m.resolve_rows([raw],'x'*64,countries(),[],[{'code':'123'}])
        self.assertEqual(canonical[0]['scope_canonical'],'asn')
        self.assertNotIn('entity_scope_conflict',canonical[0]['flags'])
        self.assertEqual(raw['scope'],'Country')
        raw['as']=''
        canonical,_,_=m.resolve_rows([raw],'x'*64,countries(),[],[{'code':'123'}])
        self.assertIn('entity_scope_conflict',canonical[0]['flags'])

    def test_region_resolution_is_country_constrained(self):
        regions=[{'code':'1','name':'Central','attrs':{'country_code':'IR'}},
                 {'code':'2','name':'Central','attrs':{'country_code':'US'}}]
        raw={'_record':2,'country':'Iran','scope':'Region (Central)',
             'begin time':'June 1, 2023 1:00 AM','end time':'June 1, 2023 2:00 AM'}
        canonical,_,_=m.resolve_rows([raw],'x'*64,countries(),regions,[])
        self.assertEqual(canonical[0]['entity_code'],'1')
        self.assertIn('no_absolute_url_window',canonical[0]['flags'])

    def test_reversed_times_remain_blocking_even_with_valid_url(self):
        raw={'_record':2,'country':'Iran','scope':'Country',
             'begin time':'June 1, 2023 11:00 PM','end time':'June 1, 2023 1:00 AM',
             'ioda url':'https://ioda.inetintel.cc.gatech.edu/country/IR?from=1685577600&until=1685664000'}
        canonical,_,proposals=m.resolve_rows([raw],'x'*64,countries(),[],[])
        self.assertIn('end_before_begin',canonical[0]['flags'])
        self.assertEqual(canonical[0]['state'],'needs_metadata_review')
        self.assertTrue(proposals)

    def test_utc_and_legacy_notes_require_strict_provenance_match(self):
        canonical=[{'source_id':'unique','country_code':'IR','begin_normalized':'2020-06-01T01:00:00',
                    'end_normalized':'2020-06-01T02:00:00','timezone_status':'unverified_for_combined_export'}]
        legacy=[{'_record':2,'id':'unique','country':'Iran','begin time':'June 1, 2020 1:00 AM',
                 'end time':'June 1, 2020 2:00 AM','notes':'corrected manually'}]
        m.attach_legacy_provenance(canonical,legacy,countries())
        self.assertEqual(canonical[0]['timezone_status'],'UTC_legacy_study_convention')
        self.assertEqual(canonical[0]['begin_utc'],'2020-06-01T01:00:00+00:00')
        self.assertEqual(canonical[0]['legacy_notes'],'corrected manually')
        canonical[0]['source_id']='other'
        canonical[0]['timezone_status']='unverified_for_combined_export'
        m.attach_legacy_provenance(canonical,legacy,countries())
        self.assertEqual(canonical[0]['begin_utc'],'')
        self.assertEqual(canonical[0]['timezone_status'],'unverified_for_combined_export')

    def test_extension_selects_only_newly_ready_records(self):
        a={'event_id':'a','state':'ready_url_window','year':'2023','graph_from':'1685577600',
           'graph_until':'1685664000','country_canonical':'Iran','country_raw':'Iran'}
        b=dict(a,event_id='b')
        c=dict(a,event_id='c',state='needs_metadata_review')
        original=[{'event_id':'a','state':'needs_metadata_review'},
                  {'event_id':'b','state':'ready_url_window'},
                  {'event_id':'c','state':'needs_metadata_review'}]
        selected=collector.newly_eligible([a,b,c],original)
        self.assertEqual([r['event_id'] for r in selected],['a'])
        self.assertIsInstance(selected[0]['graph_from'],int)
        self.assertEqual(a['graph_from'],'1685577600')
        with self.assertRaises(ValueError):collector.newly_eligible([dict(a,event_id='missing')],original)

    def test_pre2022_time_conflicts_remain_in_review_queue(self):
        raw={'_record':2,'country':'Iran','scope':'Country',
             'begin time':'June 1, 2020 11:00 PM','end time':'June 1, 2020 1:00 AM'}
        canonical,_,_=m.resolve_rows([raw],'x'*64,countries(),[],[])
        self.assertEqual(canonical[0]['state'],'pre2022_metadata_review')
        raw['end time']='June 2, 2020 1:00 AM'
        canonical,_,_=m.resolve_rows([raw],'x'*64,countries(),[],[])
        self.assertEqual(canonical[0]['state'],'pre2022_archive_candidate')

    def test_current_region_name_discrepancy_is_not_assumed_historical_rename(self):
        raw={'_record':2,'country':'Iran','scope':'Region','region':'Different province',
             'begin time':'June 1, 2023 1:00 AM','end time':'June 1, 2023 2:00 AM',
             'ioda url':'https://ioda.inetintel.cc.gatech.edu/region/1?from=1685577600&until=1685664000'}
        regions=[{'code':'1','name':'Central','attrs':{'country_code':'IR'}}]
        canonical,_,_=m.resolve_rows([raw],'x'*64,countries(),regions,[])
        self.assertEqual(canonical[0]['state'],'needs_metadata_review')
        self.assertIn('region_name_differs_current_metadata',canonical[0]['flags'])
        self.assertEqual(raw['region'],'Different province')


if __name__=='__main__':unittest.main()
