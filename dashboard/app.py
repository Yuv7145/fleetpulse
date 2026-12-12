"""
app.py - FleetPulse Streamlit Dashboard
Run:  python -m streamlit run dashboard/app.py
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import os
import sys

ROOT   = os.path.join(os.path.dirname(__file__), "..")
GOLD   = os.path.join(ROOT, "data", "gold")
SILVER = os.path.join(ROOT, "data", "silver")

st.set_page_config(
    page_title="FleetPulse | Fleet Analytics",
    page_icon="🚛",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Auto-run pipeline if gold data is missing ─────────────────────────────────
def run_pipeline_if_needed():
    if not os.path.exists(os.path.join(GOLD, "gold_obt.parquet")):
        with st.spinner("First run — generating data and building pipeline... (takes ~30 seconds)"):
            sys.path.insert(0, os.path.join(ROOT, "pipeline"))
            import generate_data
            generate_data.generate_all()
            from bronze_layer import ingest_bronze
            from silver_layer import run_silver
            from gold_layer   import run_gold
            ingest_bronze()
            run_silver()
            run_gold()
        st.success("Pipeline complete! Loading dashboard...")
        st.rerun()

run_pipeline_if_needed()

# ── Re-add generate_data for Streamlit Cloud (no Kaggle data available) ───────
# generate_data.py is needed on cloud since raw CSVs are not in the repo

@st.cache_data
def load(name, folder=GOLD):
    path = os.path.join(folder, f"{name}.parquet")
    if not os.path.exists(path):
        st.error(f"Data file missing: {path}\nRun: python pipeline/run_pipeline.py")
        st.stop()
    return pd.read_parquet(path)

# Sidebar
st.sidebar.title("🚛 FleetPulse")
st.sidebar.caption("Enterprise Fleet Analytics")
page = st.sidebar.radio("Navigate", [
    "🏠 Fleet Overview",
    "⛽ Fuel Anomalies",
    "🔧 Vehicle Health (MRI)",
    "💰 Cost Intelligence",
    "👤 Driver Scorecard",
])
st.sidebar.markdown("---")
st.sidebar.markdown("**Medallion Layers**")
st.sidebar.markdown("🟫 Bronze  →  🥈 Silver  →  🥇 Gold")
st.sidebar.markdown("---")
st.sidebar.markdown("**Dataset**")
st.sidebar.markdown("Kaggle: Logistics Operations DB")
st.sidebar.markdown("3-Year Trucking Fleet 2022-2024")

# ═══════════════════════════════════════════════════════════════════════════
# PAGE 1 — Fleet Overview
# ═══════════════════════════════════════════════════════════════════════════
if page == "🏠 Fleet Overview":
    st.title("🚛 FleetPulse — Fleet Overview")
    st.caption("Real-time snapshot across all trucks, drivers, and trips (Kaggle Dataset: 3-Year Trucking Operations 2022-2024)")

    obt     = load("gold_obt")
    mri     = load("gold_vehicle_health_mri")
    anom    = load("gold_fuel_anomalies")
    low_mpg = load("gold_low_mpg_trips")
    cpm     = load("gold_cost_per_mile")

    obt["dispatch_date"] = pd.to_datetime(obt["dispatch_date"], errors="coerce")

    total_trips  = len(obt)
    total_trucks = obt["truck_id"].nunique()
    total_miles  = obt["actual_distance_miles"].sum()
    high_risk    = (mri["risk_flag"] == "HIGH RISK / SERVICE REQUIRED").sum()
    fuel_alerts  = len(anom) + len(low_mpg)
    avg_cpm      = cpm["cost_per_mile"].mean()

    c1, c2, c3, c4, c5, c6 = st.columns(6)
    c1.metric("Total Trips",         f"{total_trips:,}")
    c2.metric("Trucks",              f"{total_trucks}")
    c3.metric("Total Miles",         f"{total_miles:,.0f}")
    c4.metric("🔴 High-Risk Trucks", f"{high_risk}")
    c5.metric("⛽ Fuel Alerts",      f"{fuel_alerts:,}")
    c6.metric("Avg Cost/Mile",       f"${avg_cpm:.3f}")

    st.markdown("---")
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Monthly Trip Volume (2022-2024)")
        monthly = (obt.groupby("trip_month").size()
                   .reset_index(name="trips").sort_values("trip_month"))
        fig = px.bar(monthly, x="trip_month", y="trips",
                     color_discrete_sequence=["#1f77b4"])
        fig.update_layout(xaxis_tickangle=-45, height=360)
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.subheader("Trip Status Breakdown")
        status = obt["trip_status"].value_counts().reset_index()
        status.columns = ["status", "count"]
        fig2 = px.pie(status, names="status", values="count",
                      color_discrete_sequence=px.colors.qualitative.Set2)
        fig2.update_layout(height=360)
        st.plotly_chart(fig2, use_container_width=True)

    col3, col4 = st.columns(2)
    with col3:
        st.subheader("Fleet by Truck Status (SCD Type 2 - Current)")
        dim_truck = load("dim_truck", SILVER)
        curr = dim_truck[dim_truck["is_current"] == 1]
        ts = curr["status"].value_counts().reset_index()
        ts.columns = ["status", "count"]
        fig3 = px.bar(ts, x="status", y="count", color="status",
                      color_discrete_map={"Active": "#2ca02c", "Inactive": "#ff7f0e",
                                          "Maintenance": "#d62728", "Retired": "#7f7f7f"})
        st.plotly_chart(fig3, use_container_width=True)

    with col4:
        st.subheader("Average MPG by Truck Make")
        obt["average_mpg"] = pd.to_numeric(obt["average_mpg"], errors="coerce")
        mpg_make = (obt.groupby("make")["average_mpg"].mean()
                    .reset_index().sort_values("average_mpg", ascending=False))
        fig4 = px.bar(mpg_make, x="make", y="average_mpg",
                      color_discrete_sequence=["#17becf"])
        fig4.add_hline(y=5.2, line_dash="dash", line_color="red",
                       annotation_text="5.2 MPG alert threshold")
        st.plotly_chart(fig4, use_container_width=True)

# ═══════════════════════════════════════════════════════════════════════════
# PAGE 2 — Fuel Anomalies
# ═══════════════════════════════════════════════════════════════════════════
elif page == "⛽ Fuel Anomalies":
    st.title("⛽ Fuel Anomaly & Pilferage Detection")
    st.markdown("""
    **Business Rules (from problem statement):**
    - 🔴 Gallons pumped > 300 (exceeds physical dual-tank capacity) → **PILFERAGE ALERT**
    - 🟡 Computed MPG < 5.2 → **LOW EFFICIENCY ALERT** *(dataset min is 5.49, operational warning at < 6.0)*
    - 🟠 Odometer reading < 0 → **NEGATIVE ODOMETER ALERT**
    """)

    anom    = load("gold_fuel_anomalies")
    low_mpg = load("gold_low_mpg_trips")

    pilferage  = (anom["alert_type"] == "OVERFILL_PILFERAGE").sum()
    low_mpg_ct = len(low_mpg)
    est_loss   = anom[anom["alert_type"] == "OVERFILL_PILFERAGE"]["total_cost"].sum() if "total_cost" in anom.columns else 0

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("🚨 Pilferage Alerts", f"{pilferage:,}")
    c2.metric("📉 Low-MPG Trips",    f"{low_mpg_ct:,}")
    c3.metric("Total Fuel Alerts",   f"{pilferage + low_mpg_ct:,}")
    c4.metric("💸 Estimated Loss",   f"${est_loss:,.0f}")

    st.markdown("---")
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Fuel Alert Type Breakdown")
        alert_data = pd.DataFrame({
            "Alert Type": ["Pilferage (gallons>300)", "Low MPG (<6.0)"],
            "Count": [pilferage, low_mpg_ct]
        })
        fig = px.bar(alert_data, x="Alert Type", y="Count", color="Alert Type",
                     color_discrete_sequence=["#d62728", "#ff7f0e"])
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.subheader("MPG Distribution (Computed: Distance / Gallons Used)")
        low_mpg["computed_mpg"] = pd.to_numeric(low_mpg["computed_mpg"], errors="coerce")
        fig2 = px.histogram(low_mpg, x="computed_mpg", nbins=40,
                            color_discrete_sequence=["#1f77b4"],
                            title="Trips with computed MPG < 6.0")
        fig2.add_vline(x=5.2, line_dash="dash", line_color="red",
                       annotation_text="5.2 problem statement threshold")
        fig2.add_vline(x=6.0, line_dash="dot", line_color="orange",
                       annotation_text="6.0 operational warning")
        st.plotly_chart(fig2, use_container_width=True)

    st.subheader("Top Trucks with Low-MPG Trips")
    top_trucks = (low_mpg.groupby("truck_id")
                  .agg(low_mpg_trips=("trip_id", "count"),
                       avg_mpg=("computed_mpg", "mean"))
                  .reset_index()
                  .sort_values("low_mpg_trips", ascending=False)
                  .head(20))
    top_trucks["avg_mpg"] = top_trucks["avg_mpg"].round(2)
    fig3 = px.bar(top_trucks, x="truck_id", y="low_mpg_trips",
                  color_discrete_sequence=["#ff7f0e"])
    st.plotly_chart(fig3, use_container_width=True)

    if len(anom) > 0:
        st.subheader("Pilferage Alert Records (sample)")
        cols_show = [c for c in ["fuel_purchase_id", "truck_id", "driver_id",
                                  "gallons", "total_cost", "alert_type"] if c in anom.columns]
        st.dataframe(anom[cols_show].head(100), use_container_width=True)

# ═══════════════════════════════════════════════════════════════════════════
# PAGE 3 — Vehicle Health MRI
# ═══════════════════════════════════════════════════════════════════════════
elif page == "🔧 Vehicle Health (MRI)":
    st.title("🔧 Vehicle Health — Maintenance Risk Index (MRI)")
    st.markdown("""
    **MRI Formula (from problem statement):**
    ```
    MRI = 0.40 x (Miles Since Last PM / 15,000)
        + 0.35 x (Unscheduled Repairs in 90 Days / 3)
        + 0.25 x Idle Ratio
    ```
    **MRI >= 1.0 → 🔴 HIGH RISK / SERVICE REQUIRED — blocked from dispatch**
    """)

    mri  = load("gold_vehicle_health_mri")
    high = mri[mri["risk_flag"] == "HIGH RISK / SERVICE REQUIRED"]
    ok   = mri[mri["risk_flag"] == "OK"]

    c1, c2, c3 = st.columns(3)
    c1.metric("🔴 High-Risk Trucks", f"{len(high)}")
    c2.metric("🟢 OK Trucks",        f"{len(ok)}")
    c3.metric("Avg MRI Score",       f"{mri['mri_score'].mean():.3f}")

    st.markdown("---")
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("MRI Score Distribution")
        fig = px.histogram(mri, x="mri_score", nbins=40, color="risk_flag",
                           color_discrete_map={
                               "HIGH RISK / SERVICE REQUIRED": "#d62728",
                               "OK": "#2ca02c"})
        fig.add_vline(x=1.0, line_dash="dash", line_color="orange",
                      annotation_text="Dispatch Block (1.0)")
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.subheader("Risk by Truck Make")
        risk_make = mri.groupby(["make", "risk_flag"]).size().reset_index(name="count")
        fig2 = px.bar(risk_make, x="make", y="count", color="risk_flag",
                      color_discrete_map={
                          "HIGH RISK / SERVICE REQUIRED": "#d62728",
                          "OK": "#2ca02c"},
                      barmode="stack")
        st.plotly_chart(fig2, use_container_width=True)

    st.subheader("🔴 High-Risk Trucks — Dispatch Blocked")
    display_cols = [c for c in ["truck_id", "make", "status", "miles_since_last_pm",
                                 "unsched_90d", "idle_ratio", "mri_score", "risk_flag"]
                    if c in mri.columns]
    st.dataframe(high[display_cols].sort_values("mri_score", ascending=False),
                 use_container_width=True)

    st.subheader("Full MRI Leaderboard")
    st.dataframe(mri[display_cols].sort_values("mri_score", ascending=False),
                 use_container_width=True)

# ═══════════════════════════════════════════════════════════════════════════
# PAGE 4 — Cost Intelligence
# ═══════════════════════════════════════════════════════════════════════════
elif page == "💰 Cost Intelligence":
    st.title("💰 Fleet Cost Intelligence — Cost Per Mile")

    cpm   = load("gold_cost_per_mile")
    trips = load("gold_trip_facts")
    route = load("gold_route_profitability")

    cpm_valid = cpm.dropna(subset=["cost_per_mile"])

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Avg Cost/Mile",    f"${cpm_valid['cost_per_mile'].mean():.3f}")
    c2.metric("Total Fuel Cost",  f"${cpm['total_fuel_cost'].sum():,.0f}")
    c3.metric("Total Maint Cost", f"${cpm['total_maint_cost'].sum():,.0f}")
    c4.metric("Total Revenue",    f"${trips['revenue'].sum():,.0f}" if "revenue" in trips.columns else "N/A")

    st.markdown("---")
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Cost Per Mile Distribution")
        fig = px.histogram(cpm_valid, x="cost_per_mile", nbins=40,
                           color_discrete_sequence=["#17becf"])
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.subheader("Fuel vs Maintenance Cost — Top 20 Trucks")
        top20 = cpm_valid.sort_values("total_cost", ascending=False).head(20)
        fig2 = px.bar(top20, x="truck_id",
                      y=["total_fuel_cost", "total_maint_cost"],
                      barmode="stack",
                      labels={"value": "Cost ($)", "variable": "Category"},
                      color_discrete_map={
                          "total_fuel_cost": "#1f77b4",
                          "total_maint_cost": "#ff7f0e"})
        st.plotly_chart(fig2, use_container_width=True)

    st.subheader("Top 15 Most Profitable Routes")
    route_disp = route.dropna(subset=["total_revenue"]).head(15)
    route_disp = route_disp.copy()
    route_disp["lane"] = route_disp["origin_city"] + " -> " + route_disp["destination_city"]
    fig3 = px.bar(route_disp, x="lane", y="total_revenue",
                  color_discrete_sequence=["#2ca02c"])
    fig3.update_layout(xaxis_tickangle=-40)
    st.plotly_chart(fig3, use_container_width=True)

    st.subheader("Monthly Miles Driven")
    trips["trip_month"] = trips["trip_month"].astype(str)
    monthly_miles = (trips.groupby("trip_month")["actual_distance_miles"]
                     .sum().reset_index().sort_values("trip_month"))
    fig4 = px.line(monthly_miles, x="trip_month", y="actual_distance_miles",
                   markers=True, color_discrete_sequence=["#2ca02c"])
    fig4.update_layout(xaxis_tickangle=-45)
    st.plotly_chart(fig4, use_container_width=True)

# ═══════════════════════════════════════════════════════════════════════════
# PAGE 5 — Driver Scorecard
# ═══════════════════════════════════════════════════════════════════════════
elif page == "👤 Driver Scorecard":
    st.title("👤 Driver Performance Scorecard")

    sc = load("gold_driver_scorecard")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Drivers",  f"{len(sc)}")
    c2.metric("Avg On-Time %",  f"{sc['avg_on_time_rate'].mean():.1f}%")
    c3.metric("Avg MPG",        f"{sc['avg_mpg'].mean():.2f}")
    c4.metric("Avg Efficiency", f"{sc['efficiency_score'].mean():.1f}")

    st.markdown("---")
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Top 15 Drivers — Efficiency Score")
        top15 = sc.head(15)
        fig = px.bar(top15, x="driver_id", y="efficiency_score",
                     color="efficiency_score",
                     color_continuous_scale="Greens",
                     hover_data=["driver_name", "avg_on_time_rate", "avg_mpg"])
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.subheader("Safety Score vs On-Time %")
        fig2 = px.scatter(sc, x="safety_score", y="avg_on_time_rate",
                          size="total_miles",
                          hover_name="driver_id",
                          hover_data=["driver_name", "avg_mpg"],
                          color="efficiency_score",
                          color_continuous_scale="RdYlGn")
        st.plotly_chart(fig2, use_container_width=True)

    st.subheader("Driver MPG Distribution")
    fig3 = px.histogram(sc, x="avg_mpg", nbins=30,
                        color_discrete_sequence=["#1f77b4"])
    fig3.add_vline(x=5.2, line_dash="dash", line_color="red",
                   annotation_text="5.2 MPG threshold")
    st.plotly_chart(fig3, use_container_width=True)

    st.subheader("Full Driver Leaderboard")
    display_cols = [c for c in ["driver_id", "driver_name", "total_trips", "total_miles",
                                 "avg_mpg", "avg_on_time_rate", "incident_count",
                                 "safety_score", "efficiency_score"] if c in sc.columns]
    st.dataframe(sc[display_cols].sort_values("efficiency_score", ascending=False),
                 use_container_width=True)
