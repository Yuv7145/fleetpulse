# -*- coding: utf-8 -*-
"""
generate_ppt.py
Builds the FleetPulse final presentation (.pptx) for the hackathon.
Run:  python docs/generate_ppt.py
"""

from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
import os

OUT = os.path.join(os.path.dirname(__file__), "FleetPulse_Presentation.pptx")

# Color palette
NAVY   = RGBColor(0x1E, 0x3C, 0x72)   # #1E3C72 - dark blue
BLUE   = RGBColor(0x2A, 0x5C, 0x99)   # #2A5C99
ORANGE = RGBColor(0xFF, 0x7F, 0x0E)   # alerts / highlights
WHITE  = RGBColor(0xFF, 0xFF, 0xFF)
DARK   = RGBColor(0x22, 0x22, 0x22)
LGRAY  = RGBColor(0xF0, 0xF0, 0xF5)
GREEN  = RGBColor(0x2C, 0xA0, 0x2C)
RED    = RGBColor(0xD6, 0x27, 0x28)

prs = Presentation()
prs.slide_width  = Inches(13.33)
prs.slide_height = Inches(7.5)

BLANK = prs.slide_layouts[6]  # completely blank

# ── Helper functions ──────────────────────────────────────────────────────────

def add_rect(slide, l, t, w, h, fill=NAVY, alpha=None):
    shape = slide.shapes.add_shape(1, Inches(l), Inches(t), Inches(w), Inches(h))
    shape.line.fill.background()
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    return shape

def add_text(slide, text, l, t, w, h, size=20, bold=False,
             color=WHITE, align=PP_ALIGN.LEFT, italic=False):
    txb = slide.shapes.add_textbox(Inches(l), Inches(t), Inches(w), Inches(h))
    tf  = txb.text_frame
    tf.word_wrap = True
    p   = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.size  = Pt(size)
    run.font.bold  = bold
    run.font.color.rgb = color
    run.font.italic = italic
    return txb

def title_slide(title, subtitle, tag):
    slide = prs.slides.add_slide(BLANK)
    # Full background
    add_rect(slide, 0, 0, 13.33, 7.5, NAVY)
    # Accent stripe
    add_rect(slide, 0, 5.8, 13.33, 0.08, ORANGE)
    # Title
    add_text(slide, title, 0.8, 1.8, 11.5, 1.6, size=44, bold=True,
             color=WHITE, align=PP_ALIGN.LEFT)
    # Subtitle
    add_text(slide, subtitle, 0.8, 3.5, 10, 0.8, size=22, bold=False,
             color=RGBColor(0xCC, 0xDD, 0xFF), align=PP_ALIGN.LEFT)
    # Tag
    add_text(slide, tag, 0.8, 4.5, 10, 0.5, size=14, italic=True,
             color=RGBColor(0xAA, 0xBB, 0xDD), align=PP_ALIGN.LEFT)
    # Truck emoji alternative - just text
    add_text(slide, "FLEETPULSE", 10.5, 6.8, 2.5, 0.5, size=11, bold=True,
             color=ORANGE, align=PP_ALIGN.RIGHT)

def content_slide(title, bullets, accent_color=BLUE):
    slide = prs.slides.add_slide(BLANK)
    # Header band
    add_rect(slide, 0, 0, 13.33, 1.1, accent_color)
    # Bottom stripe
    add_rect(slide, 0, 7.2, 13.33, 0.3, NAVY)
    # Title
    add_text(slide, title, 0.5, 0.15, 12.3, 0.85, size=26, bold=True,
             color=WHITE, align=PP_ALIGN.LEFT)
    # Footer
    add_text(slide, "FleetPulse | NIT Trichy Hackathon", 0.5, 7.22, 8, 0.25,
             size=10, color=RGBColor(0xCC, 0xCC, 0xCC), italic=True)

    # Bullet content
    y = 1.3
    for item in bullets:
        if item.startswith("##"):
            # Sub-heading
            add_text(slide, item[2:].strip(), 0.6, y, 12, 0.4,
                     size=16, bold=True, color=NAVY)
            y += 0.42
        elif item.startswith(">>"):
            # Indented
            add_rect(slide, 0.6, y + 0.05, 0.05, 0.3, ORANGE)
            add_text(slide, item[2:].strip(), 0.75, y, 11.8, 0.38,
                     size=14, color=DARK)
            y += 0.42
        else:
            # Main bullet
            add_rect(slide, 0.5, y + 0.1, 0.18, 0.18, accent_color)
            add_text(slide, item, 0.8, y, 12, 0.38, size=15, color=DARK)
            y += 0.42
    return slide

