"""
run_pipeline.py
---------------
Master orchestrator — runs all pipeline stages in order:
  1. Bronze  — read raw CSVs, save as Parquet
  2. Silver  — clean, validate, SCD Type 2, DLQ
  3. Gold    — apply business rules, build analytical tables

Run this single file to rebuild the entire Lakehouse:
  python pipeline/run_pipeline.py
"""

import sys
import os
import time

sys.path.insert(0, os.path.dirname(__file__))

from bronze_layer import ingest_bronze
from silver_layer import run_silver
from gold_layer   import run_gold

if __name__ == "__main__":
    total_start = time.time()

    print("\n" + "="*60)
    print("  FleetPulse — Full Pipeline Run")
    print("="*60)

    print("\n[1/3] Bronze layer — raw ingestion ...")
    t = time.time()
    ingest_bronze()
    print(f"      Done in {time.time()-t:.1f}s")

    print("\n[2/3] Silver layer — clean + validate + SCD Type 2 ...")
    t = time.time()
    run_silver()
    print(f"      Done in {time.time()-t:.1f}s")

    print("\n[3/3] Gold layer — analytics + business rules ...")
    t = time.time()
    run_gold()
    print(f"      Done in {time.time()-t:.1f}s")

    elapsed = time.time() - total_start
    print(f"\n{'='*60}")
    print(f"  Pipeline complete in {elapsed:.1f} seconds")
    print(f"  Launch dashboard:  python -m streamlit run dashboard/app.py")
    print(f"{'='*60}\n")
