"""Strict reader for the line-framed 20260312 DUR snapshot.

Known malformed record is quarantined only for the byte-identical source
snapshot. Unexpected errors stop the pipeline. Never guess clinical text.
"""
import csv
import hashlib
from pathlib import Path

import pandas as pd

KNOWN_AC_BLOB = "aa71725b087d8b6f3bcb6369c3e6d526d1e282f9"
KNOWN_AC_FILENAME = "OpenData_PotOpenDurIngr_AC20260312.csv"


def git_blob_sha(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode("ascii") + b"\0" + data).hexdigest()


def read_snapshot(path):
    """Return (dataframe, quarantined rows); no missing row is silently ignored."""
    path = Path(path)
    data = path.read_bytes()
    known_snapshot = path.name == KNOWN_AC_FILENAME and git_blob_sha(data) == KNOWN_AC_BLOB
    lines = data.decode("utf-8-sig").splitlines()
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

    rows, quarantined = [], []
    for number, line in enumerate(lines[1:], 2):
        if not line.strip():
            continue
        try:
            row = next(csv.reader([line], strict=True))
            if len(row) != len(header):
                raise ValueError(f"expected {len(header)} fields, got {len(row)}")
        except (csv.Error, ValueError) as exc:
            if (known_snapshot and number == 428 and line.startswith("1492,")
                    and isinstance(exc, csv.Error)):
                quarantined.append({"file": path.name, "line": number, "serial": "1492",
                                    "error": str(exc)})
                continue
            raise ValueError(f"{path.name}: invalid record at line {number}: {exc}") from exc
        rows.append([row[i] for i in keep])

    frame = pd.DataFrame(rows, columns=columns)
    if frame.empty:
        raise ValueError(f"{path.name}: no valid records")
    # Keep the source reason byte-for-byte at the field level; normalization
    # is a separate downstream operation. Other columns use legacy placeholders.
    for column in frame.columns:
        if column != "금기내용":
            frame[column] = frame[column].map(lambda value: value.strip() or "-")
    return frame, quarantined
