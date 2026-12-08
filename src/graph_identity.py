"""Code-keyed ingredient graph construction and integrity checks."""
from collections import defaultdict

import pandas as pd


def clean_text(value):
    if pd.isna(value):
        return "-"
    return str(value).strip() or "-"


def build_edge_table(ac_df, clean_reason, shorten_reason):
    """Aggregate by unordered ingredient code pair, never by labels.

    Display labels are selected deterministically from all observations;
    all observed label pairs remain available as aliases. Raw source text
    is retained for display, with record-level provenance deferred.
    """
    labels = defaultdict(set)
    pairs = defaultdict(list)
    for row in ac_df.to_dict("records"):
        a = clean_text(row["DUR성분코드"])
        b = clean_text(row["병용금기DUR성분코드"])
        if "-" in (a, b) or a == b:
            raise ValueError(f"Invalid AC endpoints: {a}, {b}")
        for code, en, ko in (
            (a, row["DUR성분명영문"], row["DUR성분명"]),
            (b, row["병용금기DUR성분영문명"], row["병용금기DUR성분명"]),
        ):
            labels[code].add((clean_text(en), clean_text(ko)))
        pairs[tuple(sorted((a, b)))].append(row["금기내용"])

    def label_fields(code, side):
        aliases = sorted(labels[code])
        en, ko = min(aliases, key=lambda pair: (pair[0] == "-", pair[1] == "-", pair))
        return {f"{side}_code": code,
                f"{side}_label_eng": en if en != "-" else (ko if ko != "-" else code),
                f"{side}_label_kor": ko,
                f"{side}_aliases": tuple(aliases)}

    def join_unique(values):
        return " / ".join(dict.fromkeys(
            str(v) for v in values if not pd.isna(v) and str(v).strip())) or "-"

    edges = []
    for (a, b), reasons in sorted(pairs.items()):
        raw = join_unique(reasons)
        clean = join_unique(clean_reason(v) for v in reasons)
        edges.append({**label_fields(a, "source"), **label_fields(b, "target"),
                      "reason_raw": raw, "reason_clean": clean,
                      "reason_short": shorten_reason(clean), "reason": clean,
                      "raw_count": len(reasons)})
    if not edges:
        raise ValueError("No valid AC edges")
    return pd.DataFrame(edges).sort_values(
        ["raw_count", "source_code", "target_code"],
        ascending=[False, True, True]).reset_index(drop=True)


def build_node_table(edge_df):
    if edge_df.duplicated(["source_code", "target_code"]).any():
        raise ValueError("Duplicate canonical AC pair")
    columns = ["code", "label_eng", "label_kor", "aliases"]
    endpoints = []
    for side in ("source", "target"):
        endpoints.append(edge_df[[f"{side}_{c}" for c in columns]].set_axis(columns, axis=1))
    all_nodes = pd.concat(endpoints, ignore_index=True)
    nodes = all_nodes.drop_duplicates()
    if nodes["code"].duplicated().any():
        raise ValueError("Inconsistent canonical ingredient labels")
    degree = all_nodes["code"].value_counts()
    nodes = nodes.assign(degree=nodes["code"].map(degree).astype(int))
    return nodes.sort_values(["degree", "label_eng", "code"],
                             ascending=[False, True, True]).reset_index(drop=True)


def validate_graph(graph, edges, nodes, expected_source_rows=None):
    """Ensure nothing is silently overwritten in the graph representation."""
    if nodes["code"].duplicated().any():
        raise ValueError("Duplicate node code")
    if not (edges["source_code"] < edges["target_code"]).all():
        raise ValueError("Noncanonical or self-loop edge")
    if edges.duplicated(["source_code", "target_code"]).any():
        raise ValueError("Duplicate edge key")
    expected_pairs = set(zip(edges["source_code"], edges["target_code"]))
    actual_pairs = {tuple(sorted(pair)) for pair in graph.edges}
    if expected_pairs != actual_pairs or set(nodes["code"]) != set(graph.nodes):
        raise ValueError("Graph topology differs from tables")
    if any(graph.degree(code) != degree for code, degree in zip(nodes["code"], nodes["degree"])):
        raise ValueError("Graph degree differs from node table")
    if int(nodes["degree"].sum()) != 2 * len(edges):
        raise ValueError("Degree sum violates handshaking invariant")
    if expected_source_rows is not None and int(edges["raw_count"].sum()) != expected_source_rows:
        raise ValueError("AC source row conservation failed")


def drug_choices(nodes):
    """Return stable codes and unique, human-readable selector labels."""
    if nodes["code"].duplicated().any():
        raise ValueError("Duplicate code in drug selector")
    ordered = nodes.sort_values(["label_eng", "code"])
    return {row.code: f"{row.label_eng} [{row.code}]" for row in ordered.itertuples()}


def ordered_neighbors(graph, center, predicate, limit):
    return sorted((n for n in graph.neighbors(center) if predicate(graph.nodes[n])),
                  key=lambda n: (-graph.degree(n), graph.nodes[n].get("label_eng", n), n))[:limit]
