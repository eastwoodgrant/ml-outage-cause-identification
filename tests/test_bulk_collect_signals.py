import sys
from pathlib import Path
import tempfile
import json
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import bulk_collect_signals as m


def row(identity='x',**changes):
    return {'event_id':identity,'source_record':'2','entity_type':'asn','entity_code':'123',
            'graph_from':'1723075200','graph_until':'1723161600','state':'needs_metadata_review',
            'flags':'end_before_begin','country_raw':'x',**changes}


class BulkTests(unittest.TestCase):
    def test_reversed_documentation_does_not_block_supported_context(self):
        result,reason=m.bounds(row())
        self.assertEqual(reason,'')
        self.assertEqual(result[0],1723075200-7*m.DAY)
        self.assertEqual(result[1],1723161600+2*m.DAY)
        self.assertEqual(result[2],'linked_ioda_absolute_window')

    def test_unverified_wall_time_is_not_assumed_utc(self):
        result,reason=m.bounds(row(graph_from='',graph_until='',begin_normalized='2024-08-08T00:00:00'))
        self.assertIsNone(result)
        self.assertEqual(reason,'unsupported_absolute_time_window')

    def test_supported_legacy_utc_is_attempted_before_2022(self):
        result,reason=m.bounds(row(graph_from='',graph_until='',begin_utc='2019-06-01T00:00:00+00:00',
                                  end_utc='2019-06-01T01:00:00+00:00',timezone_status='UTC_legacy_study_convention'))
        self.assertIsNotNone(result)
        self.assertEqual(result[2],'legacy_study_utc_convention')

    def test_unresolved_or_unsafe_entity_remains_blocked(self):
        self.assertEqual(m.bounds(row(entity_code=''))[1],'unresolved_entity')
        self.assertEqual(m.bounds(row(entity_code='../123'))[1],'unsupported_entity_code')

    def test_chunks_merge_only_adjacent_weeks_and_stop_at_28_days(self):
        self.assertEqual(m.coalesce_weeks([i*m.WEEK for i in (0,1,2,3,4,6)]),
                         [(0,4*m.WEEK),(4*m.WEEK,5*m.WEEK),(6*m.WEEK,7*m.WEEK)])

    def test_shared_windows_deduplicated_all_records_retained(self):
        ledger,requests,links=m.build_plan([row('a'),row('b'),row('blocked',entity_code='')])
        self.assertEqual(len(ledger),3)
        self.assertEqual(len(requests),3)
        self.assertEqual(len(links),6)
        self.assertEqual([r['datasource'] for r in requests],['bgp','ping-slash24','merit-nt'])
        self.assertTrue(all(not r['event_alignment_verified'] for r in ledger))

    def test_interrupted_checkpoint_tail_preserved_and_resume_readable(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'results.jsonl'
            path.write_bytes(b'{"request_id":"a","status":"covered"}\n{"request_id":')
            m.recover_interrupted_tail(path)
            self.assertEqual(set(m.read_results(path)),{'a'})
            self.assertEqual(len(list(Path(folder).glob('*.interrupted-*.txt'))),1)
            with path.open('a') as handle:handle.write('{"request_id":"b","status":"empty_response"}\n')
            self.assertEqual(set(m.read_results(path)),{'a','b'})

    def test_worker_lock_rejects_a_second_worker_and_releases(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'lock'
            with m.WorkerLock(path):
                with self.assertRaises(RuntimeError):
                    with m.WorkerLock(path):pass
            with m.WorkerLock(path):pass

    def test_saved_plan_can_be_prepared_again_for_resume(self):
        with tempfile.TemporaryDirectory() as folder:
            repo=Path(folder)
            source=repo/'data/processed/metadata_v1/canonical_events.csv'
            source.parent.mkdir(parents=True)
            example=row()
            m.write_csv(source,[example],list(example))
            first=m.prepare(repo)
            second=m.prepare(repo)
            self.assertEqual(first[-1],second[-1])
            self.assertEqual(first[-1]['sources'],['bgp','ping-slash24','merit-nt'])

    def test_repeated_failures_stop_the_worker_with_checkpoint(self):
        with tempfile.TemporaryDirectory() as folder:
            repo=Path(folder)
            source=repo/'data/processed/metadata_v1/canonical_events.csv'
            source.parent.mkdir(parents=True)
            example=row()
            m.write_csv(source,[example],list(example))
            def failure(client,event,source,start,end,basis):return {'status':'request_failed','datasource':source}
            with patch.object(m,'fetch_window',side_effect=failure):m.run(repo)
            progress=json.loads((repo/'data/processed/bulk_signals_v1/progress.json').read_text())
            self.assertEqual(progress['stage'],'stopped_after_repeated_request_failures')
            self.assertEqual(progress['request_status_counts']['request_failed'],3)
            self.assertFalse(progress['feature_engineering'])

    def test_transient_snapshot_lock_retries(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'progress.json'
            original_replace=m.os.replace
            with patch.object(m.os,'replace',side_effect=[PermissionError('locked'),None]) as replace:
                with patch.object(m.time,'sleep'):
                    self.assertTrue(m.atomic_json(path,{'stage':'running'}))
                self.assertEqual(replace.call_count,2)

    def test_persistent_snapshot_lock_preserves_previous_and_latest(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'progress.json'
            path.write_text('{"requests_finished": 1}')
            with patch.object(m.os,'replace',side_effect=PermissionError('locked')):
                with patch.object(m.time,'sleep'),patch('builtins.print'):
                    self.assertFalse(m.atomic_json(path,{'requests_finished':2}))
            self.assertEqual(json.loads(path.read_text())['requests_finished'],1)
            snapshots=list(Path(folder).glob('progress.snapshot-*.tmp'))
            self.assertEqual(len(snapshots),1)
            self.assertEqual(json.loads(snapshots[0].read_text())['requests_finished'],2)

    def test_locked_status_files_do_not_stop_collection_or_checkpoint(self):
        with tempfile.TemporaryDirectory() as folder:
            repo=Path(folder)
            source=repo/'data/processed/metadata_v1/canonical_events.csv'
            source.parent.mkdir(parents=True)
            example=row()
            m.write_csv(source,[example],list(example))
            def success(client,event,source,start,end,basis):return {'status':'covered','datasource':source}
            with patch.object(m,'fetch_window',side_effect=success),patch.object(m.os,'replace',side_effect=PermissionError('locked')):
                with patch.object(m.time,'sleep'),patch('builtins.print'):m.run(repo)
            output=repo/'data/processed/bulk_signals_v1'
            self.assertEqual(len(m.read_results(output/'request_results.jsonl')),3)
            snapshots=[json.loads(p.read_text()) for p in output.glob('progress.snapshot-*.tmp')]
            self.assertTrue(any(r['stage']=='completed' for r in snapshots))


if __name__=='__main__':unittest.main()
