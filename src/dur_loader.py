"""Strict reader for the line-framed 20260312 DUR snapshot.

Known malformed records are quarantined only for byte-identical source
snapshots. Unexpected errors stop the pipeline. Never guess clinical text.
"""
import csv
import hashlib
import json
from pathlib import Path

import pandas as pd

# Only independently verified, exact snapshot defects are allowed.
KNOWN_DEFECTS = {
    "OpenData_PotOpenDurIngr_AC20260312.csv": (
        "aa71725b087d8b6f3bcb6369c3e6d526d1e282f9", {428: "1492"}),
    "OpenData_PotOpenDurIngr_CC20260312.csv": (
        "11fda0436393cb523964bf039c154f490dd682a7",
        {260: "2052", 316: "2180", 539: "2999", 557: "2997",
         567: "3000", 613: "3001", 616: "3006", 706: "2950"}),
}


def git_blob_sha(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode("ascii") + b"\0" + data).hexdigest()


def read_snapshot(path):
    """Return (dataframe, quarantined rows); no missing row is silently ignored."""
    path = Path(path)
    data = path.read_bytes()
    blob_sha = git_blob_sha(data)
    known = KNOWN_DEFECTS.get(path.name)
    allowed = known[1] if known and blob_sha == known[0] else {}
    lines = data.decode("utf-8-sig").split("\n")
    if not lines:
        raise ValueError(f"{path.name}: empty source")
    header = next(csv.reader([lines[0]], strict=True))
    header = [name.strip() for name in header]
    keep = [i for i, name in enumerate(header) if name and not name.startswith("Unnamed")]
    columns = [header[i] for i in keep]
    if len(set(columns)) != len(columns):
        raise ValueError(f"{path.name}: duplicate column names")
    if not {"DUR일련번호", "DUR성분코드", "DUR유형", "상태"}.issubset(columns):
        raise ValueError(f"{path.name}: missing required source columns")

    rows, quarantined, provenance = [], [], []
    for number, line in enumerate(lines[1:], 2):
        if not line.strip():
            continue
        try:
            row = next(csv.reader([line], strict=True))
            if len(row) != len(header):
                raise ValueError(f"expected {len(header)} fields, got {len(row)}")
        except (csv.Error, ValueError) as exc:
            serial = allowed.get(number)
            if serial and line.startswith(serial + ",") and isinstance(exc, csv.Error):
                quarantined.append({"file": path.name, "line": number, "serial": serial,
                                    "candidate_code": line.split(",", 4)[3],
                                    "error": str(exc)})
                continue
            raise ValueError(f"{path.name}: invalid record at line {number}: {exc}") from exc
        rows.append([row[i] for i in keep])
        provenance.append((number, json.dumps(dict(zip(columns, rows[-1])), ensure_ascii=False)))

    frame = pd.DataFrame(rows, columns=columns)
    if frame.empty:
        raise ValueError(f"{path.name}: no valid records")
    # Keep the source reason byte-for-byte at the field level; normalization
    # is a separate downstream operation. Other columns use legacy placeholders.
    for column in frame.columns:
        if column != "금기내용":
            frame[column] = frame[column].map(lambda value: value.strip() or "-")
    frame['_source_file'] = path.name
    frame['_source_line'] = [item[0] for item in provenance]
    frame['_source_blob_sha'] = blob_sha
    frame['_source_fields_json'] = [item[1] for item in provenance]
    return frame, quarantined
