"""Record-level evidence lookup; graph edges are only navigation keys."""
import json

import pandas as pd


META = ("_source_file", "_source_line", "_source_blob_sha", "_source_fields_json")
DISPLAY_FIELDS = ("DUR일련번호", "DUR유형", "DUR성분코드", "DUR성분명영문",
                  "병용금기DUR성분코드", "병용금기DUR성분영문명", "제형", "연령기준",
                  "등급", "1일최대용량", "최대투여기간", "금기내용", "비고", "고시일자",
                  "상태", "단일복합구분코드", "복합제", "관계성분", "병용금기단일복합구분코드",
                  "병용금기복합제", "병용금기관계성분", "효능군", "계열명")


def build_evidence_index(frames_by_category):
    chunks = []
    for category, frame in frames_by_category.items():
        columns = ["DUR성분코드", *META]
        if category == "AC":
            columns.append("병용금기DUR성분코드")
        chunk = frame[columns].copy()
        chunk.insert(0, "category", category)
        if category != "AC":
            chunk["병용금기DUR성분코드"] = ""
        chunks.append(chunk)
    evidence = pd.concat(chunks, ignore_index=True)
    if evidence.duplicated(["_source_file", "_source_blob_sha", "_source_line"]).any():
        raise ValueError("Duplicate physical source record")
    return evidence


def pair_evidence(index, a, b):
    ac = index[index["category"] == "AC"]
    primary, paired = ac["DUR성분코드"], ac["병용금기DUR성분코드"]
    return ac[((primary == a) & (paired == b)) | ((primary == b) & (paired == a))]


def ingredient_evidence(index, code):
    return index[(index["category"] != "AC") & (index["DUR성분코드"] == code)]


def evidence_display(records):
    """Display each source record without aggregating grades, routes or reasons."""
    rows = []
    for record in records.to_dict("records"):
        original = json.loads(record["_source_fields_json"])
        rows.append({"Category": record["category"],
                     "Source file": record["_source_file"],
                     "Source line": record["_source_line"],
                     "Source Git blob": record["_source_blob_sha"],
                     **original})
    if not rows:
        return pd.DataFrame()
    table = pd.DataFrame(rows)
    preferred = ["Category", "Source file", "Source line", "Source Git blob", *DISPLAY_FIELDS]
    ordered = [col for col in preferred if col in table]
    return table[ordered + [col for col in table if col not in ordered]]


def flag_label(value):
    return "Listed" if bool(value) else "Not found in snapshot"


def reason_preview(value, max_len=100):
    """A literal character-limited preview, not a clinical interpretation."""
    if pd.isna(value):
        return "-"
    text = str(value)
    if not text.strip():
        return "-"
    return text if len(text) <= max_len else text[:max_len] + "…"
