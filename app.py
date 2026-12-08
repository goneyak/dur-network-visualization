"""Streamlit entrypoint; domain logic lives in src."""
import hashlib

import pandas as pd
import streamlit as st

from src.evidence import pair_evidence, ingredient_evidence, evidence_display
from src.graph_identity import drug_choices
from src.search import ingredient_options, reason_matches, compare_pair
from src.pipeline import source_paths, load_pipeline as run_pipeline, build_graph
from src.presentation import (draw_ego_network_plotly_by_code, draw_global_network_plotly,
                              get_neighbor_table, get_top_hubs)
from src.ui_components import (add_bool_line, add_detail_line, render_compact_detail_box,
                               render_flag_badges, render_legend)

st.set_page_config(page_title="DUR Risk Map", layout="wide")


@st.cache_data
def load_pipeline(paths, source_fingerprints):
    return run_pipeline(paths, source_fingerprints)


@st.cache_resource
def get_graph(edge_df, node_overlay_df):
    return build_graph(edge_df, node_overlay_df)


st.title("DUR Risk Map")
st.caption("Interactive explorer for public DUR contraindication rules")

st.caption("Source snapshot: 2026-03-12. Educational exploration only; not clinical decision support.")
try:
    paths = source_paths()
    fingerprints = tuple(hashlib.sha256(path.read_bytes()).hexdigest() for path in paths)
    edge_df, node_overlay_df, quarantined, evidence_index = load_pipeline(tuple(paths), fingerprints)
except (OSError, ValueError, KeyError) as exc:
    st.error(f"Source validation failed. Graph unavailable: {exc}")
    st.stop()

if quarantined:
    st.warning(
        f"Incomplete source data: {len(quarantined)} malformed record(s) excluded. "
        "Absence of a graph edge or warning does not establish medication safety. "
        "Consult the authoritative DUR source for clinical decisions."
    )
    with st.expander("Source integrity details"):
        st.dataframe(pd.DataFrame(quarantined), hide_index=True, use_container_width=True)
G = get_graph(edge_df, node_overlay_df)

# Sidebar
st.sidebar.header("Explore")
choices = drug_choices(node_overlay_df)
korean_names = node_overlay_df.set_index("code")["label_kor"].to_dict()
display_choices = {code: f"{label} · {korean_names[code]}" for code, label in choices.items()}
query = st.sidebar.text_input("Search ingredient (English / 한국어 / DUR code)")
drug_options = ingredient_options(node_overlay_df, query)
if not drug_options:
    st.sidebar.info("No matching AC graph ingredient. Try another name or code.")
    st.sidebar.caption("All graph ingredients are shown below until a match is found.")
    drug_options = ingredient_options(node_overlay_df)
default_drug = next((code for code in drug_options
                     if choices[code].startswith("Rifampicin [")), drug_options[0])
selected_drug_code = st.sidebar.selectbox(
    "Drug", drug_options, index=drug_options.index(default_drug),
    format_func=display_choices.__getitem__,
)
selected_drug = choices[selected_drug_code]

st.sidebar.markdown("### Filters")
preg_only = st.sidebar.checkbox("Pregnancy only", value=False)
elderly_only = st.sidebar.checkbox("Elderly only", value=False)
age_only = st.sidebar.checkbox("Age-related only", value=False)
group_only = st.sidebar.checkbox("Group overlap only", value=False)

top_n_neighbors = st.sidebar.slider(
    "Visible neighbors",
    min_value=5,
    max_value=50,
    value=20,
    step=5
)

selected_row = node_overlay_df[node_overlay_df["code"] == selected_drug_code].iloc[0]

neighbor_df = get_neighbor_table(
    G,
    selected_drug_code,
    preg_only=preg_only,
    elderly_only=elderly_only,
    age_only=age_only,
    group_only=group_only,
    top_n_neighbors=top_n_neighbors,
)

tabs = st.tabs(["Ego Network", "Global Network", "Compare ingredients", "Search source reasons"])
tab1, tab2, tab3, tab4 = tabs

