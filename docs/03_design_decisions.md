# Engineering design decisions

| Decision | Rationale and boundary |
| --- | --- |
| Canonical unordered AC pair keyed by DUR codes | Preserve structural identity independently of names and original rule direction |
| One node per code; keep observed aliases | Avoid collisions and duplicate-node degree errors |
| Original source rows in a separate evidence index | Retain direction, formulation, grade, dates, status, conditions and reasons without treating aggregation as a clinical rule |
| Strict physical-line parsing for this snapshot | Avoid cascading parser loss; only exact known malformed records are quarantined, unexpected structural errors stop loading |
| Six category overlays (BC, CC, DC, EC, FC, GC) | Source listing indicators, not patient-specific contraindication conclusions |
| Do not decompose combination codes | Product-level and component-level inference require additional authoritative mapping |
| IC excluded from AC graph | Excipient applicability differs from ingredient-pair semantics |
| Literal source search and previews | Preserve source wording; no generated interpretation or automated risk score |
| Headless pipeline and pinned CI reference environment | Reproducible graph construction, tests and research outputs |
| Historical processed data unchanged | Compare code sets and retain audit provenance |

For analysis definitions see [revalidated results](08_revalidated_results.md). For source limitations see [source integrity audit](07_source_integrity_audit.md).
