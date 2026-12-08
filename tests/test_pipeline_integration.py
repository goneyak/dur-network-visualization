import hashlib
import subprocess
import sys
import unittest

from src.pipeline import source_paths, load_pipeline, build_graph
from src.presentation import (get_neighbor_table, get_top_hubs,
                              draw_ego_network_plotly_by_code, draw_global_network_plotly,
                              node_passes_filters)
from src.evidence import pair_evidence
from src.graph_identity import ordered_neighbors


class PipelineIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.paths = tuple(source_paths())
        cls.fingerprints = tuple(hashlib.sha256(path.read_bytes()).hexdigest()
                                 for path in cls.paths)
        cls.edges, cls.nodes, cls.issues, cls.evidence = load_pipeline(
            cls.paths, cls.fingerprints)
        cls.graph = build_graph(cls.edges, cls.nodes)
        cls.center = cls.nodes.iloc[0]["code"]

    def test_headless_import_has_no_streamlit(self):
        subprocess.run([sys.executable, "-c",
                        "import sys; import src.pipeline, src.presentation; "
                        "assert 'streamlit' not in sys.modules"], check=True)

    def test_pipeline_baseline(self):
        self.assertEqual((len(self.edges), len(self.nodes), len(self.evidence),
                          len(self.issues)), (1228, 459, 4595, 9))
        self.assertEqual(self.graph.number_of_edges(), 1228)
        self.assertEqual(self.graph.number_of_nodes(), 459)
        self.assertEqual(int(self.edges.raw_count.sum()), 1741)
        self.assertEqual(int(self.nodes.degree.sum()), 2456)

    def test_source_fingerprint_mismatch_is_rejected(self):
        fingerprints = ("wrong", *self.fingerprints[1:])
        with self.assertRaisesRegex(ValueError, "source changed"):
            load_pipeline(self.paths, fingerprints)

    def test_neighbor_table_and_evidence_agree(self):
        table = get_neighbor_table(self.graph, self.center, top_n_neighbors=5)
        expected = ordered_neighbors(self.graph, self.center, lambda _: True, 5)
        self.assertEqual(table["Ingredient code"].tolist(), expected)
        for row in table.to_dict("records"):
            self.assertEqual(row["Source Rows"], len(pair_evidence(
                self.evidence, self.center, row["Ingredient code"])))

    def test_filters_preserve_shared_neighbor_selection(self):
        table = get_neighbor_table(self.graph, self.center, preg_only=True, top_n_neighbors=20)
        expected = ordered_neighbors(self.graph, self.center,
            lambda attrs: node_passes_filters(attrs, preg_only=True), 20)
        self.assertEqual(table["Ingredient code"].tolist(), expected)

    def test_figures_and_hub_projection(self):
        figure = draw_ego_network_plotly_by_code(self.graph, self.center, top_n_neighbors=5)
        self.assertIsNotNone(figure)
        self.assertTrue(figure.data)
        self.assertIsNone(draw_ego_network_plotly_by_code(self.graph, "unknown"))
        global_figure = draw_global_network_plotly(self.graph, min_degree=20)
        self.assertTrue(global_figure.data)
        hubs = get_top_hubs(self.nodes, n=10)
        self.assertEqual(len(hubs), 10)
        self.assertEqual(hubs["Degree"].tolist(),
                         sorted(hubs["Degree"], reverse=True))


if __name__ == "__main__":
    unittest.main()
