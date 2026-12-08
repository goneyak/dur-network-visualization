import csv
import io
import tempfile
import unittest
from pathlib import Path

from src.audit_source import audit_file, parse_line

HEADER = ["DUR일련번호", "DUR유형", "DUR성분코드", "DUR성분명영문", "DUR성분명",
          "병용금기DUR성분코드", "병용금기DUR성분영문명", "병용금기DUR성분명",
          "단일복합구분코드", "병용금기단일복합구분코드", "상태", "금기내용"]


def row(serial, a, b, name_a, name_b, reason="reason"):
    return [serial, "병용금기", a, name_a, name_a, b, name_b, name_b,
            "단일", "단일", "정상", reason]


def encoded(values):
    stream = io.StringIO()
    csv.writer(stream, lineterminator="\n").writerow(values)
    return stream.getvalue()


class AuditTests(unittest.TestCase):
    def audit(self, lines):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "test.csv"
            path.write_text(encoded(HEADER) + "".join(lines), encoding="utf-8-sig")
            return audit_file(path, "AC")

    def test_unclosed_quote_does_not_hide_later_records(self):
        broken = encoded(row("2", "B", "C", "Beta", "Gamma")).rstrip("\n")
        broken = broken.removesuffix("reason") + '"reason\n'
        result = self.audit([encoded(row("1", "A", "B", "Alpha", "Beta")),
                             broken, encoded(row("3", "C", "D", "Gamma", "Delta"))])
        self.assertEqual(result["physical_records"], 3)
        self.assertEqual(result["valid_records"], 2)
        self.assertEqual(result["errors"][0]["candidate_serial"], "2")
        self.assertEqual(result["errors"][0]["line"], 3)
        self.assertEqual(result["unique_pairs"], 2)

    def test_quoted_commas_and_escaped_quotes(self):
        self.assertEqual(parse_line('a,"b,c","d""e"\n'), ["a", "b,c", 'd"e'])

    def test_pair_identity_is_independent_of_labels_and_direction(self):
        result = self.audit([encoded(row("1", "A", "B", "Alpha", "Beta")),
                             encoded(row("2", "B", "A", "Beta", "Alias"))])
        self.assertEqual(result["unique_pairs"], 1)
        self.assertEqual(result["unique_nodes"], 2)
        self.assertEqual(result["bidirectional_pairs"], 1)
        self.assertEqual(result["pair_label_variant_groups"], 1)
        self.assertEqual(result["multi_label_codes"], 1)

    def test_width_mismatch_reported(self):
        result = self.audit(["1,too,few\n", encoded(row("2", "A", "B", "A", "B"))])
        self.assertEqual(result["invalid_records"], 1)
        self.assertEqual(result["valid_records"], 1)

    def test_same_display_name_different_codes(self):
        result = self.audit([encoded(row("1", "A", "B", "Shared", "Shared"))])
        self.assertEqual(result["ambiguous_display_labels"], 1)

    def test_missing_code_and_self_loop(self):
        result = self.audit([encoded(row("1", "-", "B", "Missing", "Beta")),
                             encoded(row("2", "A", "A", "Alpha", "Alpha"))])
        self.assertEqual(result["missing_pair_code"], 1)
        self.assertEqual(result["self_loops"], 1)
        self.assertEqual(result["unique_pairs"], 0)


if __name__ == "__main__":
    unittest.main()