with tab1:
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Drug", selected_drug)
    c2.metric("Degree", int(selected_row["degree"]))
    c3.metric("Visible neighbors", len(neighbor_df))
    c4.metric("Flags", render_flag_badges(selected_row))

    graph_col, detail_col = st.columns([2.2, 1])

    with graph_col:
        render_legend()

        fig = draw_ego_network_plotly_by_code(
            G,
            selected_drug_code,
            preg_only=preg_only,
            elderly_only=elderly_only,
            age_only=age_only,
            group_only=group_only,
            top_n_neighbors=top_n_neighbors
        )

        if fig is not None:
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No neighbors match the current filter settings.")

    with detail_col:
        st.markdown("### Drug Detail")

        core_lines = []
        add_bool_line(core_lines, "Pregnancy", selected_row["is_preg_contra"])
        add_detail_line(core_lines, "Pregnancy grade", selected_row["preg_grade"])
        add_bool_line(core_lines, "Elderly", selected_row["is_elderly_caution"])
        add_bool_line(core_lines, "Age-related", selected_row["is_age_contra"])
        add_detail_line(core_lines, "Age rule", selected_row["age_rule"])
        add_bool_line(core_lines, "Group overlap", selected_row["is_group_overlap"])
        add_detail_line(core_lines, "Group name", selected_row["group_name"])
        add_detail_line(core_lines, "Class name", selected_row["class_name"])

        if not core_lines:
            core_lines.append("<div style='margin-bottom:4px;'>No flagged DUR metadata available.</div>")

        render_compact_detail_box("Core DUR info", core_lines)

        additional_lines = []
        add_bool_line(additional_lines, "Dose caution", selected_row["is_dose_caution"])
        add_detail_line(additional_lines, "Dose rule", selected_row["dose_rule"])
        add_detail_line(additional_lines, "Dose reason", selected_row["dose_reason"])
        add_bool_line(additional_lines, "Duration caution", selected_row["is_duration_caution"])
        add_detail_line(additional_lines, "Duration rule", selected_row["duration_rule"])
        add_detail_line(additional_lines, "Duration reason", selected_row["duration_reason"])

        render_compact_detail_box("Additional rules", additional_lines)

    st.markdown("### Source evidence — selected ingredient")
    st.caption("Node flags indicate source listings only; applicability depends on the original route, formulation, grade and other conditions. IC is not integrated.")
    ingredient_records = ingredient_evidence(evidence_index, selected_drug_code)
    if ingredient_records.empty:
        st.info("No overlay record found in the loaded snapshot; this does not imply safety.")
    else:
        with st.expander("Inspect individual ingredient DUR records"):
            ingredient_table = evidence_display(ingredient_records)
            st.dataframe(ingredient_table, hide_index=True, use_container_width=True)
            st.download_button("Download ingredient evidence CSV",
                               ingredient_table.to_csv(index=False).encode("utf-8-sig"),
                               file_name=f"dur_{selected_drug_code}_evidence.csv", mime="text/csv")

    st.markdown("### Connected Drugs")
    if len(neighbor_df) == 0:
        st.info("No directly connected drugs match the current filter settings.")
    else:
        display_neighbor_df = neighbor_df.drop(columns=["_reason_clean", "_reason_raw"]).copy()
        st.dataframe(display_neighbor_df, use_container_width=True, hide_index=True)
        st.download_button("Download visible neighbor summary CSV",
                           display_neighbor_df.to_csv(index=False).encode("utf-8-sig"),
                           file_name=f"dur_{selected_drug_code}_neighbors.csv", mime="text/csv")

        st.caption("Previews and graph edges are navigation aids, not clinical rules. Review the individual source records, including exceptions and formulation conditions.")
        neighbor_codes = neighbor_df["Ingredient code"].tolist()
        pair_code = st.selectbox("Inspect source records for a connected ingredient",
                                 neighbor_codes, format_func=choices.__getitem__)
        pair_records = pair_evidence(evidence_index, selected_drug_code, pair_code)
        if len(pair_records) != G.edges[selected_drug_code, pair_code]["raw_count"]:
            st.error("Evidence count does not match graph edge; source display withheld.")
        else:
            pair_table = evidence_display(pair_records)
            st.dataframe(pair_table, hide_index=True, use_container_width=True)
            st.download_button("Download pair evidence CSV",
                               pair_table.to_csv(index=False).encode("utf-8-sig"),
                               file_name=f"dur_{selected_drug_code}_{pair_code}_evidence.csv",
                               mime="text/csv")

