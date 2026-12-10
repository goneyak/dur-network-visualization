# DUR Risk Map

[![CI](https://github.com/goneyak/dur-network-visualization/actions/workflows/source-audit.yml/badge.svg?branch=main)](https://github.com/goneyak/dur-network-visualization/actions/workflows/source-audit.yml)

An interactive network explorer for Korean Drug Utilization Review (DUR) rules, combining regulatory data engineering, graph analysis and record-level evidence retrieval.

[Hosted demo](https://dur-network-visualization-uwk4hnvx6ejtpdatrthux7.streamlit.app) · [Research findings](docs/08_revalidated_results.md) · [Data model](docs/02_data_dictionary.md)

> Research prototype based on the 2026-03-12 snapshot. Nine malformed records are excluded. Network relationships and source listings are not patient-specific clinical recommendations.

## Motivation

DUR information spans multiple regulatory tables. Repeated ingredient pairs, combination codes and formulation-specific conditions make it difficult to explore relationships while preserving original rule context.

DUR Risk Map converts co-administration contraindication (AC) records into a code-keyed graph, adds six categories of rule listings and provides direct access to individual source records.

## Network at a glance

| Metric | Result |
| --- | ---: |
| Searchable source records | 4,595 |
| Accepted AC records | 1,741 |
| Ingredient-code nodes | 459 |
| Unique undirected AC edges | 1,228 |
| Connected components | 21 |
| Louvain communities | 34 |
| Automated regression and integration tests | 46 |

The rebuilt network contains all 386 historical node codes and 844 historical edge keys, plus 73 nodes and 384 edges. The [research results](docs/08_revalidated_results.md) document this topology comparison and its interpretation.

## Interactive features

| View | Capability |
| --- | --- |
| Ego Network | Explore direct neighbors of a selected ingredient |
| Global Network | Explore the network with degree and category filters |
| Compare ingredients | Inspect pair-specific AC records and separate ingredient listings |
| Search source reasons | Search original rule text across seven loaded categories |

Ingredient lookup supports Korean and English names, aliases and DUR codes. Evidence tables and CSV exports preserve rule identifiers, original fields, file names, physical line numbers and source Git blob identifiers.

![Ego-network interface in the original prototype](docs/screenshots/01_home_rifampicin.png)

*Original prototype screenshot. The current repository implements the four views above; the hosted deployment revision has not been verified.*

## Engineering design

```mermaid
flowchart TD
    A["DUR CSV snapshot"] --> B["Strict ingestion and validation"]
    B --> C["Canonical AC pairs + six category overlays"]
    B --> D["Source-record evidence index"]
    B --> Q["Known malformed records: quarantine"]
    C --> E["NetworkX graph + invariants"]
    E --> F["Streamlit / Plotly explorer"]
    D --> F
    Q --> F
    E --> G["Reproducible research analysis"]
    D --> G
```

| Design | Purpose |
| --- | --- |
| Strict snapshot ingestion | Quarantine exact known malformed records and stop on unexpected structural errors |
| Canonical graph identity | Deduplicate unordered code pairs while retaining source-row counts and aliases |
| Separate evidence index | Preserve rule direction, conditions and original source provenance |
| Shared headless pipeline | Use the same data processing logic in the app and research analysis |
| Reproducible reference environment | Verify invariants, application execution and regenerated analysis outputs |

**Stack:** Python · pandas · NetworkX · Plotly · Streamlit · GitHub Actions

## Network analysis

The six descriptive analyses cover source-row frequency, degree and betweenness centrality, population listings, community detection, therapeutic-class overlap and dose-caution listings.

- Rifampicin has the highest degree (52); Domperidone and SelegilineHydrochloride have degree 51.
- The unweighted Louvain partition (seed 42) contains 34 communities.
- 45 AC pairs share a GC class, and 103 graph nodes have a dose-caution listing.

These describe the topology and contents of the source snapshot, not clinical severity or safety. See the [full findings and methods](docs/08_revalidated_results.md).

## Local development

Reference environment: CPython 3.12.16 on Linux.

```bash
git clone https://github.com/goneyak/dur-network-visualization.git
cd dur-network-visualization
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt -c constraints-ci.txt
python -m streamlit run app.py
```

Other operating systems may require adapted dependency constraints.

## Reproducibility

```bash
python -m unittest discover -s tests -v
python src/audit_source.py --report-only --legacy-probe
python -m src.revalidate_findings --output-dir analysis_output
```

The research command generates six CSV tables and a JSON report. The [analysis notebook](notebooks/03_revalidated_findings.ipynb) uses the same pipeline. CI checks dependencies, compilation, 46 tests, Streamlit interactions and identical analysis outputs under two Python hash seeds. Artifacts include runtime versions, Git revision and SHA-256 checksums.

## Data scope and documentation

The application loads AC (co-administration contraindications) and six overlays: BC (age), CC (pregnancy), DC (dose), EC (duration), FC (elderly) and GC (therapeutic duplication). IC (excipient caution) is audited separately and is not integrated.

The eight source files contain 4,623 physical records; nine malformed AC/CC records are quarantined and 19 valid IC records are outside the app. A missing relationship or listing does not imply medication safety. Source publisher attribution and redistribution terms remain unverified; see [source integrity](docs/07_source_integrity_audit.md).

| Document | Contents |
| --- | --- |
| [Project scope](docs/00_project_brief.md) | Goals and implemented features |
| [Data understanding](docs/01_data_understanding.md) | Source categories and modeling |
| [Data dictionary](docs/02_data_dictionary.md) | Source fields and derived structures |
| [Design decisions](docs/03_design_decisions.md) | Engineering rationale |
| [Project summary](docs/06_project_complete.md) | Current deliverables |
| [Source integrity](docs/07_source_integrity_audit.md) | Structural defects and data-use scope |
| [Research results](docs/08_revalidated_results.md) | Methods and six findings |
| [Engineering history](docs/09_audit_summary.md) | Verification and development history |
| [Historical tables](data/processed/README.md) | Comparison artifacts |
