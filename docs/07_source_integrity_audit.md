# Source integrity audit — 2026-03-12 snapshot

Status: diagnostic baseline, not clinical validation. The original CSVs and
Streamlit application are unchanged by this audit.

## Findings

A read-only physical-record inspection of all eight source files found 4,619
nonblank data lines. The snapshot uses one record per physical line for the
valid records inspected. AC contains one unclosed opening quote at physical
line 428, candidate DUR serial 1492 (Domperidone / Ketoconazole). A quote-aware
stream parser can swallow subsequent records. Do not infer or silently repair
the malformed record without checking the authoritative source.

| Category | Physical records | Structurally valid |
| --- | ---: | ---: |
| AC | 1742 | 1741 |
| BC | 227 | 227 |
| CC | 1403 | 1403 |
| DC | 651 | 651 |
| EC | 95 | 95 |
| FC | 107 | 107 |
| GC | 375 | 375 |
| IC | 19 | 19 |

AC diagnostic counts, excluding the malformed row: 1,228 distinct unordered
code pairs, 459 distinct codes, 125 repeated pairs, 33 bidirectional pairs,
699 records marked combination at either endpoint, zero missing endpoint
codes, zero self loops, zero label conflicts within a code, and zero ambiguous
display labels. These counts measure structure, not clinical validity or risk.

The checked-in processed edge and node CSVs contain 844 edges and 386 nodes,
respectively. Their provenance and generation settings have not yet been
reconciled with the raw snapshot. Do not publish new graph statistics or
overwrite these historical artifacts until the runtime loader and graph
construction are independently validated.

The raw IC file identifies its rule type as 첨가제주의 (excipient caution),
not interaction contraindication.

## Reproduce

From the repository root:

```bash
python -m unittest discover -s tests -v
python src/audit_source.py --report-only
python src/audit_source.py --report-only --legacy-probe
```

The optional legacy probe requires pandas and reports the number of records
returned by the original app's parsing options. Without --report-only, the
audit exits nonzero on structurally invalid records; report-only does not
certify source quality. The audit deliberately checks physical lines rather
than trying to recover quoted multiline fields. Future snapshots supporting
multiline records require a different framing contract.

## Next steps

1. Obtain or confirm the original rule for serial 1492 with the publisher.
2. Replace silent skipping with explicit validation and a documented
   quarantine/recovery policy; expose incomplete-data status in the app.
3. Preserve rule identifiers, direction, formulation, status, dates and raw
   reason text; canonicalize graph identity by codes, not display labels.
4. Rebuild and compare graph and notebook artifacts; verify edge/node degree
   invariants and test the application before changing the deployment.