with tab2:
    top_left, top_right = st.columns([3, 1])

    with top_left:
        st.markdown("### Global Network Overview")
        st.caption("Zoom and hover to inspect how drugs are connected across the full network.")
    with top_right:
        show_global_labels = st.checkbox("Show all labels", value=False)

    min_degree_global = st.slider(
        "Min degree (hide low-connectivity nodes)",
        min_value=1,
        max_value=20,
        value=3,
        step=1,
        help="Only show drugs with at least this many direct contraindication connections. Lower values show more nodes but increase clutter."
    )

    render_legend()

    global_fig = draw_global_network_plotly(
        G,
        selected_drug_code=selected_drug_code,
        show_labels=show_global_labels,
        min_degree=min_degree_global
    )
    st.plotly_chart(global_fig, use_container_width=True)

    st.markdown("### Top Hub Ingredients")
    st.dataframe(get_top_hubs(node_overlay_df, n=20), use_container_width=True, hide_index=True)

with tab3:
    st.markdown("### Compare two ingredient codes")
    st.caption("AC graph ingredients only. This checks recorded source listings, not whether co-administration is safe. The snapshot is incomplete and formulation-specific.")
    all_codes = ingredient_options(node_overlay_df)
    left = st.selectbox("First ingredient", all_codes, index=all_codes.index(selected_drug_code),
                        format_func=display_choices.__getitem__, key="compare_left")
    right_options = [code for code in all_codes if code != left]
    right = st.selectbox("Second ingredient", right_options, index=0,
                         format_func=display_choices.__getitem__, key="compare_right")
    try:
        comparison = compare_pair(evidence_index, G, left, right)
    except ValueError as exc:
        st.error(f"Pair comparison unavailable: {exc}")
    else:
        if comparison.empty:
            st.info("No direct AC listing found in the accepted snapshot records. This does not establish safety or exclude other interaction types.")
        else:
            st.write(f"Direct AC listing found: {len(comparison)} source record(s).")
            comparison_table = evidence_display(comparison)
            st.dataframe(comparison_table, hide_index=True, use_container_width=True)
            st.download_button("Download comparison evidence CSV",
                               comparison_table.to_csv(index=False).encode("utf-8-sig"),
                               file_name=f"dur_{left}_{right}_comparison.csv", mime="text/csv")
        st.caption("Additional category records are independent listings, not a joint prescribing assessment.")
        for code in (left, right):
            with st.expander(f"Overlay evidence: {display_choices[code]}"):
                overlay = evidence_display(ingredient_evidence(evidence_index, code))
                if overlay.empty:
                    st.info("No overlay listing found in the accepted snapshot records.")
                else:
                    st.dataframe(overlay, hide_index=True, use_container_width=True)

with tab4:
    st.markdown("### Search original DUR reason text")
    st.caption("Literal substring search, not semantic matching or a clinical screening tool. Searches accepted records in the seven loaded categories; IC and quarantined records are excluded.")
    category = st.selectbox("DUR category", ["All", "AC", "BC", "CC", "DC", "EC", "FC", "GC"],
                            key="reason_category")
    reason_query = st.text_input("Original reason keyword (e.g. 횡문근융해증)", key="reason_query")
    if reason_query.strip():
        matches = reason_matches(evidence_index, reason_query, None if category == "All" else category)
        st.write(f"{len(matches)} matching source record(s).")
        if matches.empty:
            st.info("No literal matches found; this does not imply the absence of a clinical concern.")
        else:
            results = evidence_display(matches)
            st.dataframe(results, hide_index=True, use_container_width=True)
            st.download_button("Download matched source records CSV",
                               results.to_csv(index=False).encode("utf-8-sig"),
                               file_name="dur_reason_matches.csv", mime="text/csv")
