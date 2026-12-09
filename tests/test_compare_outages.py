import csv
import importlib.util
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location('compare_outages', Path(__file__).resolve().parents[1] / 'tools' / 'compare_outages.py')
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


def row(record, identity='a', **extra):
    return {'_record': record, 'id': identity, 'country': 'Iraq',
            'begin time': 'Thursday, June 21, 2018, 3:00 AM',
            'end time': 'Thursday, June 21, 2018, 6:00 AM', **extra}


class ComparisonTests(unittest.TestCase):
    def test_timestamp_formats_and_open_ends(self):
        a, status = m.parse_time('Tuesday, January 25, 2022 10:35 PM')
        b, _ = m.parse_time('Tuesday, January 25, 2022, 10:35:00 PM')
        self.assertEqual(status, 'parsed')
        self.assertEqual(a, b)
        self.assertIsNone(a.tzinfo)
        self.assertEqual(m.parse_time('ongoing'), (None, 'open_ended'))
        self.assertEqual(m.parse_time('N/A'), (None, 'missing_marker'))
        self.assertEqual(m.parse_time(''), (None, 'blank'))
        self.assertEqual(m.parse_time('not a date'), (None, 'unrecognized'))

    def test_bom_blank_columns_and_multiline_notes(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'input.csv'
            with path.open('w', encoding='utf-8-sig', newline='') as handle:
                writer = csv.writer(handle)
                writer.writerow(['ID', ' Notes - DataWorks ', ''])
                writer.writerow(['a', 'line one\nline two', ''])
                writer.writerow(['', '', ''])
            rows, headers = m.load(path)
        self.assertEqual(len(rows), 1)
        self.assertEqual(headers, ['id', 'notes'])
        self.assertEqual(rows[0]['notes'], 'line one\nline two')

    def test_reject_duplicate_named_headers(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'input.csv'
            path.write_text('ID, id\na,b\n')
            with self.assertRaises(ValueError):
                m.load(path)

    def test_lossless_containment_counts_duplicate_rows(self):
        a = row(2)
        report, _, _ = m.compare([a, row(3)], [row(2)], ['id', 'country'])
        self.assertFalse(report['lossless_superset_on_shared_columns'])
        self.assertEqual(report['old_rows_preserved_on_shared_columns_multiset'], 1)

    def test_shared_investigator_id_does_not_identify_event(self):
        report, matches, _ = m.compare([row(2, 'reviewer')],
                                       [row(3, 'reviewer'), row(4, 'reviewer')], ['id', 'country'])
        self.assertEqual(matches[0]['status'], 'ambiguous')

    def test_multiple_old_rows_cannot_claim_one_new_row(self):
        _, matches, _ = m.compare([row(2), row(3)], [row(4)], ['id', 'country'])
        self.assertTrue(all(r['status'] == 'collision' for r in matches))

    def test_lost_notes_are_detected(self):
        report, _, differences = m.compare([row(2, notes='important')], [row(4, notes='')], ['id', 'notes'])
        self.assertFalse(report['lossless_superset_on_shared_columns'])
        self.assertEqual(report['legacy_notes_blank_in_new'], 1)
        self.assertEqual(differences[0]['field'], 'notes')

    def test_invalid_duration_and_weekday_are_flagged_not_repaired(self):
        source = row(2, **{'begin time': 'Monday, June 21, 2018, 3:00 AM',
                           'end time': 'Thursday, June 21, 2018, 2:00 AM'})
        report, _ = m.profile([source])
        self.assertEqual(report['quality_flag_counts']['end_before_begin'], 1)
        self.assertEqual(report['quality_flag_counts']['begin_time_weekday_mismatch'], 1)
        self.assertEqual(source['begin time'], 'Monday, June 21, 2018, 3:00 AM')


if __name__ == '__main__':
    unittest.main()