def two_col_slide(title, left_items, right_items,
                  left_head="", right_head="", accent=BLUE):
    slide = prs.slides.add_slide(BLANK)
    add_rect(slide, 0, 0, 13.33, 1.1, accent)
    add_rect(slide, 0, 7.2, 13.33, 0.3, NAVY)
    add_text(slide, title, 0.5, 0.15, 12.3, 0.85, size=26, bold=True, color=WHITE)
    add_text(slide, "FleetPulse | NIT Trichy Hackathon", 0.5, 7.22, 8, 0.25,
             size=10, color=RGBColor(0xCC, 0xCC, 0xCC), italic=True)

    # Divider
    add_rect(slide, 6.6, 1.2, 0.04, 5.8, RGBColor(0xCC, 0xCC, 0xCC))

    if left_head:
        add_text(slide, left_head, 0.5, 1.2, 5.9, 0.4,
                 size=14, bold=True, color=accent)
    if right_head:
        add_text(slide, right_head, 6.8, 1.2, 6.2, 0.4,
                 size=14, bold=True, color=accent)

    ly = 1.7 if left_head else 1.3
    for item in left_items:
        add_rect(slide, 0.5, ly + 0.1, 0.15, 0.15, accent)
        add_text(slide, item, 0.75, ly, 5.7, 0.38, size=14, color=DARK)
        ly += 0.42

    ry = 1.7 if right_head else 1.3
    for item in right_items:
        add_rect(slide, 6.8, ry + 0.1, 0.15, 0.15, accent)
        add_text(slide, item, 7.05, ry, 6, 0.38, size=14, color=DARK)
        ry += 0.42

def kpi_slide(title, kpis, accent=BLUE):
    """kpis = list of (label, value, color) tuples, max 6"""
    slide = prs.slides.add_slide(BLANK)
    add_rect(slide, 0, 0, 13.33, 1.1, accent)
    add_rect(slide, 0, 7.2, 13.33, 0.3, NAVY)
    add_text(slide, title, 0.5, 0.15, 12.3, 0.85, size=26, bold=True, color=WHITE)
    add_text(slide, "FleetPulse | NIT Trichy Hackathon", 0.5, 7.22, 8, 0.25,
             size=10, color=RGBColor(0xCC, 0xCC, 0xCC), italic=True)

    n = len(kpis)
    cols = 3
    rows = (n + cols - 1) // cols
    box_w = 3.8
    box_h = 2.2
    x_starts = [0.5, 4.75, 9.0][:cols]
    y_start  = 1.4

    for i, (label, value, col) in enumerate(kpis):
        col_i = i % cols
        row_i = i // cols
        bx = x_starts[col_i]
        by = y_start + row_i * (box_h + 0.2)
        add_rect(slide, bx, by, box_w, box_h, LGRAY)
        add_rect(slide, bx, by, box_w, 0.08, col)
        add_text(slide, value, bx + 0.1, by + 0.2, box_w - 0.2, 1.1,
                 size=32, bold=True, color=col, align=PP_ALIGN.CENTER)
        add_text(slide, label, bx + 0.1, by + 1.4, box_w - 0.2, 0.6,
                 size=13, color=DARK, align=PP_ALIGN.CENTER)

    return slide

# ═════════════════════════════════════════════════════════════════════════════
# SLIDE 1 - Title
# ═════════════════════════════════════════════════════════════════════════════
title_slide(
    "FleetPulse",
    "Enterprise Cloud Lakehouse & Real-Time Telematics\nStreaming Engine for Fleet Logistics",
    "NIT Trichy Campus Hackathon  |  Cloud Data Engineering Track"
)

# ═════════════════════════════════════════════════════════════════════════════
# SLIDE 2 - Problem Statement
# ═════════════════════════════════════════════════════════════════════════════
content_slide(
    "The Problem - Why This Matters",
    [
        "92 Class-8 heavy trucks | 3-5% net margin | Fuel = 30-40% of total OpEx",
        "Fuel theft & inefficiency drain $100K-$180K per year per fleet",
        "Unplanned breakdowns cost $450-$1,000+ per truck per day",
        "No real-time visibility into fuel anomalies or vehicle health",
        "##Our Solution: FleetPulse",
        "An automated Medallion Lakehouse that detects pilferage, scores vehicle",
        "health daily, and surfaces actionable alerts on a live dashboard.",
    ],
    RED
)

# ═════════════════════════════════════════════════════════════════════════════
# SLIDE 3 - Architecture Overview
# ═════════════════════════════════════════════════════════════════════════════
content_slide(
    "Architecture - Medallion Lakehouse",
    [
        "##Bronze Layer  -  Raw Immutable Snapshot",
        ">> 7 source CSVs ingested as Parquet with _ingested_at timestamp",
        ">> Columnar format: 5-10x smaller than CSV, 10-100x faster to query",
        "##Silver Layer  -  Clean, Validated, SCD Type 2",
        ">> Data quality checks: null check, range check, referential integrity",
        ">> Dead-Letter Queue (DLQ) for bad records - never silently dropped",
        ">> SCD Type 2 on dim_truck: full status-change history preserved",
        "##Gold Layer  -  Analytical Facts & Business Rules",
        ">> Fuel anomaly detection, MRI scores, cost-per-mile, driver scorecard",
        ">> One Big Table (OBT) for fast dashboard queries",
    ],
    BLUE
)

