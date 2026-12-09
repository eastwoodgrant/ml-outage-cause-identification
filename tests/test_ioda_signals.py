import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import ioda_signals as m


def payload(values, **changes):
    series = {'entityType': 'country', 'entityCode': 'US', 'datasource': 'bgp',
              'from': 0, 'until': 900, 'step': 300, 'nativeStep': 300, 'values': values, **changes}
    return {'error': None, 'data': [[series]]}


class SignalTests(unittest.TestCase):
    def test_zero_is_numeric_null_is_missing(self):
        report = m.analyze(payload([0, None, 5]), 'bgp', 'country', 'US', 0, 900)
        self.assertEqual(report['numeric_samples'], 2)
        self.assertEqual(report['null_values'], 1)
        self.assertEqual(report['status'], 'partial')

    def test_empty_and_all_null_are_distinct(self):
        self.assertEqual(m.analyze({'data': [[]]}, 'bgp', 'country', 'US', 0, 900)['status'], 'empty_response')
        self.assertEqual(m.analyze(payload([None]*3), 'bgp', 'country', 'US', 0, 900)['status'], 'no_numeric_samples')

    def test_end_is_exclusive(self):
        report = m.analyze(payload([1, 2, 3, 4]), 'bgp', 'country', 'US', 0, 900)
        self.assertEqual(report['numeric_samples'], 3)
        self.assertEqual(report['out_of_window_values'], 1)
        self.assertEqual(report['status'], 'covered')

    def test_downsampling_flag(self):
        report = m.analyze(payload([1, 2], step=600), 'bgp', 'country', 'US', 0, 900)
        self.assertTrue(report['downsampled'])
        self.assertEqual(report['status'], 'needs_review')

    def test_wrong_entity_or_api_error_not_empty_coverage(self):
        with self.assertRaises(ValueError):
            m.analyze(payload([1], entityCode='IR'), 'bgp', 'country', 'US', 0, 900)
        with self.assertRaises(ValueError):
            m.analyze({'error': 'backend failed', 'data': [[]]}, 'bgp', 'country', 'US', 0, 900)
        with self.assertRaises(ValueError):
            m.analyze({'data': {}}, 'bgp', 'country', 'US', 0, 900)

    def test_duplicate_times_and_invalid_values_flagged(self):
        p = payload([1, True, 'bad'])
        p['data'][0].append(p['data'][0][0].copy())
        report = m.analyze(p, 'bgp', 'country', 'US', 0, 900)
        self.assertEqual(report['duplicate_timestamps'], 3)
        self.assertEqual(report['invalid_values'], 4)
        self.assertEqual(report['status'], 'needs_review')

    def test_absolute_url_window_and_host_validation(self):
        url = 'https://ioda.inetintel.cc.gatech.edu/region/961?from=1729555246&until=1729641646'
        details = m.url_details(url)
        self.assertEqual(details['entity_code'], '961')
        self.assertEqual(details['graph_from'], 1729555246)
        self.assertIsNone(m.url_details(url.replace('ioda.inetintel.cc.gatech.edu', 'example.com')))
        self.assertIsNone(m.url_details(url.replace('1729641646', '1')))

    def test_scope_conflict_and_missing_epoch_not_assumed_utc(self):
        source = {'_record': 2, 'id': 'person', 'country': 'United States', 'scope': 'Region',
                  'begin time': 'January 25, 2022 10:35 PM', 'end time': 'January 25, 2022 11:35 PM',
                  'ioda url': 'https://ioda.inetintel.cc.gatech.edu/country/US?from=1643068800&until=1643155200'}
        row = m.manifest_rows([source], 'a'*64, [{'code': 'US', 'name': 'United States'}])[0]
        self.assertIn('entity_scope_conflict', row['flags'])
        self.assertEqual(row['state'], 'needs_metadata_review')
        source['ioda url'] = ''
        source['scope'] = 'Country'
        row = m.manifest_rows([source], 'a'*64, [{'code': 'US', 'name': 'United States'}])[0]
        self.assertEqual(row['entity_code'], 'US')
        self.assertEqual(row['documented_timezone'], 'unverified')
        self.assertIn('no_absolute_url_window', row['flags'])

    def test_cache_offline_and_integrity(self):
        with tempfile.TemporaryDirectory() as folder:
            client = m.Client(folder, offline=True)
            with self.assertRaises(RuntimeError):
                client.get('/datasources/')
            url = m.BASE + '/datasources/'
            key = m.sha(url.encode())
            body = b'{"data": []}'
            Path(folder, key+'.json').write_bytes(body)
            Path(folder, key+'.meta.json').write_text(json.dumps({'sha256': m.sha(body)}))
            self.assertEqual(client.get('/datasources/')[0]['data'], [])
            Path(folder, key+'.json').write_bytes(b'changed')
            with self.assertRaises(ValueError):
                client.get('/datasources/')

    def test_transient_error_retries_and_success_is_cached(self):
        class Response:
            status = 200
            headers = {}
            def __enter__(self):
                return self
            def __exit__(self, *args):
                pass
            def read(self):
                return b'{"error": null, "data": []}'
        with tempfile.TemporaryDirectory() as folder:
            client = m.Client(folder, pause=0)
            with patch.object(m.urllib.request, 'urlopen', side_effect=[m.urllib.error.URLError('temporary'), Response()]) as request:
                with patch.object(m.time, 'sleep'):
                    data, metadata = client.get('/datasources/')
                    client.get('/datasources/')
            self.assertEqual(request.call_count, 2)
            self.assertEqual(metadata['attempts'], 2)
            self.assertEqual(len(metadata['previous_failures']), 1)
            self.assertEqual(data['data'], [])

    def test_permanent_http_error_not_retried(self):
        with tempfile.TemporaryDirectory() as folder:
            client = m.Client(folder, pause=0)
            error = m.urllib.error.HTTPError('url', 404, 'not found', {}, None)
            with patch.object(m.urllib.request, 'urlopen', side_effect=error) as request:
                with patch.object(m.time, 'sleep'):
                    with self.assertRaises(RuntimeError):
                        client.get('/missing')
            self.assertEqual(request.call_count, 1)

    def test_selection_deterministic_and_unique_windows(self):
        rows = [{'event_id': str(i), 'state': 'ready_url_window', 'year': 2022+i%3,
                 'entity_type': ('asn', 'region', 'country')[i%3], 'entity_code': str(i),
                 'graph_from': i*100, 'graph_until': i*100+10, 'country': str(i%5), 'duration_hours': i+1}
                for i in range(60)]
        first, second = m.select_pilot(rows, 36), m.select_pilot(list(reversed(rows)), 36)
        self.assertEqual(first, second)
        self.assertEqual(len(first), 36)
        self.assertEqual(len({r['event_id'] for r in first}), 36)

    def test_chunk_aggregation_keeps_failed_windows_in_denominator(self):
        base = {'event_id': 'x', 'year': 2023, 'country': 'US', 'entity_type': 'country',
                'entity_code': 'US', 'datasource': 'bgp'}
        good = dict(base, request_from=0, request_until=900, status='covered', numeric_samples=3)
        failed = dict(base, request_from=900, request_until=1800, status='request_failed')
        report = m.aggregate_coverage([good, failed])[0]
        self.assertEqual(report['numeric_coverage_fraction'], .5)
        self.assertEqual(report['status'], 'partial_with_failure')
        self.assertEqual(report['request_failures'], 1)


if __name__ == '__main__':
    unittest.main()
