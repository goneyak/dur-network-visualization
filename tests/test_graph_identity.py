import unittest
from pathlib import Path

import networkx as nx
import pandas as pd

from src.dur_loader import read_snapshot
from src.graph_identity import (build_edge_table, build_node_table, validate_graph,
                                drug_choices, ordered_neighbors)

RAW = Path(__file__).resolve().parents[1] / "data" / "raw"


def record(a, b, en_a, en_b, reason):
    return {"DUR성분코드": a, "병용금기DUR성분코드": b,
            "DUR성분명영문": en_a, "병용금기DUR성분영문명": en_b,
            "DUR성분명": en_a, "병용금기DUR성분명": en_b, "금기내용": reason}


def tables(rows):
    edges = build_edge_table(pd.DataFrame(rows), lambda s: s, lambda s: s[:100])
    nodes = build_node_table(edges)
    return edges, nodes


def graph_for(edges, nodes):
    graph = nx.Graph()
    for row in nodes.to_dict("records"):
        graph.add_node(row["code"], **row)
    graph.add_edges_from(zip(edges.source_code, edges.target_code))
    return graph


class GraphIdentityTests(unittest.TestCase):
    def test_reverse_pair_aliases_and_source_count(self):
        rows = [record("A", "B", "Alpha", "Beta", "reason 1"),
                record("B", "A", "Beta", "Alias", "reason 2"),
                record("A", "B", "Alpha", "Beta", "reason 1")]
        edges, nodes = tables(rows)
        self.assertEqual(len(edges), 1)
        self.assertEqual(len(nodes), 2)
        self.assertEqual(edges.iloc[0].raw_count, 3)
        self.assertEqual(set(edges.iloc[0].source_aliases),
                         {("Alpha", "Alpha"), ("Alias", "Alias")})
        self.assertEqual(edges.iloc[0].reason_raw, "reason 1 / reason 2")
        validate_graph(graph_for(edges, nodes), edges, nodes, 3)

    def test_identical_display_labels_still_have_distinct_codes(self):
        edges, nodes = tables([record("A", "B", "Same", "Same", "reason")])
        self.assertEqual(drug_choices(nodes), {"A": "Same [A]", "B": "Same [B]"})
        validate_graph(graph_for(edges, nodes), edges, nodes, 1)

    def test_invalid_codes_are_rejected(self):
        for a, b in [("-", "B"), ("A", "A"), ("", "B")]:
            with self.subTest(a=a, b=b), self.assertRaises(ValueError):
                tables([record(a, b, "Alpha", "Beta", "reason")])

    def test_graph_validator_catches_missing_edge_and_degree(self):
        edges, nodes = tables([record("A", "B", "Alpha", "Beta", "reason")])
        graph = graph_for(edges, nodes)
        graph.remove_edge("A", "B")
        with self.assertRaisesRegex(ValueError, "topology"):
            validate_graph(graph, edges, nodes)
        graph.add_edge("A", "B")
        nodes.loc[nodes.code == "A", "degree"] = 2
        with self.assertRaisesRegex(ValueError, "degree"):
            validate_graph(graph, edges, nodes)

    def test_source_conservation(self):
        edges, nodes = tables([record("A", "B", "Alpha", "Beta", "reason")])
        with self.assertRaisesRegex(ValueError, "conservation"):
            validate_graph(graph_for(edges, nodes), edges, nodes, 2)

    def test_neighbor_order_is_stable_and_filterable(self):
        edges, nodes = tables([record("A", "C", "A", "Same", "x"),
                               record("A", "B", "A", "Same", "x"),
                               record("B", "D", "Same", "D", "x")])
        graph = graph_for(edges, nodes)
        self.assertEqual(ordered_neighbors(graph, "A", lambda _: True, 2), ["B", "C"])
        self.assertEqual(ordered_neighbors(graph, "A", lambda n: n["code"] == "C", 1), ["C"])

    def test_real_snapshot_graph_invariants(self):
        frame, issues = read_snapshot(RAW / "OpenData_PotOpenDurIngr_AC20260312.csv")
        edges = build_edge_table(frame, str, lambda s: s[:100])
        nodes = build_node_table(edges)
        graph = graph_for(edges, nodes)
        self.assertEqual(len(issues), 1)
        self.assertEqual((len(edges), len(nodes)), (1228, 459))
        self.assertEqual(int(edges.raw_count.sum()), 1741)
        self.assertEqual(int(nodes.degree.sum()), 2456)
        validate_graph(graph, edges, nodes, len(frame))


if __name__ == "__main__":
    unittest.main()
