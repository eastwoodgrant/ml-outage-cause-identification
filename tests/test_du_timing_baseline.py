import importlib.util
from pathlib import Path
import unittest

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("du", ROOT / "scripts" / "supplementary" / "08_du_timing_baseline.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class ParseTimeTests(unittest.TestCase):
    def test_formats_in_the_du_file(self):
        out = m.parse_time(pd.Series([
            "Wednesday, March 17, 2021, 4:40:00 PM",   # usual format
            "Sunday, May 27, 2018, 11:00 PM",          # no seconds
            "4/3/2020  15:15:00 PM",                   # 24-hour clock with a stray PM
            "not a date",
        ]))
        self.assertEqual(out[0], pd.Timestamp("2021-03-17 16:40", tz="UTC"))
        self.assertEqual(out[1], pd.Timestamp("2018-05-27 23:00", tz="UTC"))
        self.assertEqual(out[2], pd.Timestamp("2020-04-03 15:15", tz="UTC"))
        self.assertTrue(pd.isna(out[3]))


if __name__ == "__main__":
    unittest.main()
