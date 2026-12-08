"""Literal search and source-pair lookup, independent of the UI.

Search does not infer synonyms or clinical applicability. An absent listing
is not a safety determination.
"""
import json
import unicodedata

from src.evidence import pair_evidence
from src.graph_identity import drug_choices


def normalized(value):
    return unicodedata.normalize("NFKC", str(value)).casefold().strip()


def ingredient_options(nodes, query=""):
    """Search canonical names, original aliases and ingredient codes."""
    choices = drug_choices(nodes)
    needle = normalized(query)
    matches = []
    for row in nodes.itertuples():
        values = [row.code, row.label_eng, row.label_kor]
        for aliases in row.aliases:
            values.extend(aliases)
        keys = [normalized(value) for value in values if value not in ("", "-")]
        if not needle or any(needle in value for value in keys):
            rank = 0 if needle in keys else 1 if any(v.startswith(needle) for v in keys) else 2
            matches.append((rank, normalized(choices[row.code]), row.code))
    return [code for _, _, code in sorted(matches)]


def reason_matches(index, query, category=None):
    """Literal substring search over individual original rule reasons."""
    needle = normalized(query)
    if not needle:
        return index.iloc[0:0].copy()
    records = index if category is None else index[index["category"] == category]
    mask = records["_source_fields_json"].map(
        lambda value: needle in normalized(json.loads(value).get("금기내용", "")))
    return records[mask]


def compare_pair(index, graph, left, right):
    if left == right:
        raise ValueError("Select two distinct ingredient codes")
    if left not in graph or right not in graph:
        raise ValueError("Select ingredient codes present in the AC graph")
    records = pair_evidence(index, left, right)
    expected = graph.edges[left, right]["raw_count"] if graph.has_edge(left, right) else 0
    if len(records) != expected:
        raise ValueError("Pair evidence and graph disagree")
    return records
