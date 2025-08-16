# main.py
import traceback
from typing import Dict
import streamlit as st
import pandas as pd
import plotly.express as px
import calendar

from database import fetch_data, execute_query, load_vehicle_class_fixture
from queries import (
    CREATE_DROPDOWN_TABLE,
    CREATE_MANUFACTURE_DATA_TABLE,
    CREATE_VEHICLE_DATA_TABLE,
)

# If you want buttons that call your scrapers, keep these imports.
# They’re used by the sidebar actions.
from scrapper import (
    scrape_vehicle_data,
    store_vehicle_data,
    get_manufacture_data,
    store_manufacturer_data,
)

# -------------------------
# Page & style
# -------------------------
st.set_page_config(
    page_title="Vehicle Registration Dashboard",
    page_icon="🚗",
    layout="wide",
)

# Gentle CSS polish for “cards” feel
st.markdown(
    """
    <style>
      .metric-card {
        padding: 16px;
        border-radius: 16px;
        border: 1px solid rgba(0,0,0,0.06);
        box-shadow: 0 2px 10px rgba(0,0,0,0.04);
        color: #000000;
      }
      .section {
        padding: 16px 18px;
        background: #ffffff;
        border-radius: 16px;
        border: 1px solid rgba(0,0,0,0.06);
        box-shadow: 0 2px 10px rgba(0,0,0,0.04);
      }
    </style>
    """,
    unsafe_allow_html=True,
)

# -------------------------
# Table creation (idempotent)
# -------------------------
def create_tables():
    execute_query(CREATE_DROPDOWN_TABLE)
    execute_query(CREATE_MANUFACTURE_DATA_TABLE)
    execute_query(CREATE_VEHICLE_DATA_TABLE)

# -------------------------
# Year mapping helpers
# Your DB stores an integer year_id (e.g., 1, 2). Map to real years.
# -------------------------
YEAR_ENUM: Dict[int, int] = {1: 2024, 2: 2025}
YEAR_ENUM_INV: Dict[int, int] = {v: k for k, v in YEAR_ENUM.items()}  # {2024:1, 2025:2}

def id_to_year(year_id: int) -> int:
    """Map stored year_id -> actual year (e.g., 1 -> 2024)."""
    return YEAR_ENUM.get(int(year_id), year_id)

