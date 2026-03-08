"""
Shanghai Cadastre Data Explorer
Streamlit dashboard for exploring Shanghai foreign settlement cadastral data (1853–1941).
Run with:  streamlit run cadastre_dashboard.py
"""

import os
import functools
import operator
import pandas as pd
import streamlit as st
import plotly.express as px

# ── Page config ────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Shanghai Cadastre Explorer",
    page_icon="🏙️",
    layout="wide",
)

# ── Data loading ───────────────────────────────────────────────────────────────
DATA_FILE = os.path.join(os.path.dirname(__file__), "Shanghai_cadastre_norm.xlsx")

@st.cache_data(show_spinner="Loading cadastre data …")
def load_data():
    df = pd.read_excel(DATA_FILE)
    df = df.rename(columns={"Onwnership_Status": "Ownership_Status"})
    # Ensure numeric columns are not stored as mixed text/number types
    for col in ("total_area_in_mu", "value_per_area_unit", "total_value"):
        df[col] = pd.to_numeric(df[col], errors="coerce")
    return df

df_full = load_data()

# ── Helper: compact scrolling multiselect (empty = all pass through) ──────────
def scrolling_filter(label, col, options):
    """
    Compact multiselect with no default selection.
    Empty = no filter applied (all rows, including NaN, pass through).
    When items are selected, only rows matching those values are kept.
    """
    sel = st.sidebar.multiselect(label, options, default=[],
                                 placeholder="All (leave empty to include all)")
    return sel  # empty list means "no filter"

# ── Sidebar – filters ──────────────────────────────────────────────────────────
st.sidebar.title("🔍 Filters")
st.sidebar.caption(f"Full dataset: {len(df_full):,} lot-year observations")

df = df_full.copy()

# 1. Year – From / To scrolling selectors
st.sidebar.markdown("**Year**")
all_years = sorted(df_full["year"].dropna().unique().tolist())
col_f, col_t = st.sidebar.columns(2)
with col_f:
    year_from = st.selectbox("From", all_years, index=0)
with col_t:
    year_to = st.selectbox("To", all_years, index=len(all_years) - 1)

years_in_range = [y for y in all_years if year_from <= y <= year_to]
df = df[df["year"].isin(years_in_range)]

# 2. District – French Concession first, International Settlement second, then individual IS districts
IS_DISTRICTS = sorted([d for d in df_full["District"].dropna().unique()
                        if d != "French concession"])
district_options = ["French concession", "International Settlement"] + IS_DISTRICTS
sel_districts = scrolling_filter("District", "District", district_options)
if sel_districts:
    # Expand "International Settlement" virtual entry into its constituent districts
    resolved = []
    for d in sel_districts:
        if d == "International Settlement":
            resolved.extend(IS_DISTRICTS)
        else:
            resolved.append(d)
    df = df[df["District"].isin(resolved)]

# 3. Ownership Status
status_options = sorted(df_full["Ownership_Status"].dropna().unique().tolist())
sel_status = scrolling_filter("Ownership Status", "Ownership_Status", status_options)
if sel_status:
    df = df[df["Ownership_Status"].isin(sel_status)]

# 4. Ownership Type (blank = individual, passes through when empty)
type_options = ["(Individual / blank)"] + sorted(df_full["Ownership_Type"].dropna().unique().tolist())
sel_types = scrolling_filter("Ownership Type", "Ownership_Type", type_options)
if sel_types:
    masks = []
    if "(Individual / blank)" in sel_types:
        masks.append(df["Ownership_Type"].isna())
    explicit = [t for t in sel_types if t != "(Individual / blank)"]
    if explicit:
        masks.append(df["Ownership_Type"].isin(explicit))
    df = df[functools.reduce(operator.or_, masks)]

# 5. Owner Nationality
sel_nat = scrolling_filter("Owner Nationality", "Owner_Nationality",
                           ["Chinese", "Japanese", "Other"])
if sel_nat:
    df = df[df["Owner_Nationality"].isin(sel_nat)]

# 6. Gender – single checkbox
st.sidebar.markdown("**Gender**")
female_only = st.sidebar.checkbox("Female / co-owner female only", value=False)
if female_only:
    df = df[df["Gender"] == "Female"]

