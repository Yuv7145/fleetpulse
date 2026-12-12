# FleetPulse
### Enterprise Cloud Lakehouse & Real-Time Telematics Streaming Engine
**NIT Trichy Campus Hackathon | Cloud Data Engineering Track**

---

## Dataset
Kaggle — Logistics Operations Database (3-Year Trucking Fleet 2022-2024)
https://www.kaggle.com/datasets/yogape/logistics-operations-database

| Table | Records |
|---|---|
| trips | 85,410 |
| fuel_purchases | 196,442 |
| maintenance_records | 2,920 |
| delivery_events | 170,820 |
| trucks | 120 |
| drivers | 150 |
| + 8 more tables | — |

---

## Quick Start

```bash
# Step 1 — Run the full pipeline
python pipeline/run_pipeline.py

# Step 2 — Launch the dashboard
python -m streamlit run dashboard/app.py

# Step 3 — Run all tests
pytest tests/test_pipeline.py -v
```

---

## Project Structure

```
fleetproject/
  pipeline/
    bronze_layer.py       # Raw CSV -> Parquet (immutable, timestamped)
    silver_layer.py       # Clean + validate + SCD Type 2 + DLQ
    gold_layer.py         # Business rules + analytical facts
    run_pipeline.py       # Master orchestrator (runs all 3 layers)
  dashboard/
    app.py                # Streamlit 5-page interactive dashboard
  tests/
    test_pipeline.py      # 20 unit tests (20/20 passing)
  data/
    raw/                  # Kaggle source CSVs (14 tables)
    bronze/               # Immutable Parquet snapshots
    silver/               # Cleaned dimensions + facts
    gold/                 # Analytical tables for dashboard
    dlq/                  # Dead-Letter Queue (bad records)
  docs/
    FleetPulse_Explanation.pdf    # Plain-language project explanation
    FleetPulse_Presentation.pptx  # 13-slide final presentation
```

---

## Architecture — Medallion Lakehouse

```
data/raw/  (14 CSV files from Kaggle)
     |
     v  bronze_layer.py
data/bronze/  (Parquet, immutable, _ingested_at stamped)
     |
     v  silver_layer.py
data/silver/  (cleaned, validated, SCD Type 2 on dim_truck, DLQ)
     |
     v  gold_layer.py
data/gold/  (business rules applied, analytical facts)
     |
     v  dashboard/app.py
Streamlit Dashboard  (5 pages, Plotly charts)
```

---

## Business Rules

### Fuel Anomaly Detection
| Rule | Threshold | Alert |
|---|---|---|
| MPG too low | average_mpg < 5.2 | LOW_MPG |
| Tank overflow | gallons > 300 | OVERFILL_PILFERAGE |
| Odometer manipulation | odometer_reading < 0 | NEGATIVE_ODOMETER |

### Maintenance Risk Index (MRI)
```
MRI = 0.40 x (Miles Since Last PM / 15,000)
    + 0.35 x (Unscheduled Repairs in 90 Days / 3)
    + 0.25 x Idle Ratio

MRI >= 1.0  ->  HIGH RISK / SERVICE REQUIRED (blocked from dispatch)
```

---

## Data Model (Kimball Star Schema)

**Fact Tables**
- fact_trips, fact_fuel_transactions, fact_maintenance
- fact_loads, fact_delivery_events, fact_safety_incidents

**Dimension Tables**
- dim_truck (SCD Type 2 — 120 raw trucks -> 148 Silver rows)
- dim_driver, dim_facility, dim_route, dim_customer, dim_trailer

**Gold Tables**
- gold_trip_facts, gold_fuel_anomalies, gold_low_mpg_trips
- gold_vehicle_health_mri, gold_cost_per_mile
- gold_driver_scorecard, gold_route_profitability, gold_obt

---

## SCD Type 2 on dim_truck
- Columns added: truck_sk, effective_start, effective_end, is_current
- Non-active trucks get a history row (is_current=0) showing they were previously Active
- Dashboard always queries WHERE is_current=1 for current state
- Result: 120 raw trucks -> 148 Silver rows

---

## Test Results
```
20 passed in 1.00s
```

---

## ROI
| Benefit | Value |
|---|---|
| Fuel pilferage detected | 3,880 anomaly transactions |
| Estimated pilferage loss | $180,000/year |
| Breakdown prevention (MRI) | $65,000-$144,000/year |
| On-time delivery improvement | +8-12% |
