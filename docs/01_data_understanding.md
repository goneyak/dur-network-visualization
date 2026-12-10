# Data understanding

## Source snapshot

The eight CSV files use the 2026-03-12 snapshot. The structural audit identifies 4,623 nonblank physical records and 4,614 accepted records across all eight files.

| Type | Meaning | Physical records | Valid records | Current role |
| --- | --- | ---: | ---: | --- |
| AC | Co-administration contraindication | 1,742 | 1,741 | Graph edges and evidence |
| BC | Age-specific contraindication | 227 | 227 | Node overlay and evidence |
| CC | Pregnancy contraindication | 1,407 | 1,399 | Node overlay and evidence |
| DC | Dose caution | 651 | 651 | Node overlay and evidence |
| EC | Treatment duration caution | 95 | 95 | Node overlay and evidence |
| FC | Elderly caution | 107 | 107 | Node overlay and evidence |
| GC | Therapeutic duplication caution | 375 | 375 | Node overlay, class overlap analysis and evidence |
| IC | Excipient caution | 19 | 19 | Structural audit only |

Nine known malformed records (one AC and eight CC) are quarantined. The application indexes 4,595 accepted records from seven categories. See the [source integrity audit](07_source_integrity_audit.md).

## Relationship modeling

AC records contain primary and paired DUR codes, ingredient names and rule descriptions. Multiple source records can describe the same pair, including opposite directions and formulation-specific conditions.

The graph canonicalizes the unordered code pair, while the separate evidence index preserves each original record. Combination codes are not decomposed into individual ingredients. Korean and English labels are retained as observed aliases.

## Listing overlays

BC, CC, DC, EC, FC and GC records are grouped by primary code and joined to AC nodes. Flags indicate the presence of accepted listings, not an assessment of their applicability. The original fields, including age limits, pregnancy grades, dose or duration text and GC class names, remain available in source evidence.

IC represents excipient-specific rules and requires a separate model. It is not treated as an ingredient-pair relationship.

## Provenance and quality

The loader validates physical records against the source header and retains original named fields, physical line numbers and source Git blob identifiers. Known quarantines apply only to the corresponding unchanged snapshot bytes. The pipeline checks file fingerprints and source-row conservation.

The graph is descriptive rather than a clinical risk model. Source-field definitions and derived columns are in the [data dictionary](02_data_dictionary.md).
