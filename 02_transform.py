"""
02_transform.py — Data Transformation Script (Steps 4 & 5)
============================================================
This script handles the SECOND stage of the data pipeline:
  1. Load raw JSON files from the Bronze Layer
  2. Extract and clean relevant fields
  3. Transform into a structured tabular format
  4. Save as a CSV file  →  Silver / Clean Layer

ETL (Extract, Transform, Load) EXPLAINED:
------------------------------------------
This script performs classic ETL:
  - EXTRACT:   Read raw data from Bronze Layer (JSON files)
  - TRANSFORM: Clean, filter, and reshape the data
  - LOAD:      Write the result to the Silver Layer (CSV file)

In enterprise pipelines, ETL is done with tools like:
  - Apache Spark (PySpark) — for terabytes of data
  - dbt (data build tool) — for SQL-based transformations
  - Pandas — for smaller datasets (what we use here)
  - AWS Glue, Azure Data Factory — managed ETL services

SILVER LAYER EXPLAINED:
-----------------------
The Silver Layer contains CLEANED, VALIDATED, STRUCTURED data.
Compared to Bronze:
  - Irrelevant fields are removed
  - Data types are correct (strings → dates, etc.)
  - Column names are standardized
  - Duplicates are handled
  - Data is in a query-friendly format (CSV, Parquet, Delta)

Think of it as: Bronze = raw ingredients, Silver = prepped ingredients.
"""

import os
import json
import glob                            # For finding multiple files by pattern
import pandas as pd                    # Data manipulation library
from datetime import datetime

import config


def load_raw_files():
    """
    Load ALL raw JSON files from the Bronze Layer.

    WHY LOAD ALL FILES?
    -------------------
    In incremental pipelines, each run adds a new JSON file.
    When we transform data, we read ALL available raw files
    to build a COMPLETE dataset. This is sometimes called
    "full refresh" of the Silver Layer.

    In more advanced pipelines, you'd track which files have
    already been processed (using watermarks or checkpoints)
    and only process NEW files. That's called "incremental processing".

    RETURNS:
        list: A list of parsed raw records (Python dicts).
    """
    # ── Find all JSON files in the raw data directory ──────────────
    # glob.glob() returns a list of file paths matching the pattern.
    # The pattern "*.json" matches any file ending in .json.
    pattern = os.path.join(config.RAW_DATA_DIR, "weather_*.json")
    raw_files = sorted(glob.glob(pattern))

    # Exclude the "latest" convenience copy to avoid duplicates
    raw_files = [f for f in raw_files if "weather_latest.json" not in f]

    if not raw_files:
        print("⚠️  No raw files found in Bronze Layer!")
        print(f"   Looked in: {config.RAW_DATA_DIR}")
        return []

    print(f"📂 Found {len(raw_files)} raw file(s) in Bronze Layer")

    # ── Read and parse each JSON file ──────────────────────────────
    records = []
    for filepath in raw_files:
        with open(filepath, "r") as f:
            record = json.load(f)       # Parse JSON → Python dict
            records.append(record)
        print(f"   ✔ Loaded: {os.path.basename(filepath)}")

    return records