# -------------------------
# Data loading
# -------------------------
@st.cache_data(show_spinner=False)
def load_dashboard_data() -> pd.DataFrame:
    """
    Join manufacturer + vehicle class so we can show:
      - per-category aggregates
      - per-manufacturer aggregates
      - trends and growth
    NOTE: We’ll take manufacturer counts (md.count) and join a vehicle class row
          for the same month/year to attribute a "category" label for slicing.
    """
    query = """
        SELECT 
            md.year AS year_id,              -- stored id (1/2)
            md.month,
            d_manu.value AS manufacturer,
            d_class.value AS category,
            md.count AS registrations,
            STR_TO_DATE(CONCAT(
                CASE md.year WHEN 1 THEN '2024' WHEN 2 THEN '2025' END,
                '-',
                LPAD(md.month, 2, '0'),
                '-01'
            ), '%Y-%m-%d') AS date
        FROM manufacture_data md
        JOIN dropdown d_manu ON md.manufacturer = d_manu.id
        JOIN vehicle_data vd ON vd.month = md.month AND vd.year = md.year
        JOIN dropdown d_class ON vd.vehicle_class = d_class.id
    """
    df = fetch_data(query)
    if df.empty:
        return df

    # Ensure proper dtypes
    df["date"] = pd.to_datetime(df["date"])
    df["month"] = pd.to_numeric(df["month"], errors="coerce")
    df["registrations"] = pd.to_numeric(df["registrations"], errors="coerce").fillna(0).astype(int)
    df["year"] = df["year_id"].apply(id_to_year)  # actual years for display, grouping, growth
    df["quarter"] = ((df["month"] - 1) // 3 + 1).astype(int)
    df["category"] = df["category"].astype(str).str.strip()
    df["manufacturer"] = df["manufacturer"].astype(str).str.strip()

    return df

# -------------------------
# Growth utilities in Pandas
# -------------------------
def yoy_growth_by_category(df: pd.DataFrame) -> pd.DataFrame:
    tmp = df.groupby(["category", "year"], as_index=False)["registrations"].sum()
    tmp = tmp.sort_values(["category", "year"])
    tmp["growth"] = tmp.groupby("category")["registrations"].pct_change() * 100

    # Replace inf with NaN (safe for display) and round for better readability
    tmp["growth"].replace([pd.NA, pd.NaT, float("inf"), -float("inf")], pd.NA, inplace=True)
    tmp["growth"] = tmp["growth"].astype("Float64")  # pandas nullable float

    return tmp

def yoy_growth_by_manufacturer(df: pd.DataFrame) -> pd.DataFrame:
    tmp = df.groupby(["manufacturer", "year"], as_index=False)["registrations"].sum()
    tmp["growth"] = (
        tmp.sort_values(["manufacturer", "year"])
           .groupby("manufacturer")["registrations"]
           .pct_change() * 100
    )
    return tmp

def qoq_growth_by_category(df: pd.DataFrame) -> pd.DataFrame:
    tmp = df.groupby(["category", "year", "quarter"], as_index=False)["registrations"].sum()
    tmp["growth"] = (
        tmp.sort_values(["category", "year", "quarter"])
           .groupby("category")["registrations"]
           .pct_change() * 100
    )
    return tmp

def qoq_growth_by_manufacturer(df: pd.DataFrame) -> pd.DataFrame:
    tmp = df.groupby(["manufacturer", "year", "quarter"], as_index=False)["registrations"].sum()
    tmp["growth"] = (
        tmp.sort_values(["manufacturer", "year", "quarter"])
           .groupby("manufacturer")["registrations"]
           .pct_change() * 100
    )
    return tmp

# -------------------------
# UI
# -------------------------
def month_num_to_name(num: int):
    return calendar.month_abbr[int(num)]

def main():
    # Ensure schema exists
    create_tables()

    st.title("🚗 Vehicle Registration Dashboard")
    st.caption("Investor-focused insights on vehicle registrations (type-wise & manufacturer-wise).")

    # ---------- Sidebar actions ----------
    with st.sidebar:
        st.header("Data actions")
        if st.button("Scrape Vehicle Data"):
            try:
                with st.spinner("Scraping vehicle type data & writing to DB..."):
                    vehicle_data = scrape_vehicle_data()
                    store_vehicle_data(vehicle_data)
                st.success("Vehicle data updated.")
                st.cache_data.clear()
            except Exception as e:
                st.error(f"Vehicle scraping failed: {e}")
                # print(traceback.format_exc())

        if st.button("Scrape Manufacturer Data"):
            try:
                with st.spinner("Scraping manufacturer data & writing to DB..."):
                    manufacturer_data = get_manufacture_data()
                    store_manufacturer_data(manufacturer_data)
                st.success("Manufacturer data updated.")
                st.cache_data.clear()
            except Exception as e:
                st.error(f"Manufacturer scraping failed: {e}")
                # print(traceback.format_exc())

    # ---------- Load data ----------
    with st.spinner("Loading data and preparing dashboard..."):
        df = load_dashboard_data()
        if df.empty:
            st.warning("No data found. Use the sidebar to scrape first.")
            return

        # ---------- Filters ----------
        st.sidebar.header("Filters")

        min_date = pd.to_datetime(df["date"].min())
        max_date = pd.to_datetime(df["date"].max())

        raw_date_range = st.sidebar.date_input(
            "Date Range",
            value=[min_date.date(), max_date.date()],
            min_value=min_date.date(),
            max_value=max_date.date(),
        )

        # Normalize selection to pd.Timestamp
        if isinstance(raw_date_range, (list, tuple)) and len(raw_date_range) == 2:
            start_date = pd.Timestamp(raw_date_range[0])
            end_date = pd.Timestamp(raw_date_range[1])
        else:
            start_date = pd.Timestamp(raw_date_range)
            end_date = start_date

        all_categories = sorted(df["category"].dropna().unique())
        all_manufacturers = sorted(df["manufacturer"].dropna().unique())

        categories = st.sidebar.multiselect(
            "Vehicle Categories",
            options=all_categories,
            default=all_categories,
        )
        manufacturers = st.sidebar.multiselect(
            "Manufacturers",
            options=all_manufacturers,
            default=all_manufacturers,
        )

        # ---------- Apply filters (use only Timestamps to avoid type issues) ----------
        mask = (
            (df["date"] >= start_date)
            & (df["date"] <= end_date)
            & (df["category"].isin(categories))
            & (df["manufacturer"].isin(manufacturers))
        )
        filtered_df = df.loc[mask].copy()

        if filtered_df.empty:
            st.info("No rows match your filters.")
            return

        # ---------- KPI row ----------
        total_reg = int(filtered_df["registrations"].sum())
        # print(total_reg,"ddfe")
        yoy_cat = yoy_growth_by_category(filtered_df)
        latest_year = filtered_df["year"].max()
        prev_year = filtered_df["year"].min() if latest_year == filtered_df["year"].min() else latest_year - 1

        overall_yoy = None
        try:
            total_by_year = filtered_df.groupby("year")["registrations"].sum().sort_index()
            overall_yoy = (total_by_year.loc[latest_year] - total_by_year.loc[prev_year]) / total_by_year.loc[prev_year] * 100
        except Exception:
            overall_yoy = None

        top_mfg = (
            filtered_df.groupby("manufacturer")["registrations"]
            .sum()
            .sort_values(ascending=False)
            .index[0]
        )

        k1, k2, k3 = st.columns(3)
        with k1:
            st.markdown(f"<div class='metric-card'><h3>Total Registrations</h3><h2>{total_reg:,}</h2></div>", unsafe_allow_html=True)
        with k2:
            yoy_txt = f"{overall_yoy:.2f}%" if overall_yoy is not None else "–"
            st.markdown(f"<div class='metric-card'><h3>Overall YoY</h3><h2>{yoy_txt}</h2></div>", unsafe_allow_html=True)
        with k3:
            st.markdown(f"<div class='metric-card'><h3>Top Manufacturer</h3><h2>{top_mfg}</h2></div>", unsafe_allow_html=True)

        # st.markdown("")

        # ---------- Growth Analysis ----------
        st.subheader("Growth Analysis")

        # YoY — Category
        yoy_cat_pivot = (
            yoy_cat.pivot(index="category", columns="year", values="growth")
            .sort_index(axis=1)  # columns sorted by year
        )
        with st.container():
            # st.markdown("<div class='section'>", unsafe_allow_html=True)
            st.markdown("**YoY Growth by Vehicle Category**")
            st.dataframe(yoy_cat_pivot.style.format("{:.2f}%"))
            fig = px.bar(
                yoy_cat.dropna(subset=["growth"]),
                x="year", y="growth", color="category",
                barmode="group", title="YoY Growth by Vehicle Category (%)"
            )
            st.plotly_chart(fig, use_container_width=True)
            st.markdown("</div>", unsafe_allow_html=True)

        # YoY — Manufacturer
        yoy_mfg = yoy_growth_by_manufacturer(filtered_df)
        yoy_mfg_pivot = yoy_mfg.pivot(index="manufacturer", columns="year", values="growth").sort_index(axis=1)
        with st.container():
            # st.markdown("<div class='section'>", unsafe_allow_html=True)
            st.markdown("**YoY Growth by Manufacturer**")
            st.dataframe(yoy_mfg_pivot.style.format("{:.2f}%"))
            fig = px.bar(
                yoy_mfg.dropna(subset=["growth"]),
                x="year", y="growth", color="manufacturer",
                barmode="group", title="YoY Growth by Manufacturer (%)"
            )
            st.plotly_chart(fig, use_container_width=True)
            st.markdown("</div>", unsafe_allow_html=True)

        # QoQ — Category
        qoq_cat = qoq_growth_by_category(filtered_df)
        qoq_cat["YQ"] = qoq_cat["year"].astype(str) + " Q" + qoq_cat["quarter"].astype(str)
        qoq_cat_pv = qoq_cat.pivot(index="category", columns="YQ", values="growth")
        with st.container():
            # st.markdown("<div class='section'>", unsafe_allow_html=True)
            st.markdown("**QoQ Growth by Vehicle Category**")
            st.dataframe(qoq_cat_pv.style.format("{:.2f}%"))
            fig = px.line(
                qoq_cat.dropna(subset=["growth"]).sort_values(["category", "year", "quarter"]),
                x="YQ", y="growth", color="category",
                markers=True, title="QoQ Growth by Vehicle Category (%)"
            )
            st.plotly_chart(fig, use_container_width=True)
            st.markdown("</div>", unsafe_allow_html=True)

        # QoQ — Manufacturer
        qoq_mfg = qoq_growth_by_manufacturer(filtered_df)
        qoq_mfg["YQ"] = qoq_mfg["year"].astype(str) + " Q" + qoq_mfg["quarter"].astype(str)
        qoq_mfg_pv = qoq_mfg.pivot(index="manufacturer", columns="YQ", values="growth")
        with st.container():
            # st.markdown("<div class='section'>", unsafe_allow_html=True)
            st.markdown("**QoQ Growth by Manufacturer**")
            st.dataframe(qoq_mfg_pv.style.format("{:.2f}%"))
            fig = px.line(
                qoq_mfg.dropna(subset=["growth"]).sort_values(["manufacturer", "year", "quarter"]),
                x="YQ", y="growth", color="manufacturer",
                markers=True, title="QoQ Growth by Manufacturer (%)"
            )
            st.plotly_chart(fig, use_container_width=True)
            st.markdown("</div>", unsafe_allow_html=True)

        # ---------- Trends ----------
        st.subheader("Registration Trends")

        # Fill missing months per category so lines don’t “drop out”
        all_categories = sorted(df["category"].unique())

        trend = (
            filtered_df.groupby(["date", "category"], as_index=False)["registrations"].sum()
        )

        # Pivot and reindex columns to include all categories
        # Ensure category names are clean
        filtered_df["category"] = filtered_df["category"].str.strip()

        # All possible categories
        all_categories = sorted(df["category"].str.strip().unique())

        # Aggregate registrations by date & category
        trend = (
            filtered_df.groupby(["date", "category"], as_index=False)["registrations"].sum()
        )

        # Fill missing category-date combos with 0
        trend_full = (
            trend.pivot(index="date", columns="category", values="registrations")
            .reindex(columns=all_categories)  # include all categories
            .fillna(0)
            .reset_index()
        )

        # Melt for plotting
        trend_melted = trend_full.melt(id_vars="date", var_name="category", value_name="registrations")

        fig = px.line(
            trend_melted,
            x="date",
            y="registrations",
            color="category",
            title="Monthly Registration Trends"
        )

        # Show zero-value lines
        fig.update_traces(connectgaps=True)

        st.plotly_chart(fig, use_container_width=True)

        # ---------- Manufacturer performance ----------
        st.subheader("Manufacturer Performance")

        mfg_data = (
            filtered_df.groupby(["manufacturer", "category"], as_index=False)["registrations"].sum()
        )

        # Full-width bar (less cramped than 2 columns)
        fig = px.bar(
            mfg_data.sort_values("registrations", ascending=False),
            x="manufacturer", y="registrations", color="category",
            title="Registrations by Manufacturer"
        )
        fig.update_layout(xaxis={'categoryorder':'total descending'})
        st.plotly_chart(fig, use_container_width=True)

        # Market Share (Top 5 + Others)
        # st.markdown("<div class='section'>", unsafe_allow_html=True)
        st.markdown("**Market Share Distribution (Top 5 + Others)**")
        mfg_totals = filtered_df.groupby("manufacturer", as_index=False)["registrations"].sum()
        top_5 = mfg_totals.sort_values("registrations", ascending=False).head(5)
        others_sum = mfg_totals["registrations"].sum() - top_5["registrations"].sum()
        share_df = pd.concat(
            [
                top_5,
                pd.DataFrame([{"manufacturer": "Others", "registrations": others_sum}]),
            ],
            ignore_index=True,
        )
        fig = px.pie(
            share_df,
            names="manufacturer",
            values="registrations",
            title="Market Share (Selected Range)"
        )
        st.plotly_chart(fig, use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)

        # ---------- Data Download & Raw Table ----------
        with st.expander("Download filtered data"):
            csv = filtered_df.to_csv(index=False).encode("utf-8")
            st.download_button("Download CSV", data=csv, file_name="filtered_registrations.csv", mime="text/csv")

        with st.expander("View raw joined table"):
            st.dataframe(filtered_df.sort_values(["date", "manufacturer", "category"]))

        # ---------- Insights ----------
        st.subheader("Investor Insights")
        st.markdown("""
        - **Momentum pockets**: Identify categories showing consistent QoQ acceleration.
        - **Share shifts**: Use the Top-5 + Others pie to spot concentration moves.
        - **Seasonality**: The line chart makes festive/quarter-end effects visible.
        """)

if __name__ == "__main__":
    # Ensure dropdown fixture (e.g., VEHICLE CLASS) is loaded once
    load_vehicle_class_fixture()
    main()
