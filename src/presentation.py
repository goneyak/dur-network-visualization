"""Pure graph figures and table projections; no Streamlit dependency."""
import networkx as nx
import pandas as pd
import plotly.graph_objects as go

from src.evidence import flag_label, reason_preview
from src.graph_identity import ordered_neighbors
from src.pipeline import clean_reason_text

def node_passes_filters(
    attr,
    preg_only=False,
    elderly_only=False,
    age_only=False,
    group_only=False
):
    if preg_only and not attr.get("is_preg_contra", False):
        return False
    if elderly_only and not attr.get("is_elderly_caution", False):
        return False
    if age_only and not attr.get("is_age_contra", False):
        return False
    if group_only and not attr.get("is_group_overlap", False):
        return False
    return True


def get_node_color(attr, is_selected=False):
    if is_selected:
        return "red"
    if attr.get("is_preg_contra", False):
        return "orange"
    if attr.get("is_elderly_caution", False):
        return "purple"
    if attr.get("is_age_contra", False):
        return "green"
    if attr.get("is_group_overlap", False):
        return "gold"
    return "skyblue"


def count_flags(attr):
    flag_keys = [
        "is_preg_contra", "is_elderly_caution", "is_age_contra",
        "is_group_overlap", "is_dose_caution", "is_duration_caution"
    ]
    return sum(1 for k in flag_keys if attr.get(k, False))


def draw_ego_network_plotly_by_code(
    G,
    center_code,
    preg_only=False,
    elderly_only=False,
    age_only=False,
    group_only=False,
    top_n_neighbors=20
):
    if center_code not in G:
        return None

    filtered_neighbors = ordered_neighbors(
        G, center_code,
        lambda attr: node_passes_filters(attr, preg_only=preg_only,
            elderly_only=elderly_only, age_only=age_only, group_only=group_only),
        top_n_neighbors,
    )

    ego_nodes = [center_code] + filtered_neighbors
    ego_G = G.subgraph(ego_nodes).copy()

    if ego_G.number_of_nodes() == 1:
        return None

    pos = nx.spring_layout(ego_G, seed=42, k=0.85)

    _edge_buckets = [
        {"x": [], "y": [], "width": 1.2, "color": "rgba(200,200,200,0.7)"},
        {"x": [], "y": [], "width": 2.4, "color": "rgba(130,130,130,0.8)"},
        {"x": [], "y": [], "width": 4.0, "color": "rgba(50,50,50,0.9)"},
    ]
    edge_hover_x, edge_hover_y, edge_hover_text = [], [], []

    for u, v, data in ego_G.edges(data=True):
        x0, y0 = pos[u]
        x1, y1 = pos[v]
        rc = data.get("raw_count", 1)
        if rc >= 5:
            bkt = _edge_buckets[2]
        elif rc >= 2:
            bkt = _edge_buckets[1]
        else:
            bkt = _edge_buckets[0]
        bkt["x"].extend([x0, x1, None])
        bkt["y"].extend([y0, y1, None])

        mx = (x0 + x1) / 2
        my = (y0 + y1) / 2
        edge_hover_x.append(mx)
        edge_hover_y.append(my)

        u_name = G.nodes[u].get("label_eng", u)
        v_name = G.nodes[v].get("label_eng", v)

        edge_hover_text.append(
            f"<b>{u_name}</b> ↔ <b>{v_name}</b><br>"
            f"Reason: {data.get('reason', '-')}<br>"
            f"Source Rows: {data.get('raw_count', '-')}"
        )

    edge_traces = [
        go.Scatter(
            x=b["x"], y=b["y"],
            line=dict(width=b["width"], color=b["color"]),
            hoverinfo="none",
            mode="lines",
            showlegend=False
        )
        for b in _edge_buckets if b["x"]
    ]

    edge_hover_trace = go.Scatter(
        x=edge_hover_x,
        y=edge_hover_y,
        mode="markers",
        marker=dict(size=10, color="rgba(0,0,0,0)"),
        text=edge_hover_text,
        hoverinfo="text",
        showlegend=False
    )

    node_x, node_y = [], []
    node_text, node_sizes, node_colors, node_labels = [], [], [], []
    node_border_widths, node_border_colors = [], []

    for node in ego_G.nodes():
        x, y = pos[node]
        attr = G.nodes[node]
        is_center = (node == center_code)

        node_x.append(x)
        node_y.append(y)
        node_colors.append(get_node_color(attr, is_selected=is_center))
        node_sizes.append(42 if is_center else 12 + attr.get("degree", 1) * 1.0)

        n_flags = count_flags(attr)
        if is_center:
            node_border_widths.append(2.5)
            node_border_colors.append("black")
        elif n_flags >= 3:
            node_border_widths.append(3.0)
            node_border_colors.append("crimson")
        elif n_flags >= 2:
            node_border_widths.append(2.0)
            node_border_colors.append("darkorange")
        else:
            node_border_widths.append(1.0)
            node_border_colors.append("darkgray")

        label_eng = attr.get("label_eng", node)
        label_kor = attr.get("label_kor", "-")
        node_labels.append(label_eng if is_center else "")

        node_text.append(
            f"<b>{label_eng}</b><br>"
            f"Korean: {label_kor}<br>"
            f"Degree: {attr.get('degree', 0)}<br>"
            f"Pregnancy: {flag_label(attr.get('is_preg_contra', False))}<br>"
            f"Elderly: {flag_label(attr.get('is_elderly_caution', False))}<br>"
            f"Age-related: {flag_label(attr.get('is_age_contra', False))}<br>"
            f"Group overlap: {flag_label(attr.get('is_group_overlap', False))}<br>"
            f"Dose caution: {flag_label(attr.get('is_dose_caution', False))}<br>"
            f"Duration caution: {flag_label(attr.get('is_duration_caution', False))}"
        )

    node_trace = go.Scatter(
        x=node_x,
        y=node_y,
        mode="markers+text",
        text=node_labels,
        textposition="top center",
        hoverinfo="text",
        hovertext=node_text,
        marker=dict(
            size=node_sizes,
            color=node_colors,
            line=dict(width=node_border_widths, color=node_border_colors)
        ),
        showlegend=False
    )

    fig = go.Figure(data=[*edge_traces, edge_hover_trace, node_trace])

    fig.update_layout(
        title=f"Ego Network: {G.nodes[center_code]['label_eng']} [{center_code}]",
        title_x=0.5,
        hovermode="closest",
        margin=dict(l=10, r=10, t=45, b=10),
        xaxis=dict(showgrid=False, zeroline=False, visible=False),
        yaxis=dict(showgrid=False, zeroline=False, visible=False),
        plot_bgcolor="white",
        paper_bgcolor="white",
        height=760
    )

    return fig


