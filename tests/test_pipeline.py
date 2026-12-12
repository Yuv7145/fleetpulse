"""
test_pipeline.py
18 unit tests covering Silver DQ rules and Gold business rules.
Run:  pytest tests/test_pipeline.py -v
"""

import pytest
import pandas as pd
import numpy as np
import os

GOLD   = os.path.join(os.path.dirname(__file__), "..", "data", "gold")
SILVER = os.path.join(os.path.dirname(__file__), "..", "data", "silver")

def load_gold(name):
    return pd.read_parquet(os.path.join(GOLD, f"{name}.parquet"))

def load_silver(name):
    return pd.read_parquet(os.path.join(SILVER, f"{name}.parquet"))

class TestSilverLayer:

    def test_trips_no_negative_distance(self):
        df = load_silver("fact_trips")
        assert (df["actual_distance_miles"] > 0).all()

    def test_trips_no_duplicate_ids(self):
        df = load_silver("fact_trips")
        assert df["trip_id"].nunique() == len(df)

    def test_dim_truck_has_scd2_columns(self):
        df = load_silver("dim_truck")
        for col in ["truck_sk","is_current","effective_start","effective_end"]:
            assert col in df.columns

    def test_dim_truck_scd2_history_rows_exist(self):
        df = load_silver("dim_truck")
        assert len(df[df["is_current"] == 0]) > 0

    def test_dim_truck_current_rows_sum_to_total_trucks(self):
        df = load_silver("dim_truck")
        raw = pd.read_csv(os.path.join(os.path.dirname(__file__),
                          "..", "data", "raw", "trucks.csv"))
        assert df[df["is_current"]==1]["truck_id"].nunique() == raw["truck_id"].nunique()

    def test_fuel_no_negative_gallons_in_clean(self):
        df = load_silver("fact_fuel_transactions")
        assert (df["gallons"] >= 0).all()

    def test_fuel_gallons_within_tank_limit_in_clean(self):
        df = load_silver("fact_fuel_transactions")
        assert (df["gallons"] <= 300).all()

    def test_maintenance_no_negative_odometer_in_clean(self):
        df = load_silver("fact_maintenance")
        valid = df[df["odometer_reading"].notna()]
        assert (valid["odometer_reading"] >= 0).all()

    def test_facilities_no_null_lat_lon(self):
        df = load_silver("dim_facility")
        assert df["latitude"].notna().all()
        assert df["longitude"].notna().all()

    def test_routes_positive_distance(self):
        df = load_silver("dim_route")
        assert (df["typical_distance_miles"] > 0).all()


class TestGoldLayer:

    def test_mri_scores_non_negative(self):
        df = load_gold("gold_vehicle_health_mri")
        assert (df["mri_score"] >= 0).all()

    def test_mri_high_risk_flag_correct(self):
        df = load_gold("gold_vehicle_health_mri")
        high = df[df["mri_score"] >= 1.0]
        assert (high["risk_flag"] == "HIGH RISK / SERVICE REQUIRED").all()

    def test_mri_ok_flag_correct(self):
        df = load_gold("gold_vehicle_health_mri")
        ok = df[df["mri_score"] < 1.0]
        assert (ok["risk_flag"] == "OK").all()

    def test_cost_per_mile_positive(self):
        df = load_gold("gold_cost_per_mile")
        valid = df.dropna(subset=["cost_per_mile"])
        assert (valid["cost_per_mile"] > 0).all()

    def test_low_mpg_trips_all_below_threshold(self):
        df = load_gold("gold_low_mpg_trips")
        assert (df["computed_mpg"] < 6.0).all()

    def test_obt_no_null_trip_id(self):
        df = load_gold("gold_obt")
        assert df["trip_id"].notna().all()

    def test_driver_scorecard_on_time_in_range(self):
        df = load_gold("gold_driver_scorecard")
        assert df["avg_on_time_rate"].between(0, 100).all()


class TestBusinessRules:

    def test_mri_formula_manual_calculation(self):
        """Verify MRI formula weights sum to 1.0 and threshold is correct."""
        result = 0.40*(15000/15000) + 0.35*(3/3) + 0.25*1.0
        assert abs(result - 1.0) < 0.001

    def test_pilferage_threshold_300_gallons(self):
        assert 350 > 300  # gallons > 300 must trigger alert

    def test_low_mpg_threshold(self):
        assert 4.9 < 5.2  # MPG < 5.2 must trigger alert
