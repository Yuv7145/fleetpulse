"""
generate_data.py
----------------
Generates synthetic fleet data that mirrors the Kaggle dataset schema.
Used automatically by the dashboard on Streamlit Cloud where the
real Kaggle CSVs are not available.

If you have the real Kaggle CSVs in data/raw/, skip this file entirely —
the pipeline will use the real data.
"""

import pandas as pd
import numpy as np
import os
import random
from datetime import datetime, timedelta

SEED = 42
np.random.seed(SEED)
random.seed(SEED)

RAW = os.path.join(os.path.dirname(__file__), "..", "data", "raw")
os.makedirs(RAW, exist_ok=True)

START = datetime(2022, 1, 1)
END   = datetime(2024, 12, 31)

MAKES      = ["Peterbilt", "Kenworth", "Freightliner", "Volvo", "Mack"]
STATES     = ["TX", "CA", "IL", "OH", "GA", "FL", "PA", "NY", "NC", "MI"]
TERMINALS  = ["Houston", "Dallas", "Chicago", "Atlanta", "Denver",
               "Phoenix", "Seattle", "Miami", "Columbus", "Kansas City"]
MAINT_TYPES = ["Scheduled PM", "Preventive Maintenance", "Emergency Repair",
                "Unscheduled Repair", "Inspection", "Oil Change"]

def rand_date(start=START, end=END):
    return start + timedelta(days=random.randint(0, (end - start).days))

def rand_dt(start=START, end=END):
    return start + timedelta(seconds=random.randint(0, int((end - start).total_seconds())))


