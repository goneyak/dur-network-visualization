# Source integrity audit — 2026-03-12 snapshot

Status: diagnostic baseline and runtime ingestion fix, not clinical validation.
The original CSVs and historical processed artifacts remain unchanged.

## Findings

A read-only physical-record inspection of all eight source files found 4,623
nonblank data lines. The snapshot uses one record per physical line for the
valid records inspected. The strict Python CI audit confirmed nine malformed rows: eight CC rows (serials 2052, 2180, 2999, 2997, 3000, 3001, 3006, 2950) and one AC row. AC contains one unclosed opening quote at physical
line 428, candidate DUR serial 1492 (Domperidone / Ketoconazole). A quote-aware
stream parser can swallow subsequent records. Do not infer or silently repair
the malformed record without checking the authoritative source.

| Category | Physical records | Structurally valid |
| --- | ---: | ---: |
| AC | 1742 | 1741 |
| BC | 227 | 227 |
| CC | 1407 | 1399 |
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

1. Obtain or confirm the nine malformed rules with the publisher.
2. Implemented: strict per-line validation; quarantine only the known malformed
   row in the byte-identical AC snapshot, fail closed on unexpected errors, and
   visibly report incomplete data in the app. Verify via PR CI.
3. Preserve rule identifiers, direction, formulation, status, dates and raw
   reason text; canonicalize graph identity by codes, not display labels.
4. Rebuild and compare graph and notebook artifacts; verify edge/node degree
   invariants and test the application before changing the deployment.

## Runtime ingestion fix

`src/dur_loader.py` validates each physical line independently. Permitted quarantines are the nine known malformed records, restricted to the exact AC and CC Git blobs in the loader allowlist. All other structural errors stop the app. The graph consumes 1,741 valid AC records; the missing AC record and eight CC records are not imputed. The CC overlay is incomplete, and no absence of a flag should be taken as a clinical safety finding. The application shows a persistent incomplete-data warning and
quarantine details. Source fingerprints are included in cache inputs.

The regression suite covers the real snapshot, all eight source datasets,
unknown malformed records, source text preservation, and modified snapshot
rejection. CI also smoke-tests the Streamlit app. Historical graph statistics
and notebooks remain out of scope until separately reconciled.

## Strict-parser verification

The initial independent scanner undercounted CC errors. CI run 48038263501 confirmed 4,623 physical records, 4,614 structurally valid records and nine invalid records. The existing pandas 2.3.3 loader returned 1,254 AC rows and 1,395 CC rows. Its actual AC count was therefore 487 fewer than strict valid rows, not the earlier illustrative 426-row whole-stream parse. The counts alone do not certify correctness of the legacy records.
