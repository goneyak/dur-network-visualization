import hashlib
import unittest
import pandas as pd
from src.pipeline import source_paths, load_pipeline, build_graph
from src.dur_loader import read_snapshot
from src.revalidate_findings import analyze, compare_historical, same_class_pairs


class RevalidationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        paths = tuple(source_paths())
        fingerprints = tuple(hashlib.sha256(p.read_bytes()).hexdigest() for p in paths)
        cls.edges, cls.nodes, _, _ = load_pipeline(paths, fingerprints)
        cls.graph = build_graph(cls.edges, cls.nodes)
        cls.gc, _ = read_snapshot(next(p for p in paths if "_GC" in p.name))
        cls.summary, cls.centrality, cls.partition, cls.matches = analyze(
            cls.edges, cls.nodes, cls.graph, cls.gc)

    def test_research_baseline(self):
        s = self.summary
        self.assertEqual((s["nodes"], s["edges"], s["accepted_ac_rows"]), (459, 1228, 1741))
        self.assertEqual(s["degree_sum"], 2456)
        self.assertEqual(sum(s["role_counts"].values()), 459)
        self.assertEqual(sum(s["community_sizes"]), 459)

    def test_communities_are_complete_disjoint_partition(self):
        self.assertEqual(len(self.partition), 459)
        self.assertTrue(self.partition.code.is_unique)
        self.assertEqual(set(self.partition.code), set(self.nodes.code))

    def test_centrality_is_deterministic(self):
        _, centrality, partition, _ = analyze(self.edges, self.nodes, self.graph, self.gc)
        pd.testing.assert_frame_equal(self.centrality, centrality)
        pd.testing.assert_frame_equal(self.partition, partition)

    def test_gc_overlap_distinguishes_pair_and_class_matches(self):
        edges = pd.DataFrame([dict(source_code="A", target_code="B",
                                   source_label_eng="Alpha", target_label_eng="Beta")])
        gc = pd.DataFrame({"DUR성분코드": ["A", "A", "A", "B", "B", "B", "B"],
                           "계열명": ["X", "Y", "-", "X", "X", "Y", "-"]})
        matches = same_class_pairs(edges, gc)
        self.assertEqual(set(matches.gc_class), {"X", "Y"})
        self.assertEqual(len(matches), 2)
        self.assertEqual(len(matches.drop_duplicates(["source_code", "target_code"])), 1)

    def test_historical_comparison_conserves_sets(self):
        c = compare_historical(self.edges, self.nodes)
        self.assertEqual(c["common_pairs"] + c["new_only_pairs"], 1228)
        self.assertEqual(c["common_codes"] + c["new_only_codes"], 459)
        self.assertEqual(c["common_pairs"] + c["legacy_only_pairs"], c["legacy_unique_pairs"])
        self.assertEqual(c["common_codes"] + c["legacy_only_codes"], c["legacy_unique_codes"])


if __name__ == "__main__":
    unittest.main()
