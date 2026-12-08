"""Rebuild DUR research artifacts from validated sources, not historical outputs.

Run: python -m src.revalidate_findings --output-dir analysis_output
Historical CSVs are read for comparison only, never overwritten.
"""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import platform

import networkx as nx
import pandas as pd

from src.pipeline import source_paths, load_pipeline, build_graph
from src.dur_loader import read_snapshot

ROOT = Path(__file__).resolve().parents[1]
FLAGS = ("is_age_contra", "is_preg_contra", "is_elderly_caution",
         "is_group_overlap", "is_dose_caution", "is_duration_caution")


def same_class_pairs(edges, gc):
    memberships = defaultdict(set)
    for row in gc.to_dict("records"):
        code, category = row["DUR성분코드"], row["계열명"]
        if code not in ("", "-") and category not in ("", "-"):
            memberships[code].add(category)
    matches = []
    for row in edges.itertuples():
        for category in sorted(memberships[row.source_code] & memberships[row.target_code]):
            matches.append({"source_code": row.source_code, "target_code": row.target_code,
                            "source_label": row.source_label_eng, "target_label": row.target_label_eng,
                            "gc_class": category})
    return pd.DataFrame(matches, columns=["source_code", "target_code", "source_label",
                                          "target_label", "gc_class"])


def canonical_graph(graph):
    """Stable insertion order and unweighted topology for reproducible algorithms."""
    result = nx.Graph()
    result.add_nodes_from(sorted(graph.nodes))
    result.add_edges_from(sorted(tuple(sorted(pair)) for pair in graph.edges))
    return result


def analyze(edges, nodes, graph, gc):
    graph = canonical_graph(graph)
    centrality = nodes[["code", "label_eng", "degree", *FLAGS]].copy()
    centrality["betweenness"] = centrality["code"].map(nx.betweenness_centrality(graph))
    degree_threshold = float(centrality["degree"].quantile(.75))
    bridge_threshold = float(centrality["betweenness"].quantile(.90))
    centrality["hub"] = centrality["degree"] >= degree_threshold
    centrality["bridge"] = (centrality["betweenness"] >= bridge_threshold) & (centrality["betweenness"] > 0)
    centrality = centrality.sort_values(["degree", "code"], ascending=[False, True])
    bridge = centrality.sort_values(["betweenness", "code"], ascending=[False, True])
    communities = sorted(nx.community.louvain_communities(graph, seed=42, weight=None),
                         key=lambda members: (-len(members), tuple(sorted(members))))
    community_rows = [{"community": i + 1, "code": code}
                      for i, members in enumerate(communities) for code in sorted(members)]
    partition = pd.DataFrame(community_rows)
    matches = same_class_pairs(edges, gc)
    triple = centrality[list(FLAGS[:3])].all(axis=1)
    top20 = centrality.head(20)
    top_pairs = edges.sort_values(["raw_count", "source_code", "target_code"],
                                  ascending=[False, True, True]).head(10)
    role_counts = Counter(("Hub + Bridge" if h and b else "Hub Only" if h else
                           "Bridge Only" if b else "Peripheral")
                          for h, b in zip(centrality.hub, centrality.bridge))
    summary = {
        "nodes": len(nodes), "edges": len(edges), "accepted_ac_rows": int(edges.raw_count.sum()),
        "components": nx.number_connected_components(graph),
        "degree_sum": int(centrality.degree.sum()),
        "category_counts": {flag: int(centrality[flag].sum()) for flag in FLAGS},
        "triple_population_listings": int(triple.sum()),
        "pregnancy_and_elderly_listings": int((centrality.is_preg_contra & centrality.is_elderly_caution).sum()),
        "hub_degree_threshold": degree_threshold, "bridge_betweenness_threshold": bridge_threshold,
        "role_counts": dict(role_counts),
        "community_count": len(communities),
        "community_sizes": [len(members) for members in communities],
        "community_modularity": nx.community.modularity(graph, communities, weight=None),
        "top10_community_coverage": sum(map(len, communities[:10])),
        "gc_ac_unique_pairs": len(matches.drop_duplicates(["source_code", "target_code"])),
        "gc_ac_pair_class_matches": len(matches),
        "gc_class_counts": dict(sorted(Counter(matches.gc_class).items())),
        "dose_listings_top20_hubs": int(top20.is_dose_caution.sum()),
        "top10_source_row_pairs": top_pairs[["source_code", "target_code", "source_label_eng",
                                              "target_label_eng", "raw_count"]].to_dict("records"),
        "top10_degree": centrality[["code", "label_eng", "degree"]].head(10).to_dict("records"),
        "top10_betweenness": bridge[["code", "label_eng", "degree", "betweenness"]].head(10).to_dict("records"),
        "triple_population_codes": centrality.loc[triple, ["code", "label_eng", "degree"]].to_dict("records"),
        "dose_listed_top20_hubs": top20.loc[top20.is_dose_caution, ["code", "label_eng", "degree"]].to_dict("records"),
    }
    return summary, centrality, partition, matches


def compare_historical(edges, nodes, root=ROOT):
    base = root / "data" / "processed"
    old_edges = pd.read_csv(base / "ac_edge_table_english.csv", dtype=str, keep_default_na=False)
    old_nodes = pd.read_csv(base / "ac_node_table_with_overlay.csv", dtype=str, keep_default_na=False)
    def keys(frame):
        return {tuple(sorted(pair)) for pair in zip(frame.source_code, frame.target_code)}
    old, new = keys(old_edges), keys(edges)
    old_codes, new_codes = set(old_nodes.code), set(nodes.code)
    return {"legacy_edge_rows": len(old_edges), "legacy_unique_pairs": len(old),
            "legacy_node_rows": len(old_nodes), "legacy_unique_codes": len(old_codes),
            "common_pairs": len(old & new), "new_only_pairs": len(new - old),
            "legacy_only_pairs": len(old - new), "common_codes": len(old_codes & new_codes),
            "new_only_codes": len(new_codes - old_codes), "legacy_only_codes": len(old_codes - new_codes)}


def run(output_dir):
    paths = tuple(source_paths())
    fingerprints = tuple(hashlib.sha256(path.read_bytes()).hexdigest() for path in paths)
    edges, nodes, quarantined, evidence = load_pipeline(paths, fingerprints)
    graph = build_graph(edges, nodes)
    gc, _ = read_snapshot(next(path for path in paths if "_GC" in path.name))
    summary, centrality, partition, matches = analyze(edges, nodes, graph, gc)
    report = {
        "snapshot": "2026-03-12",
        "versions": {"python": platform.python_version(), "pandas": pd.__version__, "networkx": nx.__version__},
        "source_sha256": {path.name: digest for path, digest in zip(paths, fingerprints)},
        "quarantined": quarantined, "evidence_records": len(evidence),
        "scope": "AC graph and six overlay categories; IC excluded; source listings, not clinical risk",
        "metrics": summary, "historical_comparison": compare_historical(edges, nodes),
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    for name, frame in (("edges", edges), ("nodes", nodes), ("centrality", centrality),
                        ("communities", partition), ("gc_ac_matches", matches), ("evidence", evidence)):
        frame.to_csv(output_dir / f"{name}.csv", index=False, encoding="utf-8-sig")
    rendered = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)
    (output_dir / "report.json").write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=ROOT / "analysis_output")
    run(parser.parse_args().output_dir)
