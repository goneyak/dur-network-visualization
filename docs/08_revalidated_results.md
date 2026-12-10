# Network analysis and research findings

**Reference:** 2026-03-12 source snapshot; [CI run 48041646042](https://github.com/goneyak/dur-network-visualization/actions/runs/48041646042). The pinned reference runtime and independent rebuild checks were subsequently verified in [run 48043263702](https://github.com/goneyak/dur-network-visualization/actions/runs/48043263702).

## Scope and methods

The analysis uses the same strict ingestion and graph pipeline as the application, rather than historical processed CSVs. Of 4,623 physical records across eight files, 4,614 pass structural parsing. Nine malformed records are quarantined. IC contributes 19 valid but excluded records; the app indexes 4,595 accepted records. The AC graph uses 1,741 records, canonicalized to 1,228 unordered code pairs and 459 nodes. Degree sum is 2,456. All original AC direction and rule conditions remain in the separate evidence index.

## Six descriptive analyses

| Analysis | Revalidated result | Interpretation boundary |
| --- | --- | --- |
| F1. Source-row frequency | Metformin–Iodixanol: 24 records; eight of the first ten ranked pairs involve Metformin | Row frequency does not measure independent evidence or severity |
| F2. Structural centrality | Rifampicin degree 52; SelegilineHydrochloride and Domperidone degree 51; Domperidone betweenness 0.229580; Ciprofloxacin 0.156699 | Unweighted degree and normalized betweenness describe graph topology only |
| F3. Population listings | CC 358, FC 52, BC 70; all three 12; CC+FC 50 | Listings are not patient-level determinations |
| F4. Communities | 34 Louvain communities, 21 connected components, modularity 0.610535; first ten communities contain 376 of 459 nodes | Unweighted algorithm, seed 42, no manually assigned mechanistic labels |
| F5. GC/AC overlap | 45 distinct pairs and 45 pair-class matches: NSAID 33, selective 5-HT1 receptor agonist 8, potassium-sparing diuretic 3, ergot alkaloid 1 | Shared source class membership is not a combined risk score |
| F6. Dose listing overlap | 103 nodes listed in DC; 6 of top 20 nodes by degree are DC-listed | Descriptive overlap, no prescribing priority implied |

Hub threshold: 75th percentile of degree (6); bridge threshold: 90th percentile of normalized betweenness (approximately 0.010909), additionally positive. Ties are retained. Roles: Hub + Bridge 37, Hub Only 82, Bridge Only 9, Peripheral 331. These roles are analyst-defined descriptive labels, not clinical categories.

## Historical topology comparison

All 844 unique historical edge keys and all 386 historical node codes appear in the current graph; 384 additional edges and 73 additional codes are present. This establishes set inclusion, not that the entire difference can be causally attributed to the malformed AC record. The historical processing provenance is incomplete.

## Reproduce

From the repository root, in the pinned reference environment:

```bash
python -m src.revalidate_findings --output-dir analysis_output
```

The command regenerates edges, nodes, centrality, communities, GC/AC matches, evidence and report.json. The original processed CSVs remain unchanged. CI artifacts include runtime versions, Git revision and SHA-256 checksums. The [analysis notebook](../notebooks/03_revalidated_findings.ipynb) uses the same module. These results describe the fixed source snapshot and do not establish clinical validity or current regulatory completeness.