def draw_global_network_plotly(
    G,
    selected_drug_code=None,
    show_labels=False,
    min_degree=1
):
    nodes_to_show = [
        n for n in G.nodes()
        if G.nodes[n].get("degree", 0) >= min_degree or n == selected_drug_code
    ]
    plot_G = G.subgraph(nodes_to_show)
    pos = nx.spring_layout(plot_G, seed=42, k=0.35)

    _edge_buckets = [
        {"x": [], "y": [], "width": 0.8, "color": "rgba(210,210,210,0.6)"},
        {"x": [], "y": [], "width": 1.8, "color": "rgba(150,150,150,0.75)"},
        {"x": [], "y": [], "width": 3.2, "color": "rgba(70,70,70,0.9)"},
    ]
    edge_hover_x, edge_hover_y, edge_hover_text = [], [], []

    for u, v, data in plot_G.edges(data=True):
        x0, y0 = pos[u]
        x1, y1 = pos[v]
        rc = data.get("raw_count", 1)
        if rc >= 5:
            bkt = _edge_buckets[2]
        elif rc >= 2:
            bkt = _edge_buckets[1]
        else:
            bkt = _edge_buckets[0]
        bkt["x"].extend([x0, x1, None])
        bkt["y"].extend([y0, y1, None])

        mx = (x0 + x1) / 2
        my = (y0 + y1) / 2
        edge_hover_x.append(mx)
        edge_hover_y.append(my)

        u_name = G.nodes[u].get("label_eng", u)
        v_name = G.nodes[v].get("label_eng", v)

        edge_hover_text.append(
            f"<b>{u_name}</b> ↔ <b>{v_name}</b><br>"
            f"Reason: {data.get('reason', '-')}<br>"
            f"Source Rows: {data.get('raw_count', '-')}"
        )

    edge_traces = [
        go.Scatter(
            x=b["x"], y=b["y"],
            line=dict(width=b["width"], color=b["color"]),
            hoverinfo="none",
            mode="lines",
            showlegend=False
        )
        for b in _edge_buckets if b["x"]
    ]

    edge_hover_trace = go.Scatter(
        x=edge_hover_x,
        y=edge_hover_y,
        mode="markers",
        marker=dict(size=7, color="rgba(0,0,0,0)"),
        text=edge_hover_text,
        hoverinfo="text",
        showlegend=False
    )

    node_x, node_y = [], []
    node_text, node_sizes, node_colors, node_labels = [], [], [], []
    node_border_widths, node_border_colors = [], []

    for node in plot_G.nodes():
        x, y = pos[node]
        attr = G.nodes[node]
        is_selected = (node == selected_drug_code)

        node_x.append(x)
        node_y.append(y)
        node_colors.append(get_node_color(attr, is_selected=is_selected))

        degree = attr.get("degree", 0)
        size = 8 + degree * 1.0
        if is_selected:
            size = max(size, 26)
        node_sizes.append(size)

        n_flags = count_flags(attr)
        if is_selected:
            node_border_widths.append(2.5)
            node_border_colors.append("black")
        elif n_flags >= 3:
            node_border_widths.append(2.5)
            node_border_colors.append("crimson")
        elif n_flags >= 2:
            node_border_widths.append(1.8)
            node_border_colors.append("darkorange")
        else:
            node_border_widths.append(0.7)
            node_border_colors.append("darkgray")

        label_eng = attr.get("label_eng", node)
        label_kor = attr.get("label_kor", "-")
        node_labels.append(label_eng if show_labels else "")

        node_text.append(
            f"<b>{label_eng}</b><br>"
            f"Korean: {label_kor}<br>"
            f"Degree: {degree}<br>"
            f"Pregnancy: {flag_label(attr.get('is_preg_contra', False))}<br>"
            f"Elderly: {flag_label(attr.get('is_elderly_caution', False))}<br>"
            f"Age-related: {flag_label(attr.get('is_age_contra', False))}<br>"
            f"Group overlap: {flag_label(attr.get('is_group_overlap', False))}"
        )

    node_trace = go.Scatter(
        x=node_x,
        y=node_y,
        mode="markers+text",
        text=node_labels,
        textposition="top center",
        hoverinfo="text",
        hovertext=node_text,
        marker=dict(
            size=node_sizes,
            color=node_colors,
            line=dict(width=node_border_widths, color=node_border_colors)
        ),
        showlegend=False
    )

    fig = go.Figure(data=[*edge_traces, edge_hover_trace, node_trace])

    fig.update_layout(
        title=f"Global DUR Contraindication Network ({plot_G.number_of_nodes()} drugs, {plot_G.number_of_edges()} connections)",
        title_x=0.5,
        hovermode="closest",
        margin=dict(l=10, r=10, t=45, b=10),
        xaxis=dict(showgrid=False, zeroline=False, visible=False),
        yaxis=dict(showgrid=False, zeroline=False, visible=False),
        plot_bgcolor="white",
        paper_bgcolor="white",
        height=860
    )

    return fig


