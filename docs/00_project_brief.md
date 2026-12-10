# Project scope

DUR Risk Map is a research-oriented explorer of ingredient-code relationships and original Korean Drug Utilization Review records.

## Objective

Make co-administration contraindication relationships and associated DUR listings easier to inspect while preserving the regulatory source context.

## Current implementation

- An undirected AC graph with one node per DUR code and one edge per unordered code pair.
- Six node-level listing overlays: BC, CC, DC, EC, FC and GC.
- Four views: Ego Network, Global Network, Compare ingredients and Search source reasons.
- Bilingual ingredient lookup, original source-record tables and CSV evidence exports.
- A shared ingestion and graph pipeline, automated checks and reproducible descriptive network analysis.

## Boundaries

Graph edges and flags represent recorded listings in the 2026-03-12 snapshot. They do not determine individual patient applicability or predict adverse events. Combination codes remain distinct, IC is not integrated, and nine malformed records are excluded.

See the [project summary](06_project_complete.md), [design decisions](03_design_decisions.md) and [research results](08_revalidated_results.md).
