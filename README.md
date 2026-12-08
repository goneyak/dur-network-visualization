# DUR Risk Map

**Live app:** https://dur-network-visualization-uwk4hnvx6ejtpdatrthux7.streamlit.app

An interactive ego-network explorer built from public Korean DUR contraindication data.

## Overview

DUR Risk Map is a prototype that transforms public ingredient-level DUR (Drug Utilization Review) data into an interactive graph structure.

Instead of reading raw contraindication tables row by row, users can:

- select an ingredient
- inspect its directly contraindicated neighbors
- review contraindication reasons
- identify whether connected drugs are flagged for vulnerable populations such as pregnancy, elderly use, or age-related contraindications

The current prototype focuses on **ingredient-level ego-network exploration** rather than full-network clinical decision support.

## Why this project?

Public DUR data is highly valuable, but it is not immediately graph-ready.

In particular:

- the raw AC contraindication file is **not** a one-row-per-pair table
- repeated ingredient pairs appear across multiple rows
- the same pair may differ by direction pattern, detailed rule record, or update history
- vulnerable-population information is distributed across separate DUR files

This project addresses that by constructing:

- a canonical pair-based contraindication edge table
- a node table with overlay metadata
- an interactive ego-network view for selected ingredients

## Current Features

- interactive drug selection
- ego-network visualization centered on a selected ingredient
- full-network overview tab
- node coloring by DUR overlay category
- node sizing by network degree
- node border thickness by number of listed DUR categories (1 flag → gray, 2 → orange, 3+ → crimson)
- edge thickness by source record count (not evidence strength or clinical severity)
- global network min-degree slider to reduce clutter
- graph legend explaining node size, color, border, and edge thickness semantics
- selected drug detail panel including:
  - pregnancy / elderly / age / therapeutic-group overlays
  - dose caution
  - duration caution
- directly connected contraindicated drug table
- literal contraindication reason preview and individual source-record evidence tables with CSV export
- top hub summary table
- sidebar filters for:
  - pregnancy contraindication
  - elderly caution
  - age-related contraindication
  - therapeutic group overlap
  - top N neighbors

## Screenshots

### Main app view
![Main app view](docs/screenshots/01_home_rifampicin.png)

### Interactive hover
![Interactive hover](docs/screenshots/02_interactive_hover.png)

### Neighbor table
![Neighbor table](docs/screenshots/03_neighbors_table.png)

## Data Sources

The current version uses the following public Korean DUR ingredient-level datasets:

- `OpenData_PotOpenDurIngr_AC20260312.csv` — contraindicated combinations
- `OpenData_PotOpenDurIngr_BC20260312.csv` — age-related contraindications
- `OpenData_PotOpenDurIngr_CC20260312.csv` — pregnancy contraindications
- `OpenData_PotOpenDurIngr_FC20260312.csv` — elderly cautions
- `OpenData_PotOpenDurIngr_GC20260312.csv` — therapeutic group overlap
- `OpenData_PotOpenDurIngr_DC20260312.csv` — dose caution
- `OpenData_PotOpenDurIngr_EC20260312.csv` — duration caution

## Method

### 1. Edge construction
The raw AC contraindication dataset is transformed into a canonical pair-based edge table.

- ingredient identity is defined by ingredient code
- display labels use English ingredient names, with Korean fallback when needed
- A-B and B-A are treated as the same undirected edge
- repeated raw rows are aggregated at the canonical pair level
- contraindication reasons are handled in three levels:
  - `reason_raw`: untouched source text
  - `reason_clean`: original nonempty text without separator rewriting
  - `reason_short`: literal truncated preview, not a clinical summary
- raw row count is preserved as metadata

### 2. Node construction
A node table is created from all unique source and target ingredients appearing in the edge table.

Each node includes:

- ingredient code
- English label
- Korean label
- degree (number of directly connected contraindicated ingredients)

### 3. Overlay metadata
Additional DUR datasets are merged into the node table:

- BC → age-related contraindication
- CC → pregnancy contraindication
- FC → elderly caution
- GC → therapeutic group overlap
- DC → dose caution
- EC → duration caution

These overlays enrich interpretation of nodes and selected-drug detail panels.

### 4. Graph representation
A NetworkX graph is built from the edge and node tables.

- nodes store degree and overlay attributes
- edges store aggregated contraindication reason and raw row count

### 5. App interface
A Streamlit prototype provides:

- drug selector
- summary cards
- interactive Plotly ego-network
- directly connected contraindicated drug table
- expandable tables for cleaned reasons, optional raw reasons, and top hubs

## Example Interpretation

A high-degree ingredient such as **Rifampicin** appears as a network hub because it is directly contraindicated with many other ingredients.

This does **not** mean it is the single most clinically dangerous drug overall.  
Rather, it indicates that under the current public DUR rules, it has many direct contraindication connections in the graph.

## Limitations

- This is a graph exploration tool, not a real-world prescribing decision support system.
- Degree reflects network connectivity, not absolute clinical risk.
- The current prototype focuses on ego-network visualization rather than full-network exploration.
- Nine malformed records (one AC and eight CC) are quarantined from the 2026-03-12 snapshot. Absence of a listing is not evidence of safety.
- Node overlays are category listings, not patient-level determinations; individual rules retain their formulation, route, grade, dates and other conditions.
- Source fields and physical row locations are preserved for review; no clinical interpretation is generated by an LLM.
- IC (첨가제주의, excipient caution) is not yet integrated.

## Project Structure

