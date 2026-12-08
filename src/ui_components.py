"""Streamlit-only view helpers."""
from html import escape

import streamlit as st

from src.graph_identity import clean_text

def add_detail_line(lines, label, value, show_if_dash=False):
    value = clean_text(value)
    if value == "-" and not show_if_dash:
        return
    lines.append(f"<div style='margin-bottom:4px;'><b>{escape(label)}</b>: {escape(value)}</div>")


def add_bool_line(lines, label, value):
    if bool(value):
        lines.append(f"<div style='margin-bottom:4px;'><b>{escape(label)}</b>: Listed</div>")


def render_compact_detail_box(title, lines):
    if not lines:
        return
    html = f"""
    <div style="
        border:1px solid #e5e7eb;
        border-radius:10px;
        padding:10px 12px;
        background:#fafafa;
        margin-bottom:10px;
    ">
        <div style="font-weight:600; margin-bottom:6px;">{title}</div>
        <div style="font-size:13px; line-height:1.35;">
            {''.join(lines)}
        </div>
    </div>
    """
    st.markdown(html, unsafe_allow_html=True)


def render_legend():
    st.markdown(
        """
        <div style="
            padding:10px 12px;
            border:1px solid #e5e7eb;
            border-radius:10px;
            background:#fafafa;
            font-size:13px;
            line-height:1.7;
            margin-bottom:10px;
        ">
            <b>Graph guide</b><br>
            <b>Node size</b> = degree (direct contraindication connections)<br>
            <b>Node color</b> =
            <span style="color:red;"><b>●</b></span> Selected
            <span style="color:orange;"><b>●</b></span> Pregnancy
            <span style="color:purple;"><b>●</b></span> Elderly
            <span style="color:green;"><b>●</b></span> Age-related
            <span style="color:goldenrod;"><b>●</b></span> Group overlap
            <span style="color:skyblue;"><b>●</b></span> No listed color category<br>
            <b>Node border</b> = number of listed DUR categories &nbsp;
            <span style="color:darkgray;">— 1 flag</span> &nbsp;
            <span style="color:darkorange;">— 2 flags</span> &nbsp;
            <span style="color:crimson;">— 3+ flags</span><br>
            <b>Edge thickness</b> = number of source records (not evidence strength or clinical severity)
        </div>
        """,
        unsafe_allow_html=True
    )


def render_flag_badges(row):
    badges = []
    if row["is_preg_contra"]:
        badges.append("Pregnancy")
    if row["is_elderly_caution"]:
        badges.append("Elderly")
    if row["is_age_contra"]:
        badges.append("Age")
    if row["is_group_overlap"]:
        badges.append("Group")
    if row["is_dose_caution"]:
        badges.append("Dose")
    if row["is_duration_caution"]:
        badges.append("Duration")

    return ", ".join(badges) if badges else "No listing found"
