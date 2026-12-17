"""
International Settlement – Title Deed Genealogy Explorer
Streamlit page (part of the Shanghai Cadastre dashboard).
"""

import os
import math
import pandas as pd
import networkx as nx
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(
    page_title="IS Genealogy Explorer",
    page_icon="🗺️",
    layout="wide",
)

st.title("🗺️ International Settlement — Title Deed Genealogy")
st.caption(
    "Each title deed is a root node. Cadastral lots that descend from it are child nodes. "
    "Colour shows whether ownership was stable (green) or transferred (orange) across survey years."
)

# ── Data loading ───────────────────────────────────────────────────────────────
BASE = os.path.dirname(os.path.dirname(__file__))

@st.cache_data(show_spinner="Loading genealogy data …")
def load_genealogy():
    lot  = pd.read_csv(os.path.join(BASE, "is_genealogy_lot_summary.csv"))
    deed = pd.read_csv(os.path.join(BASE, "is_genealogy_deed_summary.csv"))
    raw  = pd.read_csv(os.path.join(BASE, "is_genealogy_table.csv"))
    return lot, deed, raw

lot_df, deed_df, raw_df = load_genealogy()

# ── Sidebar ────────────────────────────────────────────────────────────────────
st.sidebar.title("🔍 Explore")

mode = st.sidebar.radio("View", ["Overview", "Single deed"], index=0)

# ══════════════════════════════════════════════════════════════════════════════
# OVERVIEW MODE
# ══════════════════════════════════════════════════════════════════════════════
if mode == "Overview":

    st.sidebar.markdown("**Filter deeds**")
    min_lots = st.sidebar.slider("Min. number of lots", 1, max(2, int(deed_df["n_lots"].max())), 1)
    all_types = sorted(deed_df["deed_type"].dropna().unique().tolist())
    show_types = st.sidebar.multiselect(
        "Deed type",
        all_types,
        default=all_types,
    )
    only_transfers = st.sidebar.checkbox("Only deeds with ownership transfers", False)

    # District filter (IS has 5 districts)
    all_districts = sorted(deed_df["district"].dropna().unique().tolist())
    sel_districts = st.sidebar.multiselect(
        "District", all_districts, default=[],
        placeholder="All districts"
    )

    sub = deed_df[deed_df["n_lots"] >= min_lots]
    if show_types:
        sub = sub[sub["deed_type"].isin(show_types)]
    if only_transfers:
        sub = sub[sub["is_transfer"]]
    if sel_districts:
        sub = sub[sub["district"].isin(sel_districts)]

    st.subheader(f"Deed complexity overview  ·  {len(sub):,} deeds")

    # Bubble chart: x=first_year, y=n_lots, size=n_lots, color=deed_type
    type_colours = {
        "plain":        "#2563EB",
        "child_letter": "#059669",
        "late":         "#D97706",
        "us_consulate": "#7C3AED",
        "other":        "#9CA3AF",
    }

    fig_ov = go.Figure()
    for dtype, grp in sub.groupby("deed_type"):
        fig_ov.add_trace(go.Scatter(
            x=grp["first_year"],
            y=grp["n_lots"],
            mode="markers",
            name=dtype,
            marker=dict(
                size=grp["n_lots"] * 6 + 4,
                color=type_colours.get(dtype, "#9CA3AF"),
                opacity=0.65,
                line=dict(width=0.5, color="white"),
            ),
            customdata=grp[["deed_id_normalized", "lots", "n_owner_transfers", "last_year"]].values,
            hovertemplate=(
                "<b>Deed %{customdata[0]}</b><br>"
                "Lots: %{y}  ·  %{x}–%{customdata[3]}<br>"
                "Lots list: %{customdata[1]}<br>"
                "Owner transfers: %{customdata[2]}<extra></extra>"
            ),
        ))

    fig_ov.update_layout(
        xaxis_title="First survey year",
        yaxis_title="Number of cadastral lots",
        height=420,
        margin=dict(t=20, b=40),
        legend_title="Deed type",
        xaxis=dict(type="category"),
    )
    st.plotly_chart(fig_ov, use_container_width=True)

    st.markdown("---")
    st.subheader("Deed table")
    show_cols = ["deed_id_normalized", "deed_type", "district", "n_lots", "lots",
                 "first_year", "last_year", "n_owner_transfers", "is_split", "is_transfer"]
    st.dataframe(
        sub[show_cols].sort_values("n_lots", ascending=False).reset_index(drop=True),
        use_container_width=True, height=380,
    )
    csv = sub[show_cols].to_csv(index=False).encode()
    st.download_button("⬇️  Download filtered deed list", csv,
                       "is_deed_overview.csv", "text/csv")