# 7. Numeric range sliders
st.sidebar.markdown("---")
st.sidebar.markdown("**Numeric ranges**")

def range_slider(label, col, fmt="%.3f"):
    vmin = float(df_full[col].min())
    vmax = float(df_full[col].max())
    if vmin == vmax:
        return vmin, vmax
    return st.sidebar.slider(label, vmin, vmax, (vmin, vmax), format=fmt)

area_min, area_max = range_slider("Total area (mu)", "total_area_in_mu", fmt="%.3f")
area_def = (float(df_full["total_area_in_mu"].min()), float(df_full["total_area_in_mu"].max()))
if (area_min, area_max) != area_def:
    df = df[df["total_area_in_mu"].between(area_min, area_max)]

val_min, val_max = range_slider("Value per area unit (Tael)", "value_per_area_unit", fmt="%.0f")
val_def = (float(df_full["value_per_area_unit"].min()), float(df_full["value_per_area_unit"].max()))
if (val_min, val_max) != val_def:
    df = df[df["value_per_area_unit"].between(val_min, val_max) | df["value_per_area_unit"].isna()]

tv_min, tv_max = range_slider("Total value (Tael)", "total_value", fmt="%.0f")
tv_def = (float(df_full["total_value"].min()), float(df_full["total_value"].max()))
if (tv_min, tv_max) != tv_def:
    df = df[df["total_value"].between(tv_min, tv_max) | df["total_value"].isna()]

# 8. Text searches
st.sidebar.markdown("---")
st.sidebar.markdown("**Text search**")

name_q = st.sidebar.text_input("Owner name (normalized)", placeholder="e.g. Sassoon")
if name_q:
    df = df[df["name_owner_normalized"].str.contains(name_q, case=False, na=False)]

cadastre_q = st.sidebar.text_input("Cadastre lot number", placeholder="e.g. 100")
if cadastre_q:
    df = df[df["cadastre"].astype(str).str.contains(cadastre_q, case=False, na=False)]

conlot_q = st.sidebar.text_input("Consular lot identifier", placeholder="e.g. A-12")
if conlot_q:
    df = df[df["consular_lot_identifier"].astype(str).str.contains(conlot_q, case=False, na=False)]

constit_q = st.sidebar.text_input("Consular title", placeholder="e.g. B-5")
if constit_q:
    df = df[df["consular_title"].astype(str).str.contains(constit_q, case=False, na=False)]

# ── Main area ──────────────────────────────────────────────────────────────────
st.title("🏙️ Shanghai Cadastre Data Explorer")
st.caption("Foreign settlements · 1853–1941 · Values in Customs Tael")

# ── KPI row ────────────────────────────────────────────────────────────────────
k1, k2, k3, k4, k5, k6 = st.columns(6)
k1.metric("Lot-year observations", f"{len(df):,}")
k2.metric("Unique lots (cadastre)", f"{df['cadastre'].nunique():,}",
          help="Each lot can appear in multiple survey years")
k3.metric("Unique owners", f"{df['name_owner_normalized'].nunique():,}")
k4.metric("Avg area (mu)", f"{df['total_area_in_mu'].mean():.3f}" if len(df) else "—")

df_val = df[~df["year"].isin([1853, 1864])]
k5.metric("Avg value/mu (Tael)", f"{df_val['value_per_area_unit'].mean():,.0f}" if len(df_val) else "—",
          help="Excludes 1853 & 1864 (rent values, not assessed)")
k6.metric("Total assessed value", f"{df_val['total_value'].sum():,.0f}" if len(df_val) else "—",
          help="Excludes 1853 & 1864")

st.markdown("---")

# ── Charts ─────────────────────────────────────────────────────────────────────
col_left, col_right = st.columns(2)

# Chart 1 – Lots per survey year
with col_left:
    st.subheader("Lots per survey year")
    if len(df):
        year_counts = df.groupby("year").size().reset_index(name="count")
        year_counts["year"] = year_counts["year"].astype(str)
        fig1 = px.bar(year_counts, x="year", y="count",
                      labels={"year": "Survey year", "count": "Lot-year observations"},
                      color_discrete_sequence=["#2563EB"])
        fig1.update_layout(margin=dict(t=10, b=10), height=300,
                           xaxis=dict(type="category"))
        st.plotly_chart(fig1, use_container_width=True)
    else:
        st.info("No data matches current filters.")

