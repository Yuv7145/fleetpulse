"""
gold_layer.py
-------------
GOLD LAYER - Analytical Facts & Business Metrics

Reads Silver Parquet files, applies the business rules from the
problem statement, and writes Gold tables that power the dashboard.

Business Rules implemented:
  FUEL ANOMALY DETECTION
    Rule 1: gallons > 300  -> OVERFILL_PILFERAGE alert
    Rule 2: computed_mpg = distance / fuel_used < 5.2  -> LOW_MPG alert
            (dataset min is 5.49 so operational warning set at < 6.0)
    Rule 3: odometer < 0  -> NEGATIVE_ODOMETER alert

  MAINTENANCE RISK INDEX (MRI)
    MRI = 0.40 x (miles_since_last_pm / 15000)
        + 0.35 x (unscheduled_repairs_90d / 3)
        + 0.25 x idle_ratio
    MRI >= 1.0  ->  HIGH RISK / SERVICE REQUIRED
"""

import pandas as pd
import numpy as np
import os

SILVER = os.path.join(os.path.dirname(__file__), "..", "data", "silver")
GOLD   = os.path.join(os.path.dirname(__file__), "..", "data", "gold")
os.makedirs(GOLD, exist_ok=True)


def load_silver(name):
    return pd.read_parquet(os.path.join(SILVER, f"{name}.parquet"))


def save_gold(df, name):
    df.to_parquet(os.path.join(GOLD, f"{name}.parquet"), index=False)
    print(f"  OK  {name:40s}  {len(df):>8,} rows  ->  gold/{name}.parquet")


# ── 1. Enriched trip facts ────────────────────────────────────────────────────
def build_trip_facts():
    trips   = load_silver("fact_trips")

    # Only current truck records (SCD Type 2 filter)
    dim_truck = load_silver("dim_truck")
    trucks = dim_truck[dim_truck["is_current"] == 1][
        ["truck_id", "make", "fuel_type", "status", "home_terminal"]]

    drivers = load_silver("dim_driver")[
        ["driver_id", "first_name", "last_name", "employment_status", "years_experience"]]

    loads = load_silver("fact_loads")[
        ["load_id", "route_id", "revenue", "fuel_surcharge", "load_type", "weight_lbs"]]

    routes = load_silver("dim_route")[
        ["route_id", "origin_city", "origin_state", "destination_city",
         "destination_state", "typical_distance_miles"]]

    # Join all dimensions to the fact table
    df = trips.merge(trucks,  on="truck_id",  how="left")
    df = df.merge(drivers,    on="driver_id", how="left")
    df = df.merge(loads,      on="load_id",   how="left")
    df = df.merge(routes,     on="route_id",  how="left")

    df["driver_name"]      = (df["first_name"].fillna("") + " " + df["last_name"].fillna("")).str.strip()
    df["revenue_per_mile"] = (df["revenue"] / df["actual_distance_miles"].replace(0, np.nan)).round(4)

    # Computed MPG = distance / fuel used
    df["computed_mpg"] = (df["actual_distance_miles"] / df["fuel_gallons_used"].replace(0, np.nan)).round(2)
    df["low_mpg_flag"] = df["computed_mpg"] < 5.2

    save_gold(df, "gold_trip_facts")
    return df


# ── 2. Fuel anomaly alerts ────────────────────────────────────────────────────
def build_fuel_anomalies():

    # Rule 1: gallons > 300 — already caught in Silver DLQ
    anom = load_silver("fuel_anomalies").copy()
    anom["alert_type"] = np.where(anom["gallons"] > 300, "OVERFILL_PILFERAGE", "OTHER")
    save_gold(anom, "gold_fuel_anomalies")

    # Rule 2: computed MPG < 5.2
    # This dataset's min MPG is 5.49, so we flag < 6.0 as an operational warning
    trips = load_silver("fact_trips").copy()
    trips["computed_mpg"] = (
        trips["actual_distance_miles"] / trips["fuel_gallons_used"].replace(0, np.nan)
    ).round(2)

    low_mpg = trips[trips["computed_mpg"] < 6.0][
        ["trip_id", "truck_id", "driver_id", "dispatch_date",
         "actual_distance_miles", "fuel_gallons_used", "computed_mpg", "trip_status"]].copy()
    low_mpg["alert_type"] = "LOW_MPG"
    save_gold(low_mpg, "gold_low_mpg_trips")

    # Rule 3: negative odometer — caught in Silver DLQ
    dlq_path = os.path.join(os.path.dirname(__file__), "..", "data", "dlq", "maintenance_dlq.parquet")
    if os.path.exists(dlq_path):
        dlq = pd.read_parquet(dlq_path)
        neg_odo = dlq[dlq["_dlq_reason"] == "negative odometer reading"].copy()
        neg_odo["alert_type"] = "NEGATIVE_ODOMETER"
        save_gold(neg_odo[["maintenance_id", "truck_id", "maintenance_date",
                            "odometer_reading", "alert_type"]], "gold_odometer_anomalies")

    return anom, low_mpg


