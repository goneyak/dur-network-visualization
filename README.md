# DUR Risk Map

[![DUR source audit](https://github.com/goneyak/dur-network-visualization/actions/workflows/source-audit.yml/badge.svg?branch=main)](https://github.com/goneyak/dur-network-visualization/actions/workflows/source-audit.yml)

An evidence-traceable network explorer for Korean Drug Utilization Review (DUR) ingredient-level rules. Built with Python, pandas, NetworkX, Plotly and Streamlit.

**Research prototype · 2026-03-12 source snapshot · Not clinical decision support.** An absent edge or listing does not establish medication safety.

[Hosted demo](https://dur-network-visualization-uwk4hnvx6ejtpdatrthux7.streamlit.app) (deployed revision not independently verified) · [Validated findings](docs/08_revalidated_results.md) · [Source audit](docs/07_source_integrity_audit.md)

## What it does

DUR rules are distributed across multiple CSV files, often with repeated ingredient pairs, combination ingredients and formulation-specific conditions. The project converts accepted AC records into an undirected, code-keyed graph while retaining individual original rules for inspection.

- **Ego and global networks:** inspect connectivity, direct listed neighbors and category overlays.
- **Ingredient search:** Korean/English names, recorded aliases and DUR codes.
- **Pair comparison:** inspect accepted original AC records for two selected graph ingredients and their separate overlay records.
- **Source reason search:** literal keyword lookup in original rule text across the seven loaded categories.
- **Evidence export:** download individual records with serial number, filename, physical line, source blob SHA and original fields.

Graph topology, source-row counts and overlay counts are descriptive, not clinical risk scores or evidence grades. The application does not generate clinical interpretations using an LLM.

## Verified results

The strict audit identified 4,623 physical records in eight raw CSVs, including nine malformed records. The application uses seven categories and indexes 4,595 accepted records; 19 valid IC records are excluded from the app.

| Metric | Historical output | Revalidated output |
| --- | ---: | ---: |
| Ingredient-code nodes | 386 | **459** |
| Unique undirected AC edges | 844 | **1,228** |
| Pregnancy-category listings | 304 | 358 |
| Elderly-category listings | 43 | 52 |
| Three population-category listings | 11 | 12 |
| Louvain communities | 31 | 34 |
| AC pairs sharing a GC class | 38 | 45 |
| Dose-category listings | 90 | 103 |
| Dose-listed ingredients in top 20 by degree | 6 | 6 |

All 844 historical edge keys and 386 historical node codes occur in the regenerated topology. The current graph adds 384 edges and 73 codes. Historical metrics above are reported in the original analysis, not independently certified as clinical findings.

The largest degree in the revalidated graph is Rifampicin (52); Domperidone and SelegilineHydrochloride each have degree 51. The graph has 21 connected components. Its unweighted Louvain partition (seed 42) has 34 communities and modularity about 0.611.

See the [revalidated findings report](docs/08_revalidated_results.md) for definitions, scope, and reproducibility evidence.

## Architecture

```mermaid
flowchart TD
    A["Raw DUR CSV snapshot"] --> B["Strict loader: validate, fingerprint, preserve fields"]
    B --> Q["Known malformed records: quarantine + warning"]
    B --> C["Accepted AC records"]
    B --> D["Accepted category overlays"]
    B --> E["Source-record evidence index"]
    C --> F["Canonical unordered code pairs"]
    F --> G["One node per ingredient code"]
    D --> G
    F --> H["NetworkX graph + invariants"]
    G --> H
    H --> I["Plotly figures and summary tables"]
    E --> J["Evidence lookup and literal search"]
    I --> K["Streamlit application"]
    J --> K
    Q --> K
    H --> L["Reproducible research analysis"]
    E --> L
```

| Component | Responsibility |
| --- | --- |
| `src/dur_loader.py` | Strict physical-record parsing, exact-snapshot quarantine and source provenance |
| `src/graph_identity.py` | Code-keyed pairs, label aliases, row conservation and graph invariants |
| `src/evidence.py` | Individual source-rule indexing and projections |
| `src/pipeline.py` | Headless ingestion, overlays and graph assembly |
| `src/presentation.py` | Figures, shared filtering and table projections |
| `src/search.py` | Literal multilingual search and pair evidence comparison |
| `src/ui_components.py`, `app.py` | Streamlit view helpers, interactions and cache boundaries |
| `src/revalidate_findings.py` | Regeneration, six descriptive analyses and historical topology comparison |

## Data scope

| Category | Meaning | Physical | Accepted | App |
| --- | --- | ---: | ---: | --- |
| AC | Co-administration contraindications | 1,742 | 1,741 | Graph edges |
| BC | Age-specific contraindications | 227 | 227 | Overlay |
| CC | Pregnancy contraindications | 1,407 | 1,399 | Overlay |
| DC | Dose caution | 651 | 651 | Overlay |
| EC | Duration caution | 95 | 95 | Overlay |
| FC | Elderly caution | 107 | 107 | Overlay |
| GC | Therapeutic duplication | 375 | 375 | Overlay |
| IC | Excipient caution | 19 | 19 | Excluded |
| Total | | 4,623 | 4,614 | 4,595 records |

The bundled files use the `OpenData_PotOpenDurIngr_{category}20260312.csv` naming convention. See [data dictionary](docs/02_data_dictionary.md) and [source audit](docs/07_source_integrity_audit.md). The original publisher URL and redistribution terms have not been independently verified during this audit. A public repository does not itself establish a license for the code or bundled data.

## Quick start

Reference environment: CPython 3.12.16 on Linux; Streamlit 1.68.0, pandas 3.1.2, NetworkX 3.7, Plotly 7.2.0.

```bash
git clone https://github.com/goneyak/dur-network-visualization.git
cd dur-network-visualization
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt -c constraints-ci.txt
python -m pip check
python -m streamlit run app.py
```

Other operating systems may require adapted dependency constraints.

## Reproduce and verify

```bash
python -m unittest discover -s tests -v
python src/audit_source.py --report-only --legacy-probe
python -m src.revalidate_findings --output-dir analysis_output
```

The report-only audit does not certify the source. The default audit without that option intentionally fails on malformed records. The research command produces six CSV tables and a JSON report with source fingerprints, package versions and quarantine details. The [current notebook](notebooks/03_revalidated_findings.ipynb) calls the same research module; Jupyter is optional and is not part of the app requirements.

[CI](.github/workflows/source-audit.yml) runs on pull requests and main pushes, with compilation, dependency checks, regression and app interaction tests, source audits, and independent research builds under two Python hash seeds. Artifacts include Git revision, runtime versions and SHA-256 checksums. The validated reference environment is version-constrained, not a portable hash-verified lock.

Historical processed files remain for comparison only; the former notebooks and obsolete helper scripts are retired, with originals recoverable from Git history. See [historical artifact notice](data/processed/README.md).

## Screenshots (historical prototype)

These images predate the audit and do not represent the current four-tab interface or validated counts.

![Historical ego-network view](docs/screenshots/01_home_rifampicin.png)

[Historical hover view](docs/screenshots/02_interactive_hover.png) · [Historical neighbor table](docs/screenshots/03_neighbors_table.png)

## Limitations and next steps

- Nine malformed records (one AC, eight CC) are quarantined, not repaired. Obtain authoritative records before clinical interpretation.
- IC is audited but not integrated; excipient-to-product and formulation applicability need a separate model.
- Ingredient-code graph relationships do not evaluate patient characteristics, formulation, dose, route, timing, or the clinical applicability of a rule.
- The dataset is a fixed snapshot, not a current prescribing database. No clinical validation, safety prediction, or risk-scoring claim is made.
- External deployment revision, publisher provenance and redistribution rights remain unverified. CI proves reference-environment execution, not deployment or clinical readiness.
- Fresh screenshots and measured rendering-performance improvements are optional future work.

## Project history

[Design decisions](docs/03_design_decisions.md) · [Historical completion summary](docs/06_project_complete.md) · [Audit and engineering change log](docs/09_audit_summary.md)
