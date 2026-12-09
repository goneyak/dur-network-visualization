# DUR Risk Map

[![CI](https://github.com/goneyak/dur-network-visualization/actions/workflows/source-audit.yml/badge.svg?branch=main)](https://github.com/goneyak/dur-network-visualization/actions/workflows/source-audit.yml)

An interactive, evidence-traceable network explorer for Korean Drug Utilization Review (DUR) rules, built with Python, pandas, NetworkX, Plotly and Streamlit.

[Hosted demo](https://dur-network-visualization-uwk4hnvx6ejtpdatrthux7.streamlit.app) · [Research findings](docs/08_revalidated_results.md) · [Data audit](docs/07_source_integrity_audit.md)

> Research prototype using the 2026-03-12 data snapshot. Not clinical decision support.

## Network at a glance

| Metric | Result |
| --- | ---: |
| Accepted source records indexed by the app | 4,595 |
| Accepted AC records | 1,741 |
| Ingredient-code nodes | 459 |
| Unique undirected AC edges | 1,228 |
| Connected components | 21 |
| Louvain communities (unweighted, seed 42) | 34 |
| Automated regression and integration tests | 46 |

Rifampicin has the highest degree (52), followed by Domperidone and SelegilineHydrochloride (51 each). Forty-five AC pairs share a GC class, and 103 graph ingredients have a dose-caution listing. These measures describe the source dataset and network structure, not clinical risk.

Compared with the historical output, the validated graph retains every previous node and edge key, adding 73 nodes and 384 edges. The cause of the entire difference cannot be attributed to parsing errors alone. See the [six revalidated analyses](docs/08_revalidated_results.md) and [audit history](docs/09_audit_summary.md).

## Problem and approach

DUR rules are distributed across multiple tables. Repeated ingredient pairs, combination ingredients and formulation-specific conditions make it difficult to explore relationships while retaining the original regulatory context.

DUR Risk Map addresses this by building an undirected, ingredient-code-keyed graph from co-administration contraindication (AC) records, enriching nodes with six additional DUR categories and retaining a separate index of individual source rules.

## Features

- Explore ingredient-level and global networks with interactive filters.
- Search by Korean or English ingredient name, recorded alias or DUR code.
- Compare two graph ingredients and inspect the original AC records and their separate overlay listings.
- Search original rule text across the seven included DUR categories.
- Export source evidence with record identifiers, original fields and file-level provenance.

![Historical ego-network prototype](docs/screenshots/01_home_rifampicin.png)

*Earlier prototype screenshot; the current four-tab interface and counts are not shown here. The hosted deployment revision has not been independently verified.*

## Architecture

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

| Engineering decision | Purpose |
| --- | --- |
| Strict record parsing and exact-snapshot quarantine | Prevent silent record loss; reject unexpected structural errors |
| Code-keyed graph identity and invariants | Preserve unique nodes, unordered edges and source-row counts |
| Separate evidence index | Retain original direction, conditions, rule identifiers and provenance |
| Shared headless pipeline | Keep graph analysis and application data consistent |
| Pinned reference environment and automated CI | Validate application behavior and reproduce research outputs |

The core implementation lives in [`src/`](src/), with [`app.py`](app.py) as the Streamlit entry point. See [design decisions](docs/03_design_decisions.md) for modeling details.

## Data scope

The graph uses AC (co-administration contraindications). Node overlays use BC (age), CC (pregnancy), DC (dose), EC (duration), FC (elderly) and GC (therapeutic duplication). IC (excipient caution) is excluded because its applicability requires separate modeling.

Of 4,623 physical records across the eight bundled CSV files, 4,614 are structurally valid. Nine malformed records (one AC, eight CC) are quarantined; 19 valid IC records remain outside the application. Details: [source audit](docs/07_source_integrity_audit.md) and [data dictionary](docs/02_data_dictionary.md).

## Run locally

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

## Reproduce the analysis

```bash
python -m unittest discover -s tests -v
python src/audit_source.py --report-only --legacy-probe
python -m src.revalidate_findings --output-dir analysis_output
```

The research command generates six CSV tables and a JSON report. The [analysis notebook](notebooks/03_revalidated_findings.ipynb) uses the same pipeline. CI checks dependencies, compilation, regression tests, application interactions and identical research outputs under two Python hash seeds. Published artifacts include runtime versions, Git revision and SHA-256 checksums. The environment is version-constrained, not a portable hash-verified lock.

## Limitations

- A missing edge or listing does not establish medication safety. The graph does not evaluate patient-specific applicability, dose, route, formulation or timing; no clinical validation or risk-scoring claim is made.
- The data are a fixed snapshot. Nine source records remain unresolved and IC is not integrated. The report-only audit is diagnostic, not a certification of source completeness.
- External deployment revision, publisher provenance and redistribution terms remain unverified. No license is inferred from repository visibility.

[Engineering audit](docs/09_audit_summary.md) · [Historical artifacts](data/processed/README.md) · [CI workflow](.github/workflows/source-audit.yml)