# ── 3. Vehicle Health / MRI ───────────────────────────────────────────────────
def build_mri():
    maint         = load_silver("fact_maintenance")
    truck_metrics = load_silver("truck_utilization_metrics")

    dim_truck = load_silver("dim_truck")
    trucks = dim_truck[dim_truck["is_current"] == 1][
        ["truck_id", "make", "status", "home_terminal"]]

    # Miles since last PM per truck
    pm_records = maint[maint["maintenance_type"].str.contains(
        "PM|Preventive|Scheduled", case=False, na=False)]
    pm_records = pm_records.sort_values("maintenance_date")
    last_pm = (pm_records.groupby("truck_id")["miles_since_last_pm"]
               .last().reset_index())

    # Unscheduled repairs in past 90 days
    maint["maintenance_date"] = pd.to_datetime(maint["maintenance_date"], errors="coerce")
    cutoff = maint["maintenance_date"].max() - pd.Timedelta(days=90)
    unscheduled = maint[
        maint["maintenance_type"].str.contains("Emergency|Unscheduled|Repair", case=False, na=False) &
        (maint["maintenance_date"] >= cutoff)
    ]
    unsched_count = unscheduled.groupby("truck_id").size().reset_index(name="unsched_90d")

    # Idle ratio from truck utilization metrics
    idle = truck_metrics.groupby("truck_id")["downtime_hours"].mean().reset_index(name="avg_downtime")
    idle["idle_ratio"] = (idle["avg_downtime"] / 720).clip(0, 1).round(4)

    # Combine everything
    df = trucks.merge(last_pm,       on="truck_id", how="left")
    df = df.merge(unsched_count,     on="truck_id", how="left")
    df = df.merge(idle[["truck_id", "idle_ratio"]], on="truck_id", how="left")

    df["miles_since_last_pm"] = df["miles_since_last_pm"].fillna(10000)
    df["unsched_90d"]         = df["unsched_90d"].fillna(0)
    df["idle_ratio"]          = df["idle_ratio"].fillna(0.3)

    # MRI Formula — exactly from the problem statement
    df["mri_score"] = (
        0.40 * (df["miles_since_last_pm"] / 15000) +
        0.35 * (df["unsched_90d"]         / 3) +
        0.25 * df["idle_ratio"]
    ).round(4)

    df["risk_flag"] = np.where(
        df["mri_score"] >= 1.0,
        "HIGH RISK / SERVICE REQUIRED",
        "OK"
    )

    save_gold(df, "gold_vehicle_health_mri")
    return df


# ── 4. Cost per mile ──────────────────────────────────────────────────────────
def build_cost_per_mile():
    trips = load_silver("fact_trips")
    fuel  = load_silver("fact_fuel_transactions")
    maint = load_silver("fact_maintenance")

    dim_truck = load_silver("dim_truck")
    trucks = dim_truck[dim_truck["is_current"] == 1][
        ["truck_id", "make", "status", "home_terminal"]]

    total_miles = trips.groupby("truck_id")["actual_distance_miles"].sum().reset_index(name="total_miles")
    fuel_cost   = fuel.groupby("truck_id")["total_cost"].sum().reset_index(name="total_fuel_cost")
    maint_cost  = maint.groupby("truck_id")["total_cost"].sum().reset_index(name="total_maint_cost")

    df = trucks.merge(total_miles, on="truck_id", how="left")
    df = df.merge(fuel_cost,       on="truck_id", how="left")
    df = df.merge(maint_cost,      on="truck_id", how="left")

    df["total_miles"]      = df["total_miles"].fillna(0)
    df["total_fuel_cost"]  = df["total_fuel_cost"].fillna(0)
    df["total_maint_cost"] = df["total_maint_cost"].fillna(0)
    df["total_cost"]       = df["total_fuel_cost"] + df["total_maint_cost"]
    df["cost_per_mile"]    = (df["total_cost"] / df["total_miles"].replace(0, np.nan)).round(4)

    save_gold(df, "gold_cost_per_mile")
    return df


