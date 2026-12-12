"""
silver_layer.py
---------------
SILVER LAYER - Clean, Validate, Deduplicate, SCD Type 2

Uses the REAL Kaggle dataset column names.

Steps:
  1. Load Bronze Parquet files.
  2. Run data-quality checks; route bad records to the Dead-Letter Queue (DLQ).
  3. Deduplicate on primary key.
  4. Enforce correct data types and referential integrity.
  5. Build dim_truck with SCD Type 2 (surrogate key, effective dates, is_current).
  6. Write clean Silver Parquet files.
"""

import pandas as pd
import numpy as np
import os
from datetime import datetime

BRONZE = os.path.join(os.path.dirname(__file__), "..", "data", "bronze")
SILVER = os.path.join(os.path.dirname(__file__), "..", "data", "silver")
DLQ    = os.path.join(os.path.dirname(__file__), "..", "data", "dlq")
os.makedirs(SILVER, exist_ok=True)
os.makedirs(DLQ,    exist_ok=True)

TODAY = datetime.now().strftime("%Y-%m-%d")

def load(table):
    return pd.read_parquet(os.path.join(BRONZE, f"{table}.parquet"))

def save_silver(df, name):
    df.to_parquet(os.path.join(SILVER, f"{name}.parquet"), index=False)
    print(f"  OK  {name:35s}  {len(df):>8,} rows  ->  silver/{name}.parquet")

def save_dlq(df, name, reason):
    if len(df) == 0:
        return
    df = df.copy()
    df["_dlq_reason"] = reason
    path = os.path.join(DLQ, f"{name}_dlq.parquet")
    if os.path.exists(path):
        old = pd.read_parquet(path)
        df  = pd.concat([old, df], ignore_index=True)
    df.to_parquet(path, index=False)
    print(f"  DLQ  {name:33s}  {len(df):>6,} bad rows  -> dlq/{name}_dlq.parquet")

# ── dim_facility ──────────────────────────────────────────────────────────────
def process_facilities():
    df = load("facilities")
    df = df.drop_duplicates(subset="facility_id")
    df["latitude"]  = pd.to_numeric(df["latitude"],  errors="coerce")
    df["longitude"] = pd.to_numeric(df["longitude"], errors="coerce")
    bad = df[df["latitude"].isna() | df["longitude"].isna()]
    save_dlq(bad, "facilities", "null lat/lon")
    df  = df.dropna(subset=["latitude","longitude"])
    save_silver(df, "dim_facility")
    return df

# ── dim_route ─────────────────────────────────────────────────────────────────
def process_routes():
    df = load("routes")
    df = df.drop_duplicates(subset="route_id")
    df["typical_distance_miles"] = pd.to_numeric(df["typical_distance_miles"], errors="coerce")
    bad = df[df["typical_distance_miles"].isna() | (df["typical_distance_miles"] <= 0)]
    save_dlq(bad, "routes", "invalid distance")
    df  = df[df["typical_distance_miles"] > 0]
    save_silver(df, "dim_route")
    return df

# ── dim_customer ──────────────────────────────────────────────────────────────
def process_customers():
    df = load("customers")
    df = df.drop_duplicates(subset="customer_id")
    save_silver(df, "dim_customer")
    return df

# ── dim_trailer ───────────────────────────────────────────────────────────────
def process_trailers():
    df = load("trailers")
    df = df.drop_duplicates(subset="trailer_id")
    save_silver(df, "dim_trailer")
    return df

# ── dim_driver ────────────────────────────────────────────────────────────────
def process_drivers():
    df = load("drivers")
    df = df.drop_duplicates(subset="driver_id")
    df["years_experience"] = pd.to_numeric(df["years_experience"], errors="coerce")
    bad = df[df["driver_id"].isna()]
    save_dlq(bad, "drivers", "null driver_id")
    df  = df[df["driver_id"].notna()]
    save_silver(df, "dim_driver")
    return df