# ═════════════════════════════════════════════════════════════════════════════
# SLIDE 4 - Data Model (Kimball Star Schema)
# ═════════════════════════════════════════════════════════════════════════════
two_col_slide(
    "Data Model - Kimball Star Schema",
    left_items=[
        "fact_trips  (10,000+ records)",
        "fact_fuel_transactions  (20,000+ records)",
        "fact_maintenance  (2,920 records)",
    ],
    right_items=[
        "dim_truck  (SCD Type 2 - 106 rows)",
        "dim_driver  (120 drivers)",
        "dim_facility  (20 terminals)",
        "dim_route  (50 routes)",
    ],
    left_head="FACT TABLES",
    right_head="DIMENSION TABLES",
    accent=BLUE
)

# ═════════════════════════════════════════════════════════════════════════════
# SLIDE 5 - SCD Type 2 Deep Dive
# ═════════════════════════════════════════════════════════════════════════════
content_slide(
    "SCD Type 2 - Truck History Tracking",
    [
        "Slowly Changing Dimension Type 2 preserves the full change history",
        "##Without SCD2: overwriting Active -> In Shop loses history forever",
        "##With SCD2 (our implementation):",
        ">> Add surrogate key (truck_sk), effective_start, effective_end, is_current",
        ">> Status change: close old row (effective_end=today, is_current=0)",
        ">> Add new row (effective_start=today, effective_end=9999-12-31, is_current=1)",
        "Result: 92 raw trucks become 106 Silver rows (14 historical rows added)",
        "Dashboard filter: WHERE is_current = 1  ->  always latest state",
    ],
    BLUE
)

# ═════════════════════════════════════════════════════════════════════════════
# SLIDE 6 - Business Rules
# ═════════════════════════════════════════════════════════════════════════════
two_col_slide(
    "Business Rules - Directly From Problem Statement",
    left_items=[
        "RULE 1: MPG < 5.2  ->  Low Efficiency Alert",
        "MPG = Distance Miles / Gallons",
        "RULE 2: Gallons > 300  ->  PILFERAGE Alert",
        "Exceeds physical dual-tank capacity",
        "RULE 3: Odometer < 0  ->  Manipulation Alert",
        "Impossible reading = tampered data",
    ],
    right_items=[
        "MRI = 0.40 x (Miles/15000)",
        "    + 0.35 x (Unscheduled/3)",
        "    + 0.25 x Idle Ratio",
        "MRI >= 1.0  ->  HIGH RISK",
        "Truck blocked from dispatch",
        "Score computed daily per truck",
    ],
    left_head="FUEL ANOMALY DETECTION",
    right_head="MAINTENANCE RISK INDEX (MRI)",
    accent=RED
)

# ═════════════════════════════════════════════════════════════════════════════
# SLIDE 7 - Data Quality & DLQ
# ═════════════════════════════════════════════════════════════════════════════
content_slide(
    "Data Quality & Dead-Letter Queue",
    [
        "Every bad record is quarantined to data/dlq/ with a reason tag",
        "##Checks applied at Silver layer:",
        ">> trips: distance > 0, timestamps valid, speed <= 120 mph",
        ">> trips: truck_id / driver_id / route_id must reference known records",
        ">> fuel: gallons <= 300, odometer >= 0, no nulls",
        ">> maintenance: truck_id must be in dim_truck",
        "##DLQ is industry standard (Kafka, AWS SQS, Azure Service Bus)",
        "Pipeline never crashes on bad data - always auditable",
        "18 pytest unit tests confirm all rules pass: 18/18 GREEN",
    ],
    GREEN
)

# ═════════════════════════════════════════════════════════════════════════════
# SLIDE 8 - KPI Results
# ═════════════════════════════════════════════════════════════════════════════
kpi_slide(
    "Live Results - What The Pipeline Found",
    [
        ("Total Trips Processed",    "10,000+",  BLUE),
        ("Fuel Transactions",        "20,000+",  BLUE),
        ("Pilferage Alerts",         "~200",     RED),
        ("High Risk Trucks (MRI)",   "~12",      RED),
        ("Drivers Ranked",           "120",      GREEN),
        ("Unit Tests Passing",       "18 / 18",  GREEN),
    ],
    NAVY
)