def get_neighbor_table(
    G,
    center_code,
    preg_only=False,
    elderly_only=False,
    age_only=False,
    group_only=False,
    top_n_neighbors=20
):
    if center_code not in G:
        return pd.DataFrame()

    rows = []
    for neighbor in ordered_neighbors(
        G, center_code,
        lambda attr: node_passes_filters(attr, preg_only=preg_only,
            elderly_only=elderly_only, age_only=age_only, group_only=group_only),
        top_n_neighbors,
    ):
        attr = G.nodes[neighbor]

        edge_data = G.get_edge_data(center_code, neighbor)
        reason_raw = edge_data.get("reason_raw", "-")
        reason_clean = edge_data.get("reason_clean", clean_reason_text(reason_raw))
        reason_short = reason_preview(reason_raw)

        rows.append({
            "Ingredient code": neighbor,
            "Drug (EN)": attr.get("label_eng", neighbor),
            "Drug (KR)": attr.get("label_kor", "-"),
            "Degree": attr.get("degree", 0),
            "Pregnancy": flag_label(attr.get("is_preg_contra", False)),
            "Elderly": flag_label(attr.get("is_elderly_caution", False)),
            "Age-related": flag_label(attr.get("is_age_contra", False)),
            "Group overlap": flag_label(attr.get("is_group_overlap", False)),
            "Reason preview (not full rule)": reason_short,
            "Source Rows": edge_data.get("raw_count", "-"),
            "_reason_clean": reason_clean,
            "_reason_raw": reason_raw,
        })

    if len(rows) == 0:
        return pd.DataFrame(columns=[
            "Ingredient code", "Drug (EN)", "Drug (KR)", "Degree", "Pregnancy", "Elderly",
            "Age-related", "Group overlap", "Reason preview (not full rule)", "Source Rows", "_reason_clean", "_reason_raw"
        ])

    return pd.DataFrame(rows)


def get_top_hubs(node_overlay_df, n=20):
    df = node_overlay_df.copy()

    df["Pregnancy"] = df["is_preg_contra"].apply(flag_label)
    df["Elderly"] = df["is_elderly_caution"].apply(flag_label)
    df["Age-related"] = df["is_age_contra"].apply(flag_label)
    df["Group overlap"] = df["is_group_overlap"].apply(flag_label)

    return df[[
        "label_eng",
        "label_kor",
        "degree",
        "Pregnancy",
        "Elderly",
        "Age-related",
        "Group overlap"
    ]].rename(columns={
        "label_eng": "Drug (EN)",
        "label_kor": "Drug (KR)",
        "degree": "Degree"
    }).sort_values("Degree", ascending=False).head(n)
