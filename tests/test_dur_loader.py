import tempfile
import unittest
from pathlib import Path

from src.dur_loader import read_snapshot

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
HEADER = "DUR일련번호,DUR성분코드,DUR유형,상태,금기내용\n"


class LoaderTests(unittest.TestCase):
    def read_fixture(self, text):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "source.csv"
            path.write_text(HEADER + text, encoding="utf-8-sig")
            return read_snapshot(path)

    def test_real_ac_snapshot_recovers_following_rows(self):
        frame, issues = read_snapshot(RAW / "OpenData_PotOpenDurIngr_AC20260312.csv")
        self.assertEqual(len(frame), 1741)
        self.assertEqual(len(issues), 1)
        self.assertEqual(issues[0]["serial"], "1492")
        self.assertEqual(issues[0]["line"], 428)
        self.assertIn("6054", set(frame["DUR일련번호"]))
        self.assertNotIn("1492", set(frame["DUR일련번호"]))
        pairs = {tuple(sorted(pair)) for pair in zip(
            frame["DUR성분코드"], frame["병용금기DUR성분코드"])}
        self.assertEqual(len(pairs), 1228)
        self.assertEqual(len(set(frame["DUR성분코드"]) |
                             set(frame["병용금기DUR성분코드"])), 459)

    def test_real_cc_snapshot(self):
        frame, issues = read_snapshot(RAW / "OpenData_PotOpenDurIngr_CC20260312.csv")
        self.assertEqual(len(frame), 1399)
        self.assertEqual({issue["serial"] for issue in issues},
                         {"2052", "2180", "2999", "2997", "3000", "3001", "3006", "2950"})
        self.assertEqual(len(issues), 8)
        self.assertTrue(all(issue["candidate_code"] for issue in issues))

    def test_other_real_sources(self):
        for category, count in {"BC": 227, "DC": 651, "EC": 95,
                                "FC": 107, "GC": 375, "IC": 19}.items():
            with self.subTest(category=category):
                frame, issues = read_snapshot(
                    RAW / f"OpenData_PotOpenDurIngr_{category}20260312.csv")
                self.assertEqual(len(frame), count)
                self.assertEqual(issues, [])

    def test_unexpected_malformed_record_fails_closed(self):
        with self.assertRaisesRegex(ValueError, "invalid record at line 3"):
            self.read_fixture('1,A,AC,정상,valid\n2,B,AC,정상,"broken\n3,C,AC,정상,valid\n')

    def test_raw_reason_preserved_and_codes_not_coerced(self):
        frame, issues = self.read_fixture('1,0001,AC,정상,"  a, b  "\n')
        self.assertEqual(frame.iloc[0]["DUR성분코드"], "0001")
        self.assertEqual(frame.iloc[0]["금기내용"], "  a, b  ")
        self.assertEqual(issues, [])

    def test_changed_snapshot_cannot_use_known_quarantine(self):
        original = RAW / "OpenData_PotOpenDurIngr_AC20260312.csv"
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / original.name
            path.write_bytes(original.read_bytes() + b"\n")
            with self.assertRaisesRegex(ValueError, "invalid record at line 428"):
                read_snapshot(path)


if __name__ == "__main__":
    unittest.main()