# ═════════════════════════════════════════════════════════════════════════════
# SLIDE 9 - Dashboard
# ═════════════════════════════════════════════════════════════════════════════
content_slide(
    "Interactive Dashboard - 5 Pages",
    [
        "Built with Streamlit + Plotly - runs in browser, no installation needed",
        "##Page 1: Fleet Overview  - KPI tiles + monthly trip trend + status breakdown",
        "##Page 2: Fuel Anomalies  - pilferage table + MPG histogram + alert counts",
        "##Page 3: Vehicle Health  - MRI leaderboard + dispatch-blocked trucks list",
        "##Page 4: Cost Intelligence  - cost-per-mile + fuel vs repair breakdown",
        "##Page 5: Driver Scorecard  - efficiency ranking + safety vs on-time scatter",
        "Command:  streamlit run dashboard/app.py",
        "Opens instantly at  http://localhost:8501",
    ],
    BLUE
)

# ═════════════════════════════════════════════════════════════════════════════
# SLIDE 10 - Tech Stack
# ═════════════════════════════════════════════════════════════════════════════
two_col_slide(
    "Technology Stack - Simple & Portable",
    left_items=[
        "Python 3.12",
        "Pandas (data processing)",
        "Parquet / PyArrow (storage)",
        "Streamlit (dashboard)",
        "Plotly (charts)",
        "Pytest (18 unit tests)",
    ],
    right_items=[
        "Local paths -> swap for S3 / ADLS / GCS",
        "No Spark, no Docker, no Kafka needed",
        "Same Parquet files work on all clouds",
        "Medallion pattern = Databricks standard",
        "Runs in < 60 sec on any laptop",
        "One command:  python pipeline/run_pipeline.py",
    ],
    left_head="TOOLS USED",
    right_head="CLOUD PORTABILITY",
    accent=BLUE
)

# ═════════════════════════════════════════════════════════════════════════════
# SLIDE 11 - ROI
# ═════════════════════════════════════════════════════════════════════════════
kpi_slide(
    "Business ROI - Quantified Savings",
    [
        ("Fuel Pilferage\nRecovered / Year",   "$180,000",   RED),
        ("Breakdown Cost\nAvoided / Year",     "$65K-$144K", ORANGE),
        ("On-Time Delivery\nImprovement",      "+8-12%",     GREEN),
        ("Fleet Size",                         "92 trucks",  BLUE),
        ("Data Records\nProcessed",            "32,000+",    BLUE),
        ("Pipeline Runtime",                   "< 60 sec",   GREEN),
    ],
    NAVY
)

# ═════════════════════════════════════════════════════════════════════════════
# SLIDE 12 - Rubric Coverage
# ═════════════════════════════════════════════════════════════════════════════
content_slide(
    "Rubric Coverage - 100 Points",
    [
        "Data Modeling & SCD Type 2  (25 pts)  ->  COMPLETE",
        ">> Kimball star schema: 3 facts + 4 dims | SCD2 on dim_truck | FK integrity",
        "Lakehouse Architecture & ACID  (30 pts)  ->  COMPLETE",
        ">> Bronze/Silver/Gold pipeline | Idempotent reruns | Parquet open format",
        "Cloud-Agnostic Infrastructure & DQ  (25 pts)  ->  COMPLETE",
        ">> Portable paths | 18 pytest DQ checks | DLQ quarantine",
        "Analytics UI & Commercial Pitch  (20 pts)  ->  COMPLETE",
        ">> 5-page Streamlit dashboard | ROI quantified at $245K-$324K / year",
    ],
    GREEN
)

# ═════════════════════════════════════════════════════════════════════════════
# SLIDE 13 - Thank You
# ═════════════════════════════════════════════════════════════════════════════
slide = prs.slides.add_slide(BLANK)
add_rect(slide, 0, 0, 13.33, 7.5, NAVY)
add_rect(slide, 0, 5.8, 13.33, 0.08, ORANGE)
add_text(slide, "Thank You", 0.8, 1.6, 11.5, 1.6,
         size=52, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
add_text(slide, "FleetPulse | Enterprise Fleet Analytics", 0.8, 3.3, 11.5, 0.8,
         size=22, color=RGBColor(0xCC, 0xDD, 0xFF), align=PP_ALIGN.CENTER)
add_text(slide, "python pipeline/run_pipeline.py   |   streamlit run dashboard/app.py",
         0.8, 4.3, 11.5, 0.6, size=16, color=ORANGE,
         align=PP_ALIGN.CENTER, italic=True)
add_text(slide, "NIT Trichy Campus Hackathon  |  Cloud Data Engineering Track",
         0.8, 5.1, 11.5, 0.5, size=13, italic=True,
         color=RGBColor(0xAA, 0xBB, 0xDD), align=PP_ALIGN.CENTER)

# ── Save ──────────────────────────────────────────────────────────────────────
prs.save(OUT)
print("PPT saved: " + OUT)
print("Slides: %d" % len(prs.slides))
