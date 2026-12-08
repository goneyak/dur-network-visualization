import csv
import json
import unittest
from pathlib import Path

from src.dur_loader import read_snapshot
from src.evidence import (build_evidence_index, pair_evidence, ingredient_evidence,
                          evidence_display, flag_label, reason_preview)
from src.graph_identity import build_edge_table

RAW = Path(__file__).resolve().parents[1] / "data" / "raw"


class EvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.frames = {
            category: read_snapshot(RAW / f"OpenData_PotOpenDurIngr_{category}20260312.csv")[0]
            for category in ("AC", "BC", "CC", "FC", "GC", "DC", "EC")
        }
        cls.index = build_evidence_index(cls.frames)

    def test_all_source_records_are_indexed(self):
        self.assertEqual(len(self.index), 4595)
        self.assertEqual(len(self.index), sum(map(len, self.frames.values())))
        self.assertFalse(self.index.duplicated(["_source_file", "_source_blob_sha", "_source_line"]).any())

    def test_every_edge_links_all_original_records(self):
        edges = build_edge_table(self.frames["AC"], str, reason_preview)
        for edge in edges.itertuples():
            records = pair_evidence(self.index, edge.source_code, edge.target_code)
            self.assertEqual(len(records), edge.raw_count)
        self.assertEqual(len(edges), 1228)
        self.assertEqual(int(edges.raw_count.sum()), 1741)

    def test_pair_lookup_is_symmetric_but_direction_preserved(self):
        ac = self.frames["AC"]
        counts = ac.groupby(["DUR성분코드", "병용금기DUR성분코드"]).size()
        a, b = next((a, b) for a, b in counts.index if (b, a) in counts.index)
        forward = pair_evidence(self.index, a, b)
        reverse = pair_evidence(self.index, b, a)
        self.assertEqual(list(forward._source_line), list(reverse._source_line))
        self.assertEqual(set(zip(forward["DUR성분코드"], forward["병용금기DUR성분코드"])),
                         {(a, b), (b, a)})

    def test_overlay_records_preserve_grade_route_and_original_fields(self):
        cc = self.frames["CC"]
        code = cc.iloc[0]["DUR성분코드"]
        records = ingredient_evidence(self.index, code)
        cc_records = records[records["category"] == "CC"]
        self.assertEqual(len(cc_records), int((cc["DUR성분코드"] == code).sum()))
        table = evidence_display(cc_records)
        for pos, source in enumerate(cc_records.to_dict("records")):
            original = json.loads(source["_source_fields_json"])
            for field in ("등급", "제형", "금기내용", "고시일자", "비고"):
                self.assertEqual(table.iloc[pos][field], original[field])

    def test_provenance_points_to_exact_csv_line(self):
        row = self.index.iloc[-1]
        path = RAW / row["_source_file"]
        lines = path.read_text(encoding="utf-8-sig").split("\n")
        header = next(csv.reader([lines[0]], strict=True))
        fields = next(csv.reader([lines[row["_source_line"] - 1]], strict=True))
        original = {key.strip(): value for key, value in zip(header, fields)
                    if key.strip() and not key.strip().startswith("Unnamed")}
        self.assertEqual(json.loads(row["_source_fields_json"]), original)

    def test_missing_flags_do_not_imply_safety(self):
        self.assertEqual(flag_label(False), "Not found in snapshot")
        self.assertEqual(flag_label(True), "Listed")

    def test_preview_is_literal_not_rewritten(self):
        text = "  route A / except B; only when C  "
        self.assertEqual(reason_preview(text, 100), text)
        self.assertEqual(reason_preview(text, 12), text[:12] + "…")


if __name__ == "__main__":
    unittest.main()
