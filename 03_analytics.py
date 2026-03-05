"""
03_analytics.py — Analytics & Aggregation Script (Step 6)
==========================================================
This script handles the THIRD stage of the data pipeline:
  1. Load the clean data from the Silver Layer
  2. Compute aggregations and analytics
  3. Save the analytics dataset  →  Gold / Analytics Layer

GOLD LAYER EXPLAINED:
---------------------
The Gold Layer contains BUSINESS-READY, AGGREGATED data.
It answers specific business questions and is optimized for:
  - Dashboards (Tableau, Power BI, Looker)
  - Reports (daily summaries, KPI tracking)
  - Machine learning feature stores
  - Direct consumption by stakeholders

Compared to Silver:
  - Silver = clean, detailed, row-level data
  - Gold   = aggregated, summarized, insight-ready data

Think of it as: Silver = all transactions, Gold = monthly revenue report.

In enterprise systems, the Gold Layer often lives in:
  - A data warehouse (Snowflake, BigQuery, Redshift)
  - A serving database (PostgreSQL, MySQL)
  - A feature store (for ML models)
"""

import os
import pandas as pd
from datetime import datetime

import config


def load_silver_data():
    """
    Load the clean data from the Silver Layer.

    RETURNS:
        pandas.DataFrame: The clean weather data, or empty DataFrame.
    """
    if not os.path.exists(config.CLEAN_CSV_FILE):
        print("⚠️  Silver Layer file not found!")
        print(f"   Expected: {config.CLEAN_CSV_FILE}")
        print("   Run 02_transform.py first.")
        return pd.DataFrame()

    # ── Read the CSV file ──────────────────────────────────────────
    # parse_dates converts date columns from strings to datetime objects.
    df = pd.read_csv(
        config.CLEAN_CSV_FILE,
        parse_dates=["observation_time", "ingestion_timestamp"]
    )

    print(f"📂 Loaded {len(df)} rows from Silver Layer")
    return df


def compute_analytics(df):
    """
    Compute analytics aggregations from the Silver data.

    WHAT WE COMPUTE:
    ----------------
    1. Average temperature        — What's the typical temperature?
    2. Max / Min temperature       — What are the extremes?
    3. Average wind speed          — How windy is it typically?
    4. Max wind speed              — What's the peak wind?
    5. Most common weather condition — What's the dominant weather?
    6. Record count                — How many observations do we have?
    7. Time range                  — What period does the data cover?

    In real analytics pipelines, you'd compute things like:
      - Rolling averages (7-day, 30-day)
      - Year-over-year comparisons
      - Anomaly detection (is this temperature unusual?)
      - Trend analysis (is it getting hotter?)

    ARGS:
        df (pandas.DataFrame): Silver Layer data.

    RETURNS:
        pandas.DataFrame: Analytics summary.
    """
    if df.empty:
        return pd.DataFrame()

    print("\n📊 Computing analytics...")

    # ── Basic statistics ───────────────────────────────────────────
    # .mean(), .max(), .min() are Pandas aggregation functions.
    # They work on numeric columns and are equivalent to SQL's
    # AVG(), MAX(), MIN() functions.
    avg_temp = df["temperature_c"].mean()
    max_temp = df["temperature_c"].max()
    min_temp = df["temperature_c"].min()

    avg_wind = df["windspeed_kmh"].mean()
    max_wind = df["windspeed_kmh"].max()

    # ── Most common weather condition ──────────────────────────────
    # .mode() returns the most frequent value in a column.
    # This is like SQL's: SELECT weather_description, COUNT(*)
    #                      GROUP BY weather_description
    #                      ORDER BY COUNT(*) DESC LIMIT 1
    most_common_weather = df["weather_description"].mode()
    most_common_weather = most_common_weather.iloc[0] if not most_common_weather.empty else "N/A"

    # ── Time range ─────────────────────────────────────────────────
    earliest = df["observation_time"].min()
    latest = df["observation_time"].max()
    total_observations = len(df)

    # ── Build the summary DataFrame ────────────────────────────────
    # We structure this as a DataFrame so it can be saved as CSV.
    summary = pd.DataFrame([{
        "report_generated_at":   datetime.now().isoformat(),
        "city":                  config.CITY_NAME,
        "total_observations":    total_observations,
        "observation_start":     str(earliest),
        "observation_end":       str(latest),
        "avg_temperature_c":     round(avg_temp, 2),
        "max_temperature_c":     max_temp,
        "min_temperature_c":     min_temp,
        "avg_windspeed_kmh":     round(avg_wind, 2),
        "max_windspeed_kmh":     max_wind,
        "most_common_weather":   most_common_weather,
    }])

    # ── Print the summary ──────────────────────────────────────────
    print("\n" + "─" * 50)
    print("  📈  WEATHER ANALYTICS SUMMARY")
    print("─" * 50)
    print(f"  City:              {config.CITY_NAME}")
    print(f"  Observations:      {total_observations}")
    print(f"  Period:            {earliest} → {latest}")
    print(f"  Avg Temperature:   {avg_temp:.2f}°C")
    print(f"  Max Temperature:   {max_temp}°C")
    print(f"  Min Temperature:   {min_temp}°C")
    print(f"  Avg Wind Speed:    {avg_wind:.2f} km/h")
    print(f"  Max Wind Speed:    {max_wind} km/h")
    print(f"  Most Common:       {most_common_weather}")
    print("─" * 50)

    return summary


def save_analytics(summary_df):
    """
    Save the analytics summary to the Gold Layer.

    ARGS:
        summary_df (pandas.DataFrame): The analytics summary.
    """
    if summary_df.empty:
        print("⚠️  No analytics to save!")
        return

    os.makedirs(config.ANALYTICS_DATA_DIR, exist_ok=True)

    summary_df.to_csv(config.SUMMARY_CSV_FILE, index=False)

    print(f"\n💾 Analytics saved to: {config.SUMMARY_CSV_FILE}")


def run_analytics():
    """
    Main analytics function — orchestrates load → compute → save.
    """
    print("=" * 60)
    print("  STEP 3: ANALYTICS (Gold Layer)")
    print("=" * 60)

    # ── Step A: Load Silver data ───────────────────────────────────
    df = load_silver_data()

    if df.empty:
        print("⚠️  Nothing to analyze.")
        return None

    # ── Step B: Compute analytics ──────────────────────────────────
    summary = compute_analytics(df)

    # ── Step C: Save Gold Layer ────────────────────────────────────
    save_analytics(summary)

    print(f"\n✅ Analytics complete!\n")
    return summary


# ──────────────────────────────────────────────────────────────
# Entry Point
# ──────────────────────────────────────────────────────────────
if __name__ == "__main__":
    run_analytics()
