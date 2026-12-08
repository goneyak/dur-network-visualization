"""Streamlit-independent source loading, overlays and graph construction."""
from pathlib import Path
import hashlib

import networkx as nx
import pandas as pd

from src.dur_loader import read_snapshot
from src.evidence import build_evidence_index, reason_preview
from src.graph_identity import build_edge_table as aggregate_edges, build_node_table, validate_graph, clean_text

def unique_join(series):
    values = []
    for v in series:
        v = clean_text(v)
        if v != "-" and v not in values:
            values.append(v)
    return " / ".join(values) if values else "-"


def clean_reason_text(value):
    # No separator-based rewriting: conditions and exceptions stay intact.
    return "-" if pd.isna(value) or not str(value).strip() else str(value)


def pick_first_existing(df, candidates):
    for col in candidates:
        if col in df.columns:
            return col
    return None


def build_rule_summary(
    df,
    flag_name,
    rule_col_candidates,
    reason_col_candidates
):
    code_col = "DUR성분코드"
    if code_col not in df.columns:
        raise ValueError(f"'{code_col}' column not found.")

    df = df.copy()
    df = df[df[code_col] != "-"].copy()

    rule_col = pick_first_existing(df, rule_col_candidates)
    reason_col = pick_first_existing(df, reason_col_candidates)

    agg_map = {}

    if rule_col is not None:
        agg_map["rule_text"] = (rule_col, unique_join)
    else:
        df["_rule_text_fallback"] = "-"
        agg_map["rule_text"] = ("_rule_text_fallback", unique_join)

    if reason_col is not None:
        agg_map["reason_text"] = (reason_col, unique_join)
    else:
        df["_reason_text_fallback"] = "-"
        agg_map["reason_text"] = ("_reason_text_fallback", unique_join)

    summary = (
        df.groupby(code_col, as_index=False)
        .agg(**agg_map)
        .rename(columns={code_col: "code"})
    )

    summary[flag_name] = True
    return summary


def build_edge_table(ac_df):
    return aggregate_edges(ac_df, clean_reason_text, reason_preview)


# =========================================================
# Add overlays
# =========================================================
def add_overlays(node_df, bc_df, cc_df, fc_df, gc_df, dc_df, ec_df):
    # BC
    bc_use = bc_df[["DUR성분코드", "연령기준", "금기내용"]].copy()
    bc_use = bc_use[bc_use["DUR성분코드"] != "-"].copy()

    bc_summary = (
        bc_use.groupby("DUR성분코드", as_index=False)
        .agg(
            age_rule=("연령기준", unique_join),
            age_reason=("금기내용", unique_join)
        )
        .rename(columns={"DUR성분코드": "code"})
    )
    bc_summary["is_age_contra"] = True

    # CC
    cc_use = cc_df[["DUR성분코드", "등급", "금기내용"]].copy()
    cc_use = cc_use[cc_use["DUR성분코드"] != "-"].copy()

    cc_summary = (
        cc_use.groupby("DUR성분코드", as_index=False)
        .agg(
            preg_grade=("등급", unique_join),
            preg_reason=("금기내용", unique_join)
        )
        .rename(columns={"DUR성분코드": "code"})
    )
    cc_summary["is_preg_contra"] = True

    # FC
    fc_use = fc_df[["DUR성분코드", "금기내용"]].copy()
    fc_use = fc_use[fc_use["DUR성분코드"] != "-"].copy()

    fc_summary = (
        fc_use.groupby("DUR성분코드", as_index=False)
        .agg(
            elderly_reason=("금기내용", unique_join)
        )
        .rename(columns={"DUR성분코드": "code"})
    )
    fc_summary["is_elderly_caution"] = True

    # GC
    gc_cols = [c for c in ["DUR성분코드", "효능군", "계열명"] if c in gc_df.columns]
    gc_use = gc_df[gc_cols].copy()
    gc_use = gc_use[gc_use["DUR성분코드"] != "-"].copy()

    agg_dict = {}
    if "효능군" in gc_use.columns:
        agg_dict["group_name"] = ("효능군", unique_join)
    if "계열명" in gc_use.columns:
        agg_dict["class_name"] = ("계열명", unique_join)

    gc_summary = (
        gc_use.groupby("DUR성분코드", as_index=False)
        .agg(**agg_dict)
        .rename(columns={"DUR성분코드": "code"})
    )
    gc_summary["is_group_overlap"] = True

    if "group_name" not in gc_summary.columns:
        gc_summary["group_name"] = "-"
    if "class_name" not in gc_summary.columns:
        gc_summary["class_name"] = "-"

    # DC
    dc_summary = build_rule_summary(
        dc_df,
        flag_name="is_dose_caution",
        rule_col_candidates=["용량기준", "최대용량", "1일최대용량", "용법용량", "용량"],
        reason_col_candidates=["금기내용", "주의내용", "상세내용"]
    ).rename(columns={
        "rule_text": "dose_rule",
        "reason_text": "dose_reason"
    })

    # EC
    ec_summary = build_rule_summary(
        ec_df,
        flag_name="is_duration_caution",
        rule_col_candidates=["투여기간기준", "기간기준", "최대투여기간", "투여기간"],
        reason_col_candidates=["금기내용", "주의내용", "상세내용"]
    ).rename(columns={
        "rule_text": "duration_rule",
        "reason_text": "duration_reason"
    })

    node_overlay_df = node_df.copy()

    node_overlay_df = node_overlay_df.merge(
        bc_summary[["code", "is_age_contra", "age_rule", "age_reason"]],
        on="code",
        how="left"
    )
    node_overlay_df = node_overlay_df.merge(
        cc_summary[["code", "is_preg_contra", "preg_grade", "preg_reason"]],
        on="code",
        how="left"
    )
    node_overlay_df = node_overlay_df.merge(
        fc_summary[["code", "is_elderly_caution", "elderly_reason"]],
        on="code",
        how="left"
    )
    node_overlay_df = node_overlay_df.merge(
        gc_summary[["code", "is_group_overlap", "group_name", "class_name"]],
        on="code",
        how="left"
    )
    node_overlay_df = node_overlay_df.merge(
        dc_summary[["code", "is_dose_caution", "dose_rule", "dose_reason"]],
        on="code",
        how="left"
    )
    node_overlay_df = node_overlay_df.merge(
        ec_summary[["code", "is_duration_caution", "duration_rule", "duration_reason"]],
        on="code",
        how="left"
    )

    bool_cols = [
        "is_age_contra",
        "is_preg_contra",
        "is_elderly_caution",
        "is_group_overlap",
        "is_dose_caution",
        "is_duration_caution"
    ]
    text_cols = [
        "age_rule",
        "age_reason",
        "preg_grade",
        "preg_reason",
        "elderly_reason",
        "group_name",
        "class_name",
        "dose_rule",
        "dose_reason",
        "duration_rule",
        "duration_reason"
    ]

    for col in bool_cols:
        node_overlay_df[col] = node_overlay_df[col].fillna(False).astype(bool)

    for col in text_cols:
        node_overlay_df[col] = node_overlay_df[col].fillna("-")

    return node_overlay_df