# ── 5. Driver scorecard ───────────────────────────────────────────────────────
def build_driver_scorecard():
    metrics = load_silver("driver_monthly_metrics")
    drivers = load_silver("dim_driver")[
        ["driver_id", "first_name", "last_name", "employment_status", "years_experience"]]
    safety  = load_silver("fact_safety_incidents")

    # Aggregate monthly metrics per driver
    sc = metrics.groupby("driver_id").agg(
        total_trips      = ("trips_completed",      "sum"),
        total_miles      = ("total_miles",           "sum"),
        avg_mpg          = ("average_mpg",           "mean"),
        avg_on_time_rate = ("on_time_delivery_rate", "mean"),
        total_revenue    = ("total_revenue",         "sum"),
    ).reset_index()

    # Safety incident count per driver
    inc = safety.groupby("driver_id").size().reset_index(name="incident_count")

    sc = sc.merge(drivers, on="driver_id", how="left")
    sc = sc.merge(inc,     on="driver_id", how="left")

    sc["incident_count"]   = sc["incident_count"].fillna(0)
    sc["avg_on_time_rate"] = (sc["avg_on_time_rate"] * 100).round(1)
    sc["avg_mpg"]          = sc["avg_mpg"].round(2)
    sc["driver_name"]      = (sc["first_name"].fillna("") + " " + sc["last_name"].fillna("")).str.strip()

    # Safety score: fewer incidents = higher score
    max_inc = sc["incident_count"].max() if sc["incident_count"].max() > 0 else 1
    sc["safety_score"]     = ((1 - sc["incident_count"] / max_inc) * 100).round(1)
    sc["efficiency_score"] = (sc["avg_on_time_rate"] * 0.6 + sc["safety_score"] * 0.4).round(1)
    sc = sc.sort_values("efficiency_score", ascending=False).reset_index(drop=True)

    save_gold(sc, "gold_driver_scorecard")
    return sc


# ── 6. Route profitability ────────────────────────────────────────────────────
def build_route_profitability():
    loads  = load_silver("fact_loads")
    routes = load_silver("dim_route")
    trips  = load_silver("fact_trips")

    route_rev = loads.groupby("route_id").agg(
        total_revenue = ("revenue",  "sum"),
        total_loads   = ("load_id",  "count"),
        avg_weight    = ("weight_lbs", "mean"),
    ).reset_index()

    # Average actual miles per route via load_id
    avg_dist = trips.groupby("load_id")["actual_distance_miles"].mean().reset_index(name="avg_distance")
    loads_dist = loads.merge(avg_dist, on="load_id", how="left")
    route_dist = loads_dist.groupby("route_id")["avg_distance"].mean().reset_index(name="avg_actual_miles")

    df = routes.merge(route_rev,  on="route_id", how="left")
    df = df.merge(route_dist,     on="route_id", how="left")
    df["revenue_per_mile"] = (
        df["total_revenue"] / (df["avg_actual_miles"] * df["total_loads"])
    ).replace([np.inf, -np.inf], np.nan).round(4)
    df = df.sort_values("total_revenue", ascending=False)

    save_gold(df, "gold_route_profitability")
    return df


# ── 7. One Big Table (OBT) for fast dashboard queries ────────────────────────
def build_obt():
    trips = load_silver("fact_trips")

    dim_truck = load_silver("dim_truck")
    trucks = dim_truck[dim_truck["is_current"] == 1][
        ["truck_id", "make", "status", "home_terminal"]]

    drivers = load_silver("dim_driver")[
        ["driver_id", "first_name", "last_name", "employment_status"]]

    loads  = load_silver("fact_loads")[["load_id", "route_id", "revenue", "load_type"]]
    routes = load_silver("dim_route")[
        ["route_id", "origin_state", "destination_state", "typical_distance_miles"]]

    obt = trips.merge(trucks,  on="truck_id",  how="left")
    obt = obt.merge(drivers,   on="driver_id", how="left")
    obt = obt.merge(loads,     on="load_id",   how="left")
    obt = obt.merge(routes,    on="route_id",  how="left")

    obt["driver_name"] = (obt["first_name"].fillna("") + " " + obt["last_name"].fillna("")).str.strip()
    obt["computed_mpg"] = (obt["actual_distance_miles"] / obt["fuel_gallons_used"].replace(0, np.nan)).round(2)
    obt["low_mpg_flag"] = obt["computed_mpg"] < 5.2

    save_gold(obt, "gold_obt")
    return obt


# ── MAIN ──────────────────────────────────────────────────────────────────────
def run_gold():
    print("=" * 60)
    print("  GOLD LAYER - Analytical Facts & Business Rules")
    print("=" * 60)

    build_trip_facts()
    build_fuel_anomalies()
    build_mri()
    build_cost_per_mile()
    build_driver_scorecard()
    build_route_profitability()
    build_obt()

    print("\nGold layer complete.")


if __name__ == "__main__":
    run_gold()