def transform_to_dataframe(records):
    """
    Transform raw records into a clean Pandas DataFrame.

    WHAT HAPPENS HERE:
    ------------------
    Raw API responses are nested dictionaries. We need to:
      1. EXTRACT the fields we care about (temperature, windspeed, etc.)
      2. FLATTEN the nested structure into a flat table
      3. ADD metadata columns (city, ingestion timestamp)
      4. CONVERT data types (strings → proper types)

    This is the core "T" (Transform) in ETL.

    ARGS:
        records (list): Raw records loaded from Bronze Layer.

    RETURNS:
        pandas.DataFrame: A clean, structured DataFrame.
    """
    if not records:
        return pd.DataFrame()

    # ── Extract relevant fields from each raw record ───────────────
    # The raw API response has this structure:
    # {
    #   "ingestion_timestamp": "...",
    #   "city": "Hyderabad",
    #   "raw_response": {
    #     "current_weather": {
    #       "temperature": 28.5,
    #       "windspeed": 12.3,
    #       "weathercode": 0,
    #       "time": "2026-03-06T01:30"
    #     },
    #     "latitude": 17.38,
    #     "longitude": 78.48
    #   }
    # }
    clean_rows = []
    for record in records:
        # Navigate into the nested structure to get current_weather
        current = record["raw_response"]["current_weather"]

        # Build a flat dictionary with only the columns we need
        row = {
            "city":                 record.get("city", "Unknown"),
            "latitude":            record["raw_response"].get("latitude"),
            "longitude":           record["raw_response"].get("longitude"),
            "temperature_c":       current.get("temperature"),
            "windspeed_kmh":       current.get("windspeed"),
            "wind_direction_deg":  current.get("winddirection"),
            "weather_code":        current.get("weathercode"),
            "observation_time":    current.get("time"),
            "ingestion_timestamp": record.get("ingestion_timestamp"),
        }
        clean_rows.append(row)

    # ── Create a Pandas DataFrame from the list of dicts ───────────
    # A DataFrame is a 2D table (like an Excel spreadsheet or SQL table).
    # Each dict becomes a row; keys become column names.
    df = pd.DataFrame(clean_rows)

    # ── Convert data types ─────────────────────────────────────────
    # Proper data types are essential for accurate analysis.
    # pd.to_datetime() converts strings like "2026-03-06T01:30" to
    # datetime objects, enabling time-based operations.
    df["observation_time"] = pd.to_datetime(df["observation_time"])
    df["ingestion_timestamp"] = pd.to_datetime(df["ingestion_timestamp"])

    # ── Add a human-readable weather description ───────────────────
    # Weather codes from Open Meteo map to weather conditions.
    # This is an example of ENRICHMENT — adding derived columns.
    weather_descriptions = {
        0: "Clear sky",
        1: "Mainly clear",
        2: "Partly cloudy",
        3: "Overcast",
        45: "Foggy",
        48: "Depositing rime fog",
        51: "Light drizzle",
        53: "Moderate drizzle",
        55: "Dense drizzle",
        61: "Slight rain",
        63: "Moderate rain",
        65: "Heavy rain",
        71: "Slight snow",
        73: "Moderate snow",
        75: "Heavy snow",
        80: "Slight rain showers",
        81: "Moderate rain showers",
        82: "Violent rain showers",
        95: "Thunderstorm",
        96: "Thunderstorm with slight hail",
        99: "Thunderstorm with heavy hail",
    }
    df["weather_description"] = df["weather_code"].map(weather_descriptions)
    df["weather_description"] = df["weather_description"].fillna("Unknown")

    print(f"\n📊 Transformed DataFrame: {len(df)} rows × {len(df.columns)} columns")
    print(df.to_string(index=False))

    return df


def save_clean_data(df):
    """
    Save the clean DataFrame to the Silver Layer as CSV.

    WHY CSV?
    --------
    CSV is simple and human-readable. In production, you'd use:
      - Parquet — columnar format, much faster for analytics
      - Delta Lake — adds ACID transactions on top of Parquet
      - Avro — good for streaming data

    WHY SEPARATE FROM RAW?
    ----------------------
    Keeping raw and processed data separate is essential because:
      1. Raw data is your "source of truth" — never modify it.
      2. Processed data can be REGENERATED from raw data anytime.
      3. Different teams may need different transformations.
      4. Storage is cheap; re-processing is expensive.

    ARGS:
        df (pandas.DataFrame): The clean DataFrame to save.
    """
    if df.empty:
        print("⚠️  No data to save!")
        return

    # ── Create the processed data directory ────────────────────────
    os.makedirs(config.PROCESSED_DATA_DIR, exist_ok=True)

    # ── Save to CSV ────────────────────────────────────────────────
    # index=False prevents Pandas from adding a numeric index column.
    # In an incremental pipeline, you might use mode='a' (append)
    # and header=False to add rows to an existing file.
    df.to_csv(config.CLEAN_CSV_FILE, index=False)

    print(f"\n💾 Clean data saved to: {config.CLEAN_CSV_FILE}")


def run_transformation():
    """
    Main transformation function — orchestrates load → transform → save.
    """
    print("=" * 60)
    print("  STEP 2: DATA TRANSFORMATION (Silver Layer)")
    print("=" * 60)

    # ── Step A: Load raw data from Bronze Layer ────────────────────
    records = load_raw_files()

    if not records:
        print("⚠️  Nothing to transform.")
        return None

    # ── Step B: Transform into a clean DataFrame ───────────────────
    df = transform_to_dataframe(records)

    # ── Step C: Save to Silver Layer ───────────────────────────────
    save_clean_data(df)

    print(f"\n✅ Transformation complete!\n")
    return df


# ──────────────────────────────────────────────────────────────
# Entry Point
# ──────────────────────────────────────────────────────────────
if __name__ == "__main__":
    run_transformation()