# =========================================================
# Build graph
# =========================================================
def build_graph(edge_df, node_overlay_df):
    G = nx.Graph()

    for _, row in node_overlay_df.iterrows():
        G.add_node(
            row["code"],
            label_eng=row["label_eng"],
            label_kor=row["label_kor"],
            degree=row["degree"],
            is_age_contra=row["is_age_contra"],
            age_rule=row["age_rule"],
            age_reason=row["age_reason"],
            is_preg_contra=row["is_preg_contra"],
            preg_grade=row["preg_grade"],
            preg_reason=row["preg_reason"],
            is_elderly_caution=row["is_elderly_caution"],
            elderly_reason=row["elderly_reason"],
            is_group_overlap=row["is_group_overlap"],
            group_name=row["group_name"],
            class_name=row["class_name"],
            is_dose_caution=row["is_dose_caution"],
            dose_rule=row["dose_rule"],
            dose_reason=row["dose_reason"],
            is_duration_caution=row["is_duration_caution"],
            duration_rule=row["duration_rule"],
            duration_reason=row["duration_reason"]
        )

    for _, row in edge_df.iterrows():
        G.add_edge(
            row["source_code"],
            row["target_code"],
            reason=row["reason"],
            reason_raw=row["reason_raw"],
            reason_clean=row["reason_clean"],
            reason_short=row["reason_short"],
            raw_count=row["raw_count"]
        )

    validate_graph(G, edge_df, node_overlay_df)
    return G


SOURCE_DIR = Path(__file__).resolve().parents[1] / "data" / "raw"
SOURCE_CATEGORIES = ("AC", "BC", "CC", "FC", "GC", "DC", "EC")


def source_paths():
    return [SOURCE_DIR / f"OpenData_PotOpenDurIngr_{category}20260312.csv"
            for category in SOURCE_CATEGORIES]


def load_pipeline(paths, source_fingerprints):
    # Fingerprints are cache inputs: changed source bytes invalidate the result.
    frames, quarantined = [], []
    for path, fingerprint in zip(paths, source_fingerprints, strict=True):
        if hashlib.sha256(Path(path).read_bytes()).hexdigest() != fingerprint:
            raise ValueError(f"{path}: source changed during loading")
        frame, issues = read_snapshot(path)
        frames.append(frame)
        quarantined.extend(issues)
    ac_df, bc_df, cc_df, fc_df, gc_df, dc_df, ec_df = frames
    edge_df = build_edge_table(ac_df)
    if int(edge_df["raw_count"].sum()) != len(ac_df):
        raise ValueError("AC source row conservation failed")
    node_df = build_node_table(edge_df)
    node_overlay_df = add_overlays(
        node_df, bc_df, cc_df, fc_df, gc_df, dc_df, ec_df
    )
    if node_overlay_df.empty or edge_df.empty:
        raise ValueError("No graph data after preprocessing")
    evidence_index = build_evidence_index(dict(zip(SOURCE_CATEGORIES, frames, strict=True)))
    return edge_df, node_overlay_df, quarantined, evidence_index