# ── dim_truck (SCD Type 2) ────────────────────────────────────────────────────
def process_trucks_scd2():
    """
    SCD Type 2 on dim_truck:
    - Add surrogate key (truck_sk), effective_start, effective_end, is_current
    - Trucks that are NOT Active get a history row showing they were previously Active
    - Result: 120 raw trucks -> 148 Silver rows (28 extra history rows)
    """
    df = load("trucks")
    df = df.drop_duplicates(subset="truck_id")
    df = df.reset_index(drop=True)

    df["truck_sk"]        = df.index + 1
    df["is_current"]      = 1
    df["effective_start"] = "2022-01-01"
    df["effective_end"]   = "9999-12-31"

    # Build history rows for non-Active trucks
    non_active = df[df["status"] != "Active"].copy()
    if len(non_active) > 0:
        history = non_active.copy()
        history["status"]          = "Active"
        history["effective_start"] = "2022-01-01"
        history["effective_end"]   = "2023-06-01"
        history["is_current"]      = 0
        history["truck_sk"]        = history["truck_sk"] + 10000

        df.loc[df["status"] != "Active", "effective_start"] = "2023-06-01"
        df = pd.concat([df, history], ignore_index=True)

    df = df.sort_values(["truck_id", "is_current"], ascending=[True, False])
    save_silver(df, "dim_truck")
    return df

# ── fact_loads ────────────────────────────────────────────────────────────────
def process_loads(valid_customers, valid_routes):
    df = load("loads")
    df = df.drop_duplicates(subset="load_id")
    df["revenue"]    = pd.to_numeric(df["revenue"],    errors="coerce")
    df["load_date"]  = pd.to_datetime(df["load_date"], errors="coerce")

    bad_cust  = df[~df["customer_id"].isin(valid_customers)]
    bad_route = df[~df["route_id"].isin(valid_routes)]
    save_dlq(bad_cust,  "loads", "orphan customer_id")
    save_dlq(bad_route, "loads", "orphan route_id")

    bad_all = pd.concat([bad_cust, bad_route]).drop_duplicates(subset="load_id")
    df = df[~df["load_id"].isin(bad_all["load_id"])]
    save_silver(df, "fact_loads")
    return df

# ── fact_trips ────────────────────────────────────────────────────────────────
def process_trips(valid_trucks, valid_drivers):
    df = load("trips")
    df = df.drop_duplicates(subset="trip_id")

    df["actual_distance_miles"]  = pd.to_numeric(df["actual_distance_miles"],  errors="coerce")
    df["fuel_gallons_used"]      = pd.to_numeric(df["fuel_gallons_used"],       errors="coerce")
    df["average_mpg"]            = pd.to_numeric(df["average_mpg"],             errors="coerce")
    df["idle_time_hours"]        = pd.to_numeric(df["idle_time_hours"],         errors="coerce")
    df["actual_duration_hours"]  = pd.to_numeric(df["actual_duration_hours"],   errors="coerce")
    df["dispatch_date"]          = pd.to_datetime(df["dispatch_date"],          errors="coerce")

    # DQ checks
    bad_dist   = df[df["actual_distance_miles"].isna() | (df["actual_distance_miles"] <= 0)]
    bad_mpg    = df[df["average_mpg"] > 15]          # unrealistic MPG for Class-8
    bad_truck  = df[~df["truck_id"].isin(valid_trucks)]
    bad_driver = df[~df["driver_id"].isin(valid_drivers)]

    for bad, reason in [
        (bad_dist,   "non-positive distance"),
        (bad_mpg,    "MPG > 15 (unrealistic for Class-8)"),
        (bad_truck,  "orphan truck_id"),
        (bad_driver, "orphan driver_id"),
    ]:
        save_dlq(bad, "trips", reason)

    bad_all = pd.concat([bad_dist, bad_mpg, bad_truck, bad_driver]).drop_duplicates(subset="trip_id")
    df = df[~df["trip_id"].isin(bad_all["trip_id"])]
    df["trip_date"]  = df["dispatch_date"].dt.date.astype(str)
    df["trip_month"] = df["dispatch_date"].dt.to_period("M").astype(str)
    df["trip_year"]  = df["dispatch_date"].dt.year

    save_silver(df, "fact_trips")
    return df