# Chart 2 – Mean value per mu by year (excluding 1853/1864)
with col_right:
    st.subheader("Mean assessed value per mu by year")
    st.caption("1853 & 1864 excluded — those figures are annual rent, not assessed value")
    if len(df_val):
        val_by_year = (df_val.groupby("year")["value_per_area_unit"]
                       .mean().reset_index()
                       .rename(columns={"value_per_area_unit": "mean_value"}))
        val_by_year["year"] = val_by_year["year"].astype(str)
        fig2 = px.line(val_by_year, x="year", y="mean_value", markers=True,
                       labels={"year": "Survey year", "mean_value": "Mean value/mu (Tael)"},
                       color_discrete_sequence=["#DC2626"])
        fig2.update_layout(margin=dict(t=10, b=10), height=300,
                           xaxis=dict(type="category"))
        st.plotly_chart(fig2, use_container_width=True)
    else:
        st.info("No data (outside 1853/1864) matches current filters.")

col_left2, col_right2 = st.columns(2)

# Chart 3 – Lots by district
with col_left2:
    st.subheader("Lots by district")
    if len(df):
        dist_counts = df.groupby("District", dropna=False).size().reset_index(name="count")
        dist_counts["District"] = dist_counts["District"].fillna("(unknown)")
        fig3 = px.bar(dist_counts.sort_values("count", ascending=True),
                      x="count", y="District", orientation="h",
                      labels={"count": "Lot-year observations", "District": ""},
                      color_discrete_sequence=["#059669"])
        fig3.update_layout(margin=dict(t=10, b=10), height=300)
        st.plotly_chart(fig3, use_container_width=True)
    else:
        st.info("No data matches current filters.")

# Chart 4 – Ownership status breakdown
with col_right2:
    st.subheader("Ownership status breakdown")
    if len(df):
        os_counts = df.groupby("Ownership_Status", dropna=False).size().reset_index(name="count")
        os_counts["Ownership_Status"] = os_counts["Ownership_Status"].fillna("(unknown)")
        fig4 = px.pie(os_counts, names="Ownership_Status", values="count",
                      color_discrete_sequence=px.colors.qualitative.Set2)
        fig4.update_layout(margin=dict(t=10, b=10), height=300)
        st.plotly_chart(fig4, use_container_width=True)
    else:
        st.info("No data matches current filters.")

# Chart 5 – Area distribution (histogram)
st.subheader("Distribution of lot area (mu)")
if len(df):
    p99 = df["total_area_in_mu"].quantile(0.99)
    df_hist = df[df["total_area_in_mu"] <= p99]
    fig5 = px.histogram(df_hist, x="total_area_in_mu", nbins=60,
                        labels={"total_area_in_mu": "Area (mu)"},
                        color_discrete_sequence=["#7C3AED"])
    fig5.update_layout(margin=dict(t=10, b=10), height=280, bargap=0.05)
    st.caption(
        f"Showing lots up to {p99:.2f} mu (99th percentile). "
        f"{(df['total_area_in_mu'] > p99).sum():,} outlier(s) hidden."
    )
    st.plotly_chart(fig5, use_container_width=True)

# ── Data table ─────────────────────────────────────────────────────────────────
st.markdown("---")
st.subheader(f"Filtered data  ·  {len(df):,} lot-year observations  ·  {df['cadastre'].nunique():,} unique lots")

display_cols = [
    "year", "cadastre", "name_owner_normalized", "District",
    "Ownership_Status", "Ownership_Type", "Owner_Nationality", "Gender",
    "total_area_in_mu", "value_per_area_unit", "total_value",
    "consular_lot_identifier", "consular_title",
    "name_owner_as_in_source", "source"
]
display_cols = [c for c in display_cols if c in df.columns]

st.dataframe(df[display_cols].reset_index(drop=True), use_container_width=True, height=450)

csv_bytes = df[display_cols].to_csv(index=False).encode("utf-8")
st.download_button(
    label="⬇️  Download filtered data as CSV",
    data=csv_bytes,
    file_name="shanghai_cadastre_filtered.csv",
    mime="text/csv",
)
