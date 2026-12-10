# Current project summary

The current DUR Risk Map brings together interactive rule exploration, data integrity controls and reproducible network research.

## Deliverables

| Component | Implementation |
| --- | --- |
| Application | [app.py](../app.py), four interactive views and evidence exports |
| Data pipeline | [pipeline.py](../src/pipeline.py), strict source ingestion, code-keyed graph and six overlays |
| Evidence | [evidence.py](../src/evidence.py), source-record lookup and provenance |
| Research | [revalidate_findings.py](../src/revalidate_findings.py) and [analysis notebook](../notebooks/03_revalidated_findings.ipynb) |
| Verification | [CI workflow](../.github/workflows/source-audit.yml), 46 regression/integration tests, application smoke test and repeatable analysis outputs |

## Results at a glance

The rebuilt graph has 459 nodes, 1,228 unique AC edges and 21 connected components. The app indexes 4,595 source records. Six descriptive analyses cover source-row frequency, centrality, population listings, community detection, GC/AC overlap and DC overlap.

See [research results](08_revalidated_results.md) for exact metrics, definitions and interpretation. The network is not a clinical risk score.

## Project evolution

The original March 25, 2026 MVP and analysis used 386 nodes and 844 edge keys. The current pipeline retains those keys and adds 73 nodes and 384 edges. The original summary and its superseded interpretations are preserved in the [pre-update document](https://github.com/goneyak/dur-network-visualization/blob/e1ae555e9b4f7bd411e3732a736ce8bd975837cd/docs/06_project_complete.md). Historical tables are comparison artifacts, not current application inputs.

## Further work

- Confirm the nine malformed source records with an authoritative source.
- Develop appropriate modeling for IC and improve dataset updates.
- Verify source attribution and redistribution terms.
- Verify the hosted deployment revision and refresh screenshots.
- Consider independent clinical review before any clinical application.

For installation and execution, see the [README](../README.md). For engineering history, see [engineering history](09_audit_summary.md).