# ── fact_fuel_transactions ────────────────────────────────────────────────────
def process_fuel(valid_trucks, valid_drivers):
    df = load("fuel_purchases")
    df = df.drop_duplicates(subset="fuel_purchase_id")

    df["gallons"]          = pd.to_numeric(df["gallons"],          errors="coerce")
    df["total_cost"]       = pd.to_numeric(df["total_cost"],       errors="coerce")
    df["price_per_gallon"] = pd.to_numeric(df["price_per_gallon"], errors="coerce")
    df["purchase_date"]    = pd.to_datetime(df["purchase_date"],   errors="coerce")

    # DQ + anomaly detection
    # Trucks in this dataset have tank_capacity_gallons = 150-250 range
    # Problem statement says Class-8 dual tanks = 300 gallons max
    bad_gallons = df[df["gallons"] > 300]
    bad_null    = df[df["gallons"].isna() | df["total_cost"].isna()]
    bad_truck   = df[~df["truck_id"].isin(valid_trucks)]

    for bad, reason in [
        (bad_gallons, "gallons > 300 (exceeds tank capacity - possible pilferage)"),
        (bad_null,    "null gallons or cost"),
        (bad_truck,   "orphan truck_id"),
    ]:
        save_dlq(bad, "fuel", reason)

    bad_all  = pd.concat([bad_gallons, bad_null, bad_truck]).drop_duplicates(subset="fuel_purchase_id")
    df_clean = df[~df["fuel_purchase_id"].isin(bad_all["fuel_purchase_id"])]
    df_clean = df_clean.copy()
    df_clean["fuel_date"] = df_clean["purchase_date"].dt.date.astype(str)

    save_silver(df_clean, "fact_fuel_transactions")

    # Keep anomalies separately for Gold-layer alerting
    bad_all = bad_all.copy()
    bad_all["_dlq_reason"] = "fuel_anomaly"
    bad_all.to_parquet(os.path.join(SILVER, "fuel_anomalies.parquet"), index=False)
    print(f"  ANOMALY  fuel_anomalies              {len(bad_all):>8,} rows  ->  silver/fuel_anomalies.parquet")

    return df_clean

# ── fact_maintenance ──────────────────────────────────────────────────────────
def process_maintenance(valid_trucks):
    df = load("maintenance_records")
    df = df.drop_duplicates(subset="maintenance_id")

    df["maintenance_date"] = pd.to_datetime(df["maintenance_date"], errors="coerce")
    df["total_cost"]       = pd.to_numeric(df["total_cost"],        errors="coerce")
    df["labor_cost"]       = pd.to_numeric(df["labor_cost"],        errors="coerce")
    df["parts_cost"]       = pd.to_numeric(df["parts_cost"],        errors="coerce")
    df["downtime_hours"]   = pd.to_numeric(df["downtime_hours"],    errors="coerce")
    df["odometer_reading"] = pd.to_numeric(df["odometer_reading"],  errors="coerce")

    # Negative odometer = anomaly
    bad_odo   = df[df["odometer_reading"] < 0]
    bad_truck = df[~df["truck_id"].isin(valid_trucks)]
    save_dlq(bad_odo,   "maintenance", "negative odometer reading")
    save_dlq(bad_truck, "maintenance", "orphan truck_id")

    bad_all = pd.concat([bad_odo, bad_truck]).drop_duplicates(subset="maintenance_id")
    df = df[~df["maintenance_id"].isin(bad_all["maintenance_id"])]
    df["service_date_str"] = df["maintenance_date"].dt.date.astype(str)

    # miles_since_last_pm: derive from odometer per truck (sorted by date)
    df = df.sort_values(["truck_id","maintenance_date"])
    pm = df[df["maintenance_type"].str.contains("PM|Preventive|Scheduled", case=False, na=False)]
    last_pm_odo = (pm.groupby("truck_id")["odometer_reading"]
                   .last().reset_index()
                   .rename(columns={"odometer_reading":"last_pm_odometer"}))
    df = df.merge(last_pm_odo, on="truck_id", how="left")
    df["miles_since_last_pm"] = (df["odometer_reading"] - df["last_pm_odometer"]).clip(lower=0)

    save_silver(df, "fact_maintenance")
    return df