# ══════════════════════════════════════════════════════════════════════════════
# SINGLE DEED MODE
# ══════════════════════════════════════════════════════════════════════════════
else:
    st.sidebar.markdown("**Select deed**")

    # Sort numerically where possible so "59" appears before "159", "10159", etc.
    def sort_key(d):
        try: return (0, int(d))
        except ValueError: return (1, d)
    deed_ids = sorted(deed_df["deed_id_normalized"].astype(str).tolist(), key=sort_key)

    deed_search = st.sidebar.text_input("Deed ID (type to search)", placeholder="e.g. 59")

    if deed_search:
        # Exact match first, then partial matches
        exact   = [d for d in deed_ids if d == deed_search]
        partial = [d for d in deed_ids if deed_search.lower() in d.lower() and d != deed_search]
        matches = exact + partial
    else:
        matches = deed_ids

    if not matches:
        st.warning("No deed found matching that ID.")
        st.stop()

    selected_deed = st.sidebar.selectbox("Matching deeds", matches)

    # ── Deed metadata ──────────────────────────────────────────────────────────
    deed_meta = deed_df[deed_df["deed_id_normalized"] == selected_deed].iloc[0]
    lots_in_deed = lot_df[lot_df["deed_id_normalized"] == selected_deed].copy()
    raw_in_deed  = raw_df[raw_df["deed_id_normalized"] == selected_deed].sort_values("year")

    m1, m2, m3, m4, m5 = st.columns(5)
    m1.metric("Deed ID",         selected_deed)
    m2.metric("Deed type",       deed_meta["deed_type"])
    m3.metric("District",        deed_meta.get("district", "—"))
    m4.metric("Cadastral lots",  int(deed_meta["n_lots"]))
    m5.metric("Ownership transfers", int(deed_meta["n_owner_transfers"]))

    st.markdown("---")
    col_graph, col_table = st.columns([3, 2])

    # ── Build network ──────────────────────────────────────────────────────────
    with col_graph:
        st.subheader("Genealogy network")

        G = nx.DiGraph()

        # Deed root node
        G.add_node(
            f"deed_{selected_deed}",
            node_type="deed",
            label=f"Deed {selected_deed}",
            deed_type=deed_meta["deed_type"],
        )

        # Lot nodes and edges
        for _, row in lots_in_deed.iterrows():
            lot_id = str(row["cadastre"])
            node_id = f"lot_{lot_id}"
            transferred = row["n_owner_transfers"] > 0
            G.add_node(
                node_id,
                node_type="lot",
                label=lot_id,
                transferred=transferred,
                owner_first=str(row["owner_first"]),
                owner_last=str(row["owner_last"]),
                owner_seq=str(row["owner_sequence"]),
                first_year=int(row["first_year"]),
                last_year=int(row["last_year"]),
                n_surveys=int(row["n_surveys"]),
                area_first=row["area_first"],
                area_last=row["area_last"],
            )
            G.add_edge(f"deed_{selected_deed}", node_id,
                       first_year=int(row["first_year"]))

        # Layout: star if small, spring if many lots
        n_lots = deed_meta["n_lots"]
        if n_lots <= 12:
            # Manual radial: deed at centre, lots on circle
            pos = {f"deed_{selected_deed}": (0, 0)}
            for i, node in enumerate(
                [n for n in G.nodes if n.startswith("lot_")]
            ):
                angle = 2 * math.pi * i / max(n_lots, 1)
                pos[node] = (math.cos(angle), math.sin(angle))
        else:
            pos = nx.spring_layout(G, seed=42, k=2.0)

        # Build Plotly traces
        # Edges
        edge_x, edge_y = [], []
        mid_x, mid_y, edge_labels = [], [], []
        for u, v, data in G.edges(data=True):
            x0, y0 = pos[u];  x1, y1 = pos[v]
            edge_x += [x0, x1, None]
            edge_y += [y0, y1, None]
            mid_x.append((x0 + x1) / 2)
            mid_y.append((y0 + y1) / 2)
            edge_labels.append(str(data.get("first_year", "")))

        edge_trace = go.Scatter(
            x=edge_x, y=edge_y, mode="lines",
            line=dict(width=1.5, color="#CBD5E1"),
            hoverinfo="none",
        )
        edge_label_trace = go.Scatter(
            x=mid_x, y=mid_y, mode="text",
            text=edge_labels,
            textfont=dict(size=9, color="#6B7280"),
            hoverinfo="none",
        )

        # Nodes
        deed_nodes  = [n for n in G.nodes if G.nodes[n]["node_type"] == "deed"]
        lot_nodes   = [n for n in G.nodes if G.nodes[n]["node_type"] == "lot"]

        # Deed node
        deed_node_trace = go.Scatter(
            x=[pos[n][0] for n in deed_nodes],
            y=[pos[n][1] for n in deed_nodes],
            mode="markers+text",
            text=[G.nodes[n]["label"] for n in deed_nodes],
            textposition="top center",
            textfont=dict(size=12, color="#1E40AF"),
            marker=dict(size=28, color="#2563EB",
                        line=dict(width=2, color="white")),
            hoverinfo="text",
            hovertext=[f"<b>Deed {selected_deed}</b><br>Type: {deed_meta['deed_type']}<br>"
                       f"District: {deed_meta.get('district', '—')}<br>"
                       f"Lots: {int(deed_meta['n_lots'])}<br>"
                       f"Years: {int(deed_meta['first_year'])}–{int(deed_meta['last_year'])}"],
            name="Title deed",
        )

        # Lot nodes – colour by transfer status
        lot_colours = ["#D97706" if G.nodes[n]["transferred"] else "#059669"
                       for n in lot_nodes]
        lot_hover = []
        for n in lot_nodes:
            d = G.nodes[n]
            tip = (f"<b>Lot {d['label']}</b><br>"
                   f"Years: {d['first_year']}–{d['last_year']} ({d['n_surveys']} surveys)<br>"
                   f"Owner(s): {d['owner_seq']}<br>"
                   f"Area first/last: {d['area_first']:.3f} / {d['area_last']:.3f} mu")
            lot_hover.append(tip)

        lot_node_trace = go.Scatter(
            x=[pos[n][0] for n in lot_nodes],
            y=[pos[n][1] for n in lot_nodes],
            mode="markers+text",
            text=[G.nodes[n]["label"] for n in lot_nodes],
            textposition="bottom center",
            textfont=dict(size=10, color="#374151"),
            marker=dict(size=18, color=lot_colours,
                        line=dict(width=1.5, color="white")),
            hoverinfo="text",
            hovertext=lot_hover,
            name="Cadastral lot",
        )

        fig_net = go.Figure(
            data=[edge_trace, edge_label_trace, deed_node_trace, lot_node_trace],
            layout=go.Layout(
                showlegend=True,
                hovermode="closest",
                height=480,
                margin=dict(t=20, b=20, l=20, r=20),
                xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
                yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
                legend=dict(
                    itemsizing="constant",
                    orientation="h",
                    y=-0.05,
                ),
                annotations=[
                    dict(text="Edge label = first survey year lot appears under this deed",
                         x=0, y=-0.12, xref="paper", yref="paper",
                         showarrow=False, font=dict(size=10, color="#9CA3AF"))
                ]
            ),
        )
        # Colour legend patches
        fig_net.add_trace(go.Scatter(
            x=[None], y=[None], mode="markers",
            marker=dict(size=12, color="#059669"),
            name="Stable ownership",
        ))
        fig_net.add_trace(go.Scatter(
            x=[None], y=[None], mode="markers",
            marker=dict(size=12, color="#D97706"),
            name="Ownership transferred",
        ))

        st.plotly_chart(fig_net, use_container_width=True)

    # ── Ownership timeline table ───────────────────────────────────────────────
    with col_table:
        st.subheader("Lot timeline")
        timeline = (raw_in_deed[["year", "cadastre", "name_owner_normalized",
                                  "total_area_in_mu", "value_per_area_unit"]]
                    .rename(columns={
                        "year": "Year",
                        "cadastre": "Lot",
                        "name_owner_normalized": "Owner",
                        "total_area_in_mu": "Area (mu)",
                        "value_per_area_unit": "Value/mu",
                    })
                    .sort_values(["Lot", "Year"])
                    .reset_index(drop=True))

        st.dataframe(timeline, use_container_width=True, height=440)
        csv2 = timeline.to_csv(index=False).encode()
        st.download_button(
            f"⬇️  Download deed {selected_deed} timeline",
            csv2, f"is_deed_{selected_deed}_timeline.csv", "text/csv",
        )
