import hashlib
import unittest

import pandas as pd

from src.pipeline import source_paths, load_pipeline, build_graph
from src.search import ingredient_options, reason_matches, compare_pair


class SearchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        paths = tuple(source_paths())
        fingerprints = tuple(hashlib.sha256(p.read_bytes()).hexdigest() for p in paths)
        cls.edges, cls.nodes, _, cls.index = load_pipeline(paths, fingerprints)
        cls.graph = build_graph(cls.edges, cls.nodes)

    def test_bilingual_and_code_search(self):
        for query in ("RIFAMPICIN", "리팜피신", "d000314"):
            self.assertIn("D000314", ingredient_options(self.nodes, query))
        self.assertEqual(ingredient_options(self.nodes, " D000314 "), ["D000314"])

    def test_alias_and_unicode_normalization(self):
        nodes = pd.DataFrame([
            dict(code="A", label_eng="Alpha", label_kor="알파",
                 aliases=(("Alpha", "알파"), ("Alternate", "별칭"))),
            dict(code="B", label_eng="Beta", label_kor="베타", aliases=(("Beta", "베타"),)),
        ])
        self.assertEqual(ingredient_options(nodes, "ＡＬＴＥＲＮＡＴＥ"), ["A"])
        self.assertEqual(ingredient_options(nodes, "별칭"), ["A"])
        self.assertEqual(ingredient_options(nodes, "["), [])
        self.assertEqual(len(ingredient_options(nodes)), 2)

    def test_unmatched_and_empty_queries(self):
        self.assertEqual(ingredient_options(self.nodes, "unmatched-xyz123"), [])
        self.assertEqual(len(ingredient_options(self.nodes, "")), 459)
        self.assertTrue(reason_matches(self.index, " ").empty)

    def test_literal_source_reason_and_category_filter(self):
        import json
        matches = reason_matches(self.index, "횡문근융해증", "AC")
        self.assertFalse(matches.empty)
        self.assertTrue((matches.category == "AC").all())
        self.assertTrue(all("횡문근융해증" in json.loads(s)["금기내용"]
                            for s in matches["_source_fields_json"]))
        # A regex metacharacter is a literal, not an executable pattern.
        for raw in reason_matches(self.index, "[" )["_source_fields_json"]:
            self.assertIn("[", json.loads(raw)["금기내용"])

    def test_pair_comparison_preserves_evidence_and_direction(self):
        a, b = next(iter(self.graph.edges))
        first = compare_pair(self.index, self.graph, a, b)
        second = compare_pair(self.index, self.graph, b, a)
        pd.testing.assert_frame_equal(first, second)
        self.assertEqual(len(first), self.graph.edges[a, b]["raw_count"])

    def test_missing_pair_and_invalid_codes(self):
        a = next(iter(self.graph))
        b = next(n for n in self.graph if n != a and not self.graph.has_edge(a, n))
        self.assertTrue(compare_pair(self.index, self.graph, a, b).empty)
        with self.assertRaises(ValueError):
            compare_pair(self.index, self.graph, a, a)
        with self.assertRaises(ValueError):
            compare_pair(self.index, self.graph, a, "unknown-code")


if __name__ == "__main__":
    unittest.main()
