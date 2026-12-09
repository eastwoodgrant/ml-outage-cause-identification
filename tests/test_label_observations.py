import importlib.util
from pathlib import Path
import unittest

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("label_obs", ROOT / "scripts" / "04_label_observations.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


def ts(s):
    return pd.Timestamp(s, tz="UTC")


class CauseGroupTests(unittest.TestCase):
    def test_groups(self):
        self.assertEqual(m.cause_group("government-ordered"), "shutdown")
        self.assertEqual(m.cause_group("exams"), "shutdown")
        self.assertEqual(m.cause_group("war"), "conflict")
        self.assertEqual(m.cause_group("cable-cut"), "outage")
        self.assertEqual(m.cause_group("unknown"), "unknown")
        self.assertEqual(m.cause_group("unable to find"), "unknown")
        self.assertEqual(m.cause_group(float("nan")), "unknown")


class LocalTimeTests(unittest.TestCase):
    def test_single_zone_country(self):
        df = pd.DataFrame({"country_code": ["IQ"], "start_utc": [ts("2024-06-01 03:00")]})
        out = m.local_time(df)
        self.assertEqual(out["local_start_hour"].iloc[0], 6)  # Baghdad is UTC+3
        self.assertFalse(out["tz_ambiguous"].iloc[0])

    def test_multi_offset_country_is_flagged(self):
        df = pd.DataFrame({"country_code": ["US"], "start_utc": [ts("2024-06-01 12:00")]})
        self.assertTrue(m.local_time(df)["tz_ambiguous"].iloc[0])

    def test_missing_country(self):
        df = pd.DataFrame({"country_code": [None], "start_utc": [ts("2024-06-01 12:00")]})
        out = m.local_time(df)
        self.assertTrue(pd.isna(out["local_start_hour"].iloc[0]))
        self.assertTrue(out["tz_ambiguous"].iloc[0])


class RecurrenceTests(unittest.TestCase):
    def frame(self, starts, entity=None):
        n = len(starts)
        return pd.DataFrame({"scope": ["country"] * n,
                             "ioda_entity_code": entity or ["IQ"] * n,
                             "start_utc": [ts(s) for s in starts]})

    def test_daily_repeat_within_tolerance(self):
        out = m.recurrence(self.frame(["2024-06-01 03:00", "2024-06-02 03:50"]))
        self.assertTrue(out["recur_24h"].all())

    def test_outside_tolerance(self):
        out = m.recurrence(self.frame(["2024-06-01 03:00", "2024-06-02 05:00"]))
        self.assertFalse(out["recur_24h"].any())

    def test_other_entity_does_not_count(self):
        out = m.recurrence(self.frame(["2024-06-01 03:00", "2024-06-02 03:00"], entity=["IQ", "SY"]))
        self.assertFalse(out["recur_24h"].any())
        self.assertEqual(out["n_same_entity_7d"].tolist(), [0, 0])

    def test_week_count(self):
        out = m.recurrence(self.frame(["2024-06-01", "2024-06-03", "2024-06-20"]))
        self.assertEqual(out["n_same_entity_7d"].tolist(), [1, 1, 0])


class OverlapTests(unittest.TestCase):
    def test_later_overlapping_record_is_flagged(self):
        df = pd.DataFrame({
            "scope": ["country"] * 4,
            "ioda_entity_code": ["SY", "SY", "SY", "IQ"],
            "start_utc": [ts("2024-06-05 03:00"), ts("2024-06-05 02:55"), ts("2024-06-06 03:00"),
                          ts("2024-06-05 03:00")],
            "end_utc": [ts("2024-06-05 05:45"), ts("2024-06-05 05:45"), ts("2024-06-06 05:00"),
                        ts("2024-06-05 05:00")],
        })
        # The 02:55 record is earliest, so the 03:00 one is the duplicate; the next day and
        # the other country are not.
        self.assertEqual(m.flag_overlaps(df).tolist(), [True, False, False, False])

    def test_nested_record_after_long_one(self):
        df = pd.DataFrame({
            "scope": ["asn"] * 3, "ioda_entity_code": ["1"] * 3,
            "start_utc": [ts("2024-01-01 00:00"), ts("2024-01-01 01:00"), ts("2024-01-01 05:00")],
            "end_utc": [ts("2024-01-01 10:00"), ts("2024-01-01 02:00"), ts("2024-01-01 06:00")],
        })
        self.assertEqual(m.flag_overlaps(df).tolist(), [False, True, True])


class LabelTests(unittest.TestCase):
    def labels(self, doc, kio_match, kio_pos):
        df = pd.DataFrame({"doc_cause_group": doc, "kio_match": kio_match})
        return m.shutdown_label(df, pd.Series(kio_pos)).tolist()

    def test_documented_shutdown_is_positive(self):
        self.assertEqual(self.labels(["shutdown"], [False], [False]), [True])

    def test_kio_positive_on_undocumented(self):
        self.assertEqual(self.labels(["unknown"], [True], [True]), [True])

    def test_documentation_beats_kio(self):
        # A documented outage or conflict cause is not overridden by a KIO match,
        # and a KIO-matched outage is not a clean negative either.
        self.assertEqual(self.labels(["outage", "conflict"], [True, True], [True, True]), [None, None])

    def test_documented_outage_without_kio_is_negative(self):
        self.assertEqual(self.labels(["outage"], [False], [False]), [False])

    def test_weak_kio_match_is_unlabeled(self):
        # Matched by the loose rule only (subnational / long record): no strict label.
        self.assertEqual(self.labels(["unknown"], [True], [False]), [None])


if __name__ == "__main__":
    unittest.main()