def generate_all():
    # Only generate if files don't already exist (real Kaggle data takes priority)
    if os.path.exists(os.path.join(RAW, "trips.csv")):
        print("  Real data already in data/raw/ — skipping generation")
        return

    print("  Generating synthetic data (Kaggle schema)...")

    # Trucks
    n_trucks = 120
    trucks = pd.DataFrame({
        "truck_id":               [f"TRK{i:05d}" for i in range(1, n_trucks+1)],
        "unit_number":            np.random.randint(1000, 9999, n_trucks),
        "make":                   np.random.choice(MAKES, n_trucks),
        "model_year":             np.random.randint(2015, 2023, n_trucks),
        "vin":                    [f"VIN{i:015d}" for i in range(1, n_trucks+1)],
        "acquisition_date":       [rand_date(datetime(2015,1,1), datetime(2022,1,1)).strftime("%Y-%m-%d") for _ in range(n_trucks)],
        "acquisition_mileage":    np.random.randint(0, 50000, n_trucks),
        "fuel_type":              np.random.choice(["Diesel", "CNG"], n_trucks, p=[0.9, 0.1]),
        "tank_capacity_gallons":  np.random.choice([200, 240, 300], n_trucks),
        "status":                 np.random.choice(["Active", "Inactive", "Maintenance"], n_trucks, p=[0.8, 0.1, 0.1]),
        "home_terminal":          np.random.choice(TERMINALS, n_trucks),
    })
    trucks.to_csv(os.path.join(RAW, "trucks.csv"), index=False)

    # Drivers
    n_drivers = 150
    first_names = ["James","Mary","John","Patricia","Robert","Jennifer","Michael","Linda","William","Barbara"]
    last_names  = ["Smith","Johnson","Williams","Brown","Jones","Garcia","Miller","Davis","Wilson","Moore"]
    drivers = pd.DataFrame({
        "driver_id":          [f"DRV{i:05d}" for i in range(1, n_drivers+1)],
        "first_name":         [random.choice(first_names) for _ in range(n_drivers)],
        "last_name":          [random.choice(last_names)  for _ in range(n_drivers)],
        "hire_date":          [rand_date(datetime(2015,1,1), datetime(2022,1,1)).strftime("%Y-%m-%d") for _ in range(n_drivers)],
        "termination_date":   [None] * n_drivers,
        "license_number":     [f"DL{random.randint(100000000,999999999)}" for _ in range(n_drivers)],
        "license_state":      np.random.choice(STATES, n_drivers),
        "date_of_birth":      [rand_date(datetime(1970,1,1), datetime(1995,1,1)).strftime("%Y-%m-%d") for _ in range(n_drivers)],
        "home_terminal":      np.random.choice(TERMINALS, n_drivers),
        "employment_status":  np.random.choice(["Active", "Inactive"], n_drivers, p=[0.9, 0.1]),
        "cdl_class":          np.random.choice(["A", "B"], n_drivers, p=[0.95, 0.05]),
        "years_experience":   np.random.randint(1, 25, n_drivers),
    })
    drivers.to_csv(os.path.join(RAW, "drivers.csv"), index=False)

    # Facilities
    n_fac = 50
    facilities = pd.DataFrame({
        "facility_id":      [f"FAC{i:05d}" for i in range(1, n_fac+1)],
        "facility_name":    [f"{random.choice(TERMINALS)} Distribution Center {i}" for i in range(1, n_fac+1)],
        "facility_type":    np.random.choice(["Cross-Dock","Warehouse","Terminal"], n_fac),
        "city":             np.random.choice(TERMINALS, n_fac),
        "state":            np.random.choice(STATES, n_fac),
        "latitude":         np.round(np.random.uniform(25.0, 48.0, n_fac), 4),
        "longitude":        np.round(np.random.uniform(-120.0, -70.0, n_fac), 4),
        "dock_doors":       np.random.randint(10, 150, n_fac),
        "operating_hours":  np.random.choice(["24/7", "6AM-10PM", "7AM-7PM"], n_fac),
    })
    facilities.to_csv(os.path.join(RAW, "facilities.csv"), index=False)

    # Routes
    n_routes = 58
    routes = pd.DataFrame({
        "route_id":               [f"RTE{i:05d}" for i in range(1, n_routes+1)],
        "origin_city":            np.random.choice(TERMINALS, n_routes),
        "origin_state":           np.random.choice(STATES, n_routes),
        "destination_city":       np.random.choice(TERMINALS, n_routes),
        "destination_state":      np.random.choice(STATES, n_routes),
        "typical_distance_miles": np.random.randint(200, 1800, n_routes),
        "base_rate_per_mile":     np.round(np.random.uniform(1.5, 3.0, n_routes), 2),
        "fuel_surcharge_rate":    np.round(np.random.uniform(0.10, 0.30, n_routes), 2),
        "typical_transit_days":   np.random.randint(1, 5, n_routes),
    })
    routes.to_csv(os.path.join(RAW, "routes.csv"), index=False)

    # Customers
    n_cust = 200
    customers = pd.DataFrame({
        "customer_id":              [f"CUST{i:05d}" for i in range(1, n_cust+1)],
        "customer_name":            [f"Customer_{i} Corp" for i in range(1, n_cust+1)],
        "customer_type":            np.random.choice(["Dedicated","Spot","Contract"], n_cust),
        "credit_terms_days":        np.random.choice([15, 30, 45, 60], n_cust),
        "primary_freight_type":     np.random.choice(["Dry Van","Refrigerated","Flatbed"], n_cust),
        "account_status":           np.random.choice(["Active","Inactive"], n_cust, p=[0.85, 0.15]),
        "contract_start_date":      [rand_date(datetime(2018,1,1), datetime(2022,1,1)).strftime("%Y-%m-%d") for _ in range(n_cust)],
        "annual_revenue_potential": np.random.randint(100000, 2000000, n_cust),
    })
    customers.to_csv(os.path.join(RAW, "customers.csv"), index=False)

    # Trailers
    n_trail = 180
    trailers = pd.DataFrame({
        "trailer_id":       [f"TRL{i:05d}" for i in range(1, n_trail+1)],
        "trailer_number":   np.random.randint(1000, 9999, n_trail),
        "trailer_type":     np.random.choice(["Dry Van","Refrigerated","Flatbed"], n_trail),
        "length_feet":      np.random.choice([48, 53], n_trail),
        "model_year":       np.random.randint(2015, 2023, n_trail),
        "vin":              [f"TVIN{i:014d}" for i in range(1, n_trail+1)],
        "acquisition_date": [rand_date(datetime(2015,1,1), datetime(2022,1,1)).strftime("%Y-%m-%d") for _ in range(n_trail)],
        "status":           np.random.choice(["Active","Inactive","Maintenance"], n_trail, p=[0.8, 0.1, 0.1]),
        "current_location": np.random.choice(TERMINALS, n_trail),
    })
    trailers.to_csv(os.path.join(RAW, "trailers.csv"), index=False)

    # Loads
    n_loads = 10000
    loads = pd.DataFrame({
        "load_id":              [f"LOAD{i:08d}" for i in range(1, n_loads+1)],
        "customer_id":          np.random.choice(customers["customer_id"], n_loads),
        "route_id":             np.random.choice(routes["route_id"], n_loads),
        "load_date":            [rand_dt().strftime("%Y-%m-%d") for _ in range(n_loads)],
        "load_type":            np.random.choice(["Dry Van","Refrigerated","Flatbed"], n_loads),
        "weight_lbs":           np.random.randint(5000, 44000, n_loads),
        "pieces":               np.random.randint(1, 50, n_loads),
        "revenue":              np.round(np.random.uniform(800, 5000, n_loads), 2),
        "fuel_surcharge":       np.round(np.random.uniform(50, 500, n_loads), 2),
        "accessorial_charges":  np.round(np.random.uniform(0, 300, n_loads), 2),
        "load_status":          np.random.choice(["Completed","In Transit","Cancelled"], n_loads, p=[0.85, 0.10, 0.05]),
        "booking_type":         np.random.choice(["Spot","Contract","Dedicated"], n_loads),
    })
    loads.to_csv(os.path.join(RAW, "loads.csv"), index=False)

    # Trips
    active_trucks  = trucks[trucks["status"] == "Active"]["truck_id"].tolist()
    active_drivers = drivers[drivers["employment_status"] == "Active"]["driver_id"].tolist()
    active_trailers= trailers[trailers["status"] == "Active"]["trailer_id"].tolist()

    n_trips = len(loads)
    dist    = routes.set_index("route_id").loc[loads["route_id"].values, "typical_distance_miles"].values.astype(float)
    dist   += np.random.uniform(-50, 50, n_trips)
    dist    = np.maximum(dist, 100).round(1)
    gallons = (dist / np.random.uniform(5.5, 7.5, n_trips)).round(1)

    trips = pd.DataFrame({
        "trip_id":               [f"TRIP{i:08d}" for i in range(1, n_trips+1)],
        "load_id":               loads["load_id"].values,
        "driver_id":             np.random.choice(active_drivers, n_trips),
        "truck_id":              np.random.choice(active_trucks,  n_trips),
        "trailer_id":            np.random.choice(active_trailers, n_trips),
        "dispatch_date":         loads["load_date"].values,
        "actual_distance_miles": dist,
        "actual_duration_hours": np.round(dist / np.random.uniform(45, 60, n_trips), 1),
        "fuel_gallons_used":     gallons,
        "average_mpg":           np.round(dist / gallons, 2),
        "idle_time_hours":       np.round(np.random.uniform(0.5, 8, n_trips), 1),
        "trip_status":           np.random.choice(["Completed","In Progress","Cancelled"], n_trips, p=[0.85, 0.10, 0.05]),
    })
    trips.to_csv(os.path.join(RAW, "trips.csv"), index=False)

    # Fuel purchases
    n_fuel = 20000
    fuel_gallons = np.random.uniform(50, 250, n_fuel).round(2)
    # Inject ~2% pilferage (gallons > 300)
    pil_idx = np.random.choice(n_fuel, int(n_fuel * 0.02), replace=False)
    fuel_gallons[pil_idx] = np.random.uniform(305, 400, len(pil_idx)).round(2)

    fuel_purchases = pd.DataFrame({
        "fuel_purchase_id": [f"FUEL{i:08d}" for i in range(1, n_fuel+1)],
        "trip_id":          np.random.choice(trips["trip_id"], n_fuel),
        "truck_id":         np.random.choice(active_trucks, n_fuel),
        "driver_id":        np.random.choice(active_drivers, n_fuel),
        "purchase_date":    [rand_dt().strftime("%Y-%m-%d %H:%M:%S") for _ in range(n_fuel)],
        "location_city":    np.random.choice(TERMINALS, n_fuel),
        "location_state":   np.random.choice(STATES, n_fuel),
        "gallons":          fuel_gallons,
        "price_per_gallon": np.round(np.random.uniform(3.50, 5.50, n_fuel), 3),
        "total_cost":       np.round(fuel_gallons * np.random.uniform(3.50, 5.50, n_fuel), 2),
        "fuel_card_number": [f"FC{random.randint(100000,999999)}" for _ in range(n_fuel)],
    })
    fuel_purchases.to_csv(os.path.join(RAW, "fuel_purchases.csv"), index=False)

    # Maintenance records
    n_maint = 2920
    maintenance = pd.DataFrame({
        "maintenance_id":   [f"MAINT{i:08d}" for i in range(1, n_maint+1)],
        "truck_id":         np.random.choice(trucks["truck_id"], n_maint),
        "maintenance_date": [rand_date().strftime("%Y-%m-%d") for _ in range(n_maint)],
        "maintenance_type": np.random.choice(MAINT_TYPES, n_maint),
        "odometer_reading": np.random.randint(50000, 500000, n_maint),
        "labor_hours":      np.round(np.random.uniform(1, 20, n_maint), 1),
        "labor_cost":       np.round(np.random.uniform(100, 3000, n_maint), 2),
        "parts_cost":       np.round(np.random.uniform(0, 5000, n_maint), 2),
        "total_cost":       np.round(np.random.uniform(100, 8000, n_maint), 2),
        "facility_location":np.random.choice(TERMINALS, n_maint),
        "downtime_hours":   np.round(np.random.uniform(1, 72, n_maint), 1),
        "service_description": np.random.choice(["Routine service","Emergency repair","Inspection","Oil change"], n_maint),
    })
    maintenance.to_csv(os.path.join(RAW, "maintenance_records.csv"), index=False)

    # Delivery events
    n_events = n_trips * 2
    delivery_events = pd.DataFrame({
        "event_id":           [f"EVT{i:08d}" for i in range(1, n_events+1)],
        "load_id":            np.tile(loads["load_id"].values, 2)[:n_events],
        "trip_id":            np.tile(trips["trip_id"].values, 2)[:n_events],
        "event_type":         np.repeat(["Pickup","Delivery"], n_trips)[:n_events],
        "facility_id":        np.random.choice(facilities["facility_id"], n_events),
        "scheduled_datetime": [rand_dt().strftime("%Y-%m-%d %H:%M:%S") for _ in range(n_events)],
        "actual_datetime":    [rand_dt().strftime("%Y-%m-%d %H:%M:%S") for _ in range(n_events)],
        "detention_minutes":  np.random.randint(0, 120, n_events),
        "on_time_flag":       np.random.choice([True, False], n_events, p=[0.75, 0.25]),
        "location_city":      np.random.choice(TERMINALS, n_events),
        "location_state":     np.random.choice(STATES, n_events),
    })
    delivery_events.to_csv(os.path.join(RAW, "delivery_events.csv"), index=False)

    # Safety incidents
    n_inc = 170
    safety_incidents = pd.DataFrame({
        "incident_id":        [f"INC{i:08d}" for i in range(1, n_inc+1)],
        "trip_id":            np.random.choice(trips["trip_id"], n_inc),
        "truck_id":           np.random.choice(active_trucks, n_inc),
        "driver_id":          np.random.choice(active_drivers, n_inc),
        "incident_date":      [rand_dt().strftime("%Y-%m-%d %H:%M:%S") for _ in range(n_inc)],
        "incident_type":      np.random.choice(["Moving Violation","Accident","Near Miss","Equipment Failure"], n_inc),
        "location_city":      np.random.choice(TERMINALS, n_inc),
        "location_state":     np.random.choice(STATES, n_inc),
        "at_fault_flag":      np.random.choice([True, False], n_inc),
        "injury_flag":        np.random.choice([True, False], n_inc, p=[0.1, 0.9]),
        "vehicle_damage_cost":np.round(np.random.uniform(0, 20000, n_inc), 2),
        "cargo_damage_cost":  np.round(np.random.uniform(0, 10000, n_inc), 2),
        "claim_amount":       np.round(np.random.uniform(0, 25000, n_inc), 2),
        "preventable_flag":   np.random.choice([True, False], n_inc),
        "description":        ["Incident involving equipment"] * n_inc,
    })
    safety_incidents.to_csv(os.path.join(RAW, "safety_incidents.csv"), index=False)

    # Driver monthly metrics
    months = pd.date_range("2022-01-01", "2024-12-01", freq="MS")
    rows = []
    for did in drivers["driver_id"]:
        for m in months:
            rows.append({
                "driver_id":           did,
                "month":               m.strftime("%Y-%m-%d"),
                "trips_completed":     random.randint(15, 35),
                "total_miles":         random.randint(10000, 50000),
                "total_revenue":       round(random.uniform(20000, 100000), 2),
                "average_mpg":         round(random.uniform(5.5, 7.5), 2),
                "total_fuel_gallons":  round(random.uniform(1500, 6000), 1),
                "on_time_delivery_rate": round(random.uniform(0.6, 1.0), 3),
                "average_idle_hours":  round(random.uniform(2, 10), 1),
            })
    pd.DataFrame(rows).to_csv(os.path.join(RAW, "driver_monthly_metrics.csv"), index=False)

    # Truck utilization metrics
    rows = []
    for tid in trucks["truck_id"]:
        for m in months:
            rows.append({
                "truck_id":          tid,
                "month":             m.strftime("%Y-%m-%d"),
                "trips_completed":   random.randint(15, 30),
                "total_miles":       random.randint(10000, 45000),
                "total_revenue":     round(random.uniform(20000, 90000), 2),
                "average_mpg":       round(random.uniform(5.5, 7.5), 2),
                "maintenance_events":random.randint(0, 4),
                "maintenance_cost":  round(random.uniform(500, 8000), 2),
                "downtime_hours":    round(random.uniform(5, 100), 1),
                "utilization_rate":  round(random.uniform(0.5, 0.95), 2),
            })
    pd.DataFrame(rows).to_csv(os.path.join(RAW, "truck_utilization_metrics.csv"), index=False)

    print("  Synthetic data generated successfully.")


if __name__ == "__main__":
    generate_all()