```text
dur-network-visualization/
├── app.py
├── data/
│   ├── raw/
│   │   ├── OpenData_PotOpenDurIngr_AC20260312.csv
│   │   ├── OpenData_PotOpenDurIngr_BC20260312.csv
│   │   ├── OpenData_PotOpenDurIngr_CC20260312.csv
│   │   ├── OpenData_PotOpenDurIngr_DC20260312.csv
│   │   ├── OpenData_PotOpenDurIngr_EC20260312.csv
│   │   ├── OpenData_PotOpenDurIngr_FC20260312.csv
│   │   ├── OpenData_PotOpenDurIngr_GC20260312.csv
│   │   └── OpenData_PotOpenDurIngr_IC20260312.csv
│   └── processed/
├── notebooks/
├── docs/
│   ├── 05_dev_log.md
│   └── screenshots/
│       ├── 01_home_rifampicin.png
│       ├── 02_interactive_hover.png
│       └── 03_neighbors_table.png
├── requirements.txt
└── README.md

```

## Installation

Create and activate a virtual environment:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
```

Install the reference Linux dependencies (Python 3.12.16, as recorded in `.python-version`):

```bash
python -m pip install -r requirements.txt -c constraints-ci.txt
python -m pip check
```

On other platforms the direct requirements are pinned, but the Linux reference constraints may require adaptation.

## Run the App

```bash
streamlit run app.py
```

Then open the local Streamlit URL shown in the terminal.

## Future Work

- add IC and other remaining DUR categories
- improve formatting of long contraindication reasons
- verify deployed app after code changes

## Author Notes

This project was built to explore how public Korean DUR rule tables can be reframed as an interactive graph structure for more intuitive medication safety exploration.
## Evidence traceability

The selected ingredient and connected-pair evidence views expose individual original records, including DUR serial number, source file, physical line, Git blob SHA, rule type, original direction, grade, formulation, reason, and other source fields. The canonical undirected edge is a navigation index, not a statement that every source rule applies to all formulations. The evidence table covers the seven loaded categories (AC, BC, CC, DC, EC, FC, GC); IC is not loaded into the app. See [source audit](docs/07_source_integrity_audit.md).

## Application architecture

The Streamlit entrypoint is intentionally limited to UI orchestration and caching.

| Module | Responsibility |
| --- | --- |
| `app.py` | Streamlit entrypoint, interactions, and cache boundaries |
| `src/dur_loader.py` | Strict CSV ingestion, quarantine and physical provenance |
| `src/graph_identity.py` | Code-based edge and node identity and graph invariants |
| `src/evidence.py` | Individual source-rule evidence indexing and projections |
| `src/pipeline.py` | Source loading, overlays, graph assembly; independent of Streamlit |
| `src/presentation.py` | Plotly figures, shared filtering and table projections; independent of Streamlit |
| `src/ui_components.py` | Streamlit presentation helpers |

Run regression and headless integration tests from the repository root:

```bash
python -m unittest discover -s tests -v
```

The refactor retains the validated graph counts and incomplete-data warning. It does not repair the nine quarantined source records or recompute historical notebook outputs.

## Revalidated research outputs

The pre-audit processed CSVs and `notebooks/02_analysis_findings.ipynb` are historical artifacts, not current research results. Run:

```bash
python -m src.revalidate_findings --output-dir analysis_output
```

The command regenerates edge, node, centrality, community, GC/AC overlap and source evidence tables plus a JSON report containing source fingerprints, package versions, quarantines and historical topology comparison. CI publishes these artifacts on pull requests and main-branch pushes. Use [03_revalidated_findings.ipynb](notebooks/03_revalidated_findings.ipynb) for the six revised analyses. Degree, centrality, source-row frequency and shared GC-class membership describe the dataset; none measures clinical risk or evidence strength. The original CSVs are not overwritten.

## Search and comparison

- Search the AC graph by Korean/English ingredient name, recorded aliases, or DUR ingredient code (literal Unicode-normalized matching).
- Compare two graph ingredients and inspect the exact AC source records plus their separate overlay listings. No recorded direct pair is not evidence of safety.
- Search original rule reasons across the seven loaded categories, with optional category filter and CSV export.
- Export the visible neighbor summary as CSV.

IC (excipient caution) has 19 structurally valid records, but its excipient-to-product mapping and formulation applicability are distinct from AC graph edges. It remains excluded pending separate modeling. The nine malformed AC/CC records remain quarantined. No new clinical inference or risk score is introduced.

## Reproducibility and CI

Reference runtime: CPython 3.12.16, Streamlit 1.68.0, pandas 3.1.2, NetworkX 3.7 and Plotly 7.2.0, selected from successful PR #6 CI run [48042765766](https://github.com/goneyak/dur-network-visualization/actions/runs/48042765766). Direct dependencies are pinned in `requirements.txt`; `constraints-ci.txt` records the observed Linux transitive dependency versions. This is a version-constrained environment, not a hash-verified universal dependency lock.

The workflow runs on PRs, main-branch pushes and manual dispatch. It checks dependency consistency, compilation, unit/integration tests, Streamlit interactions, source integrity and two independent analysis rebuilds under different Python hash seeds. The resulting artifacts include the Git revision, runtime package list and SHA-256 checksums. Artifacts are retained for 30 days; the source and generation code remain in Git.

To verify a downloaded artifact on Linux:

```bash
sha256sum -c SHA256SUMS
```

CI verifies the app in its reference environment; it does not deploy or attest the externally hosted Streamlit instance. The nine known malformed records are quarantined, and IC remains out of scope. Passing CI does not establish clinical validity or dataset completeness.