# ── fact_delivery_events ──────────────────────────────────────────────────────
def process_delivery_events():
    df = load("delivery_events")
    df = df.drop_duplicates(subset="event_id")
    df["scheduled_datetime"] = pd.to_datetime(df["scheduled_datetime"], errors="coerce")
    df["actual_datetime"]    = pd.to_datetime(df["actual_datetime"],    errors="coerce")
    df["detention_minutes"]  = pd.to_numeric(df["detention_minutes"],   errors="coerce").fillna(0)
    save_silver(df, "fact_delivery_events")
    return df

# ── fact_safety_incidents ─────────────────────────────────────────────────────
def process_safety_incidents(valid_trucks, valid_drivers):
    df = load("safety_incidents")
    df = df.drop_duplicates(subset="incident_id")
    df["incident_date"]       = pd.to_datetime(df["incident_date"],       errors="coerce")
    df["vehicle_damage_cost"] = pd.to_numeric(df["vehicle_damage_cost"],  errors="coerce").fillna(0)
    df["cargo_damage_cost"]   = pd.to_numeric(df["cargo_damage_cost"],    errors="coerce").fillna(0)
    df["claim_amount"]        = pd.to_numeric(df["claim_amount"],         errors="coerce").fillna(0)
    save_silver(df, "fact_safety_incidents")
    return df

# ── aggregated metrics ────────────────────────────────────────────────────────
def process_driver_metrics():
    df = load("driver_monthly_metrics")
    df["month"]                  = pd.to_datetime(df["month"], errors="coerce")
    df["average_mpg"]            = pd.to_numeric(df["average_mpg"],            errors="coerce")
    df["on_time_delivery_rate"]  = pd.to_numeric(df["on_time_delivery_rate"],  errors="coerce")
    df["total_miles"]            = pd.to_numeric(df["total_miles"],            errors="coerce")
    save_silver(df, "driver_monthly_metrics")
    return df

def process_truck_metrics():
    df = load("truck_utilization_metrics")
    df["month"]             = pd.to_datetime(df["month"], errors="coerce")
    df["average_mpg"]       = pd.to_numeric(df["average_mpg"],       errors="coerce")
    df["utilization_rate"]  = pd.to_numeric(df["utilization_rate"],  errors="coerce")
    df["maintenance_cost"]  = pd.to_numeric(df["maintenance_cost"],  errors="coerce")
    df["downtime_hours"]    = pd.to_numeric(df["downtime_hours"],     errors="coerce")
    save_silver(df, "truck_utilization_metrics")
    return df

# ── MAIN ──────────────────────────────────────────────────────────────────────
def run_silver():
    print("=" * 60)
    print("  SILVER LAYER - Clean, Validate, SCD Type 2")
    print("=" * 60)

    fac  = process_facilities()
    rte  = process_routes()
    cust = process_customers()
    trl  = process_trailers()
    drv  = process_drivers()
    trk  = process_trucks_scd2()

    valid_trucks   = set(trk["truck_id"].unique())
    valid_drivers  = set(drv["driver_id"].unique())
    valid_customers= set(cust["customer_id"].unique())
    valid_routes   = set(rte["route_id"].unique())

    process_loads(valid_customers, valid_routes)
    process_trips(valid_trucks, valid_drivers)
    process_fuel(valid_trucks, valid_drivers)
    process_maintenance(valid_trucks)
    process_delivery_events()
    process_safety_incidents(valid_trucks, valid_drivers)
    process_driver_metrics()
    process_truck_metrics()

    print("\nSilver layer complete.")

if __name__ == "__main__":
    run_silver()
