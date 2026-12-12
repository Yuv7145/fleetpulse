"""
bronze_layer.py
---------------
BRONZE LAYER - Raw Ingestion (Immutable Snapshot)

Reads every CSV from data/raw/ and saves it as Parquet in data/bronze/.
No transformation - Bronze is an exact copy of the source in columnar format.
Every row gets an _ingested_at timestamp so we can track when data arrived.
"""

import pandas as pd
import os
from datetime import datetime

RAW    = os.path.join(os.path.dirname(__file__), "..", "data", "raw")
BRONZE = os.path.join(os.path.dirname(__file__), "..", "data", "bronze")
os.makedirs(BRONZE, exist_ok=True)

TABLES = [
    "trucks", "drivers", "facilities", "routes",
    "trips", "fuel_purchases", "maintenance_records",
    "loads", "customers", "trailers",
    "delivery_events", "safety_incidents",
    "driver_monthly_metrics", "truck_utilization_metrics",
]

def ingest_bronze():
    ingestion_time = datetime.now().isoformat()
    summary = []

    for table in TABLES:
        src = os.path.join(RAW, f"{table}.csv")
        dst = os.path.join(BRONZE, f"{table}.parquet")

        if not os.path.exists(src):
            print(f"  WARNING  {src} not found - skipping")
            continue

        df = pd.read_csv(src, low_memory=False)
        df["_ingested_at"] = ingestion_time
        df["_source_file"] = f"{table}.csv"

        df.to_parquet(dst, index=False)
        summary.append({"table": table, "rows": len(df)})
        print(f"  OK  {table:35s}  {len(df):>8,} rows  ->  bronze/{table}.parquet")

    print(f"\n  Ingestion timestamp: {ingestion_time}")
    return summary

if __name__ == "__main__":
    print("=" * 60)
    print("  BRONZE LAYER - Raw Ingestion")
    print("=" * 60)
    ingest_bronze()
    print("\nBronze layer complete.")
