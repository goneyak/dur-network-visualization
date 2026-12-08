"""Read-only audit of the one-record-per-physical-line DUR snapshot.

No repaired rows are inferred. Invalid rows are reported and excluded from
diagnostic counts, never silently accepted as clinical source data.
"""
import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATEGORIES = ("AC", "BC", "CC", "DC", "EC", "FC", "GC", "IC")
MISSING = {"", "-"}


def parse_line(line):
    return next(csv.reader([line], strict=True))


def audit_file(path, category):
    records, errors = [], []
    physical_records = 0
    with path.open(encoding="utf-8-sig", newline="") as stream:
        header = parse_line(next(stream))
        required = {"DUR일련번호", "DUR성분코드", "상태", "DUR유형"}
        if category == "AC":
            required |= {"병용금기DUR성분코드", "DUR성분명영문", "DUR성분명",
                         "병용금기DUR성분영문명", "병용금기DUR성분명",
                         "단일복합구분코드", "병용금기단일복합구분코드"}
        if not required.issubset(header):
            raise ValueError(f"{path.name}: missing columns {sorted(required - set(header))}")
        for number, line in enumerate(stream, 2):
            if not line.strip():
                continue
            physical_records += 1
            try:
                row = parse_line(line)
                if len(row) != len(header):
                    raise ValueError(f"expected {len(header)} fields, got {len(row)}")
            except (csv.Error, ValueError) as exc:
                errors.append({"line": number, "candidate_serial": line.split(",", 1)[0],
                               "error": str(exc)})
                continue
            records.append(dict(zip(header, row)))
    ids = Counter(r["DUR일련번호"] for r in records)
    result = {"category": category, "physical_records": physical_records,
              "valid_records": len(records), "invalid_records": len(errors),
              "errors": errors, "columns": len(header),
              "status": dict(Counter(r["상태"] for r in records)),
              "rule_type": dict(Counter(r["DUR유형"] for r in records)),
              "missing_code": sum(r["DUR성분코드"].strip() in MISSING for r in records),
              "duplicate_serial_rows": sum(n - 1 for n in ids.values())}
    if category == "AC":
        result.update(audit_pairs(records))
    return result


def audit_pairs(records):
    pairs = Counter()
    directions, variants, names, labels = (defaultdict(set) for _ in range(4))
    missing, self_loops, combination = 0, 0, 0
    for r in records:
        a, b = r["DUR성분코드"].strip(), r["병용금기DUR성분코드"].strip()
        if a in MISSING or b in MISSING:
            missing += 1
            continue
        if a == b:
            self_loops += 1
            continue
        combination += "복합" in (r["단일복합구분코드"], r["병용금기단일복합구분코드"])
        left = (a, r["DUR성분명영문"].strip(), r["DUR성분명"].strip())
        right = (b, r["병용금기DUR성분영문명"].strip(), r["병용금기DUR성분명"].strip())
        pair = tuple(sorted((a, b)))
        pairs[pair] += 1
        directions[pair].add((a, b))
        variants[pair].add(tuple(sorted((left, right))))
        for code, english, korean in (left, right):
            names[code].add((english, korean))
            labels[english if english not in MISSING else korean].add(code)
    return {"missing_pair_code": missing, "self_loops": self_loops,
            "combination_records": combination, "unique_pairs": len(pairs),
            "unique_nodes": len(names),
            "repeated_pairs": sum(n > 1 for n in pairs.values()),
            "bidirectional_pairs": sum(len(v) > 1 for v in directions.values()),
            "pair_label_variant_groups": sum(len(v) > 1 for v in variants.values()),
            "multi_label_codes": sum(len(v) > 1 for v in names.values()),
            "ambiguous_display_labels": sum(len(v) > 1 for v in labels.values())}


def legacy_probe(path):
    """Run the app's existing pandas parsing options for comparison only."""
    try:
        import pandas as pd
        frame = pd.read_csv(path, encoding="utf-8-sig", engine="python", on_bad_lines="skip")
        return {"pandas_version": pd.__version__, "parsed_records": len(frame)}
    except Exception as exc:
        return {"error": f"{type(exc).__name__}: {exc}"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw-dir", type=Path, default=ROOT / "data" / "raw")
    parser.add_argument("--snapshot", default="20260312")
    parser.add_argument("--report-only", action="store_true",
                        help="Exit zero for known source defects; does not certify data.")
    parser.add_argument("--legacy-probe", action="store_true")
    args = parser.parse_args()
    report = []
    for category in CATEGORIES:
        path = args.raw_dir / f"OpenData_PotOpenDurIngr_{category}{args.snapshot}.csv"
        result = audit_file(path, category)
        if args.legacy_probe:
            result["legacy_parser"] = legacy_probe(path)
        report.append(result)
    invalid = sum(r["invalid_records"] for r in report)
    print(json.dumps({"snapshot": args.snapshot, "invalid_records": invalid,
                      "datasets": report}, ensure_ascii=False, indent=2))
    return int(bool(invalid) and not args.report_only)


if __name__ == "__main__":
    raise SystemExit(main())
