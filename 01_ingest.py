"""
01_ingest.py — Data Ingestion Script (Steps 2 & 3)
====================================================
This script handles the FIRST stage of the data pipeline:
  1. Call the Open Meteo Weather API (HTTP GET request)
  2. Parse the JSON response
  3. Save the raw response to disk  →  Bronze / Raw Layer

WHY THIS MATTERS IN REAL DATA ENGINEERING:
------------------------------------------
- Data ingestion is the ENTRY POINT of every pipeline.
- We ALWAYS save the raw API response before doing anything else.
  This is called the "Bronze Layer" or "Raw Layer".
- If our transformation logic has a bug, we can always re-process
  from the raw data. This principle is called DATA IMMUTABILITY.
- Timestamped filenames allow INCREMENTAL ingestion — each run
  adds a new file instead of overwriting the previous one.
"""

import os
import json
import requests                      # HTTP library for making API calls
from datetime import datetime        # For generating timestamps

# Import our centralized configuration
import config


def fetch_weather_data():
    """
    Fetch current weather data from the Open Meteo API.

    HOW IT WORKS:
    - requests.get() sends an HTTP GET request to the API URL.
    - The API returns a JSON response containing weather data.
    - response.status_code tells us if the request succeeded (200 = OK).
    - response.json() parses the JSON string into a Python dictionary.

    RETURNS:
        dict: The parsed JSON response, or None if the request failed.
    """
    print(f"📡 Fetching weather data from: {config.API_URL}")

    # ── Send the HTTP GET request ──────────────────────────────────
    # This is equivalent to opening the URL in a browser.
    # The API processes our request and sends back weather data.
    response = requests.get(config.API_URL, timeout=30)

    # ── Check if the request was successful ────────────────────────
    # HTTP status codes:
    #   200 = Success
    #   400 = Bad request (wrong parameters)
    #   500 = Server error
    if response.status_code != 200:
        print(f"❌ API request failed with status code: {response.status_code}")
        print(f"   Response: {response.text}")
        return None

    # ── Parse the JSON response into a Python dictionary ───────────
    # JSON (JavaScript Object Notation) is the standard format for
    # API responses. It maps directly to Python dicts and lists.
    data = response.json()

    print("✅ Successfully fetched weather data!")
    print(f"   Temperature: {data['current_weather']['temperature']}°C")
    print(f"   Wind Speed:  {data['current_weather']['windspeed']} km/h")
    print(f"   Time:        {data['current_weather']['time']}")

    return data


def save_raw_data(data):
    """
    Save the raw API response as a JSON file in the Bronze Layer.

    BRONZE LAYER EXPLAINED:
    -----------------------
    The Bronze Layer is the first storage layer in a data lakehouse.
    It stores data EXACTLY as it was received from the source.

    Key principles:
      1. NEVER modify raw data — store it as-is.
      2. Use TIMESTAMPED filenames — so each ingestion run creates
         a new file (incremental ingestion).
      3. Keep raw data FOREVER (or as long as retention policy allows).
         It's your safety net if downstream processing has bugs.

    In enterprise systems, the Bronze Layer is often:
      - An S3 bucket (AWS)
      - Azure Data Lake Storage (Azure)
      - Google Cloud Storage (GCP)
      - A Hadoop HDFS directory

    ARGS:
        data (dict): The raw API response to save.

    RETURNS:
        str: The file path where the data was saved.
    """
    # ── Create the raw data directory if it doesn't exist ──────────
    # os.makedirs with exist_ok=True is safe to call multiple times.
    os.makedirs(config.RAW_DATA_DIR, exist_ok=True)

    # ── Generate a timestamped filename ────────────────────────────
    # Example: weather_20260306_013000.json
    # This ensures each pipeline run creates a UNIQUE file.
    # In production, you might also include the source name or batch ID.
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"weather_{timestamp}.json"
    filepath = os.path.join(config.RAW_DATA_DIR, filename)

    # ── Add ingestion metadata to the raw data ─────────────────────
    # We wrap the API response with metadata so we know WHEN and
    # FROM WHERE this data was ingested. This is a common pattern.
    raw_record = {
        "ingestion_timestamp": datetime.now().isoformat(),
        "source": config.API_URL,
        "city": config.CITY_NAME,
        "raw_response": data
    }

    # ── Write the JSON to disk ─────────────────────────────────────
    # json.dump() serializes the Python dict to a JSON file.
    # indent=2 makes the file human-readable (pretty-printed).
    with open(filepath, "w") as f:
        json.dump(raw_record, f, indent=2)

    # ── Also save as "latest" for convenience ──────────────────────
    # This makes it easy to quickly inspect the most recent data.
    with open(config.LATEST_RAW_FILE, "w") as f:
        json.dump(raw_record, f, indent=2)

    print(f"💾 Raw data saved to: {filepath}")
    print(f"💾 Latest copy saved to: {config.LATEST_RAW_FILE}")

    return filepath


def run_ingestion():
    """
    Main ingestion function — orchestrates fetch + save.

    This function represents a single "run" of the ingestion step.
    In a real pipeline, this would be triggered by:
      - A cron job (Linux scheduler)
      - Apache Airflow DAG
      - Azure Data Factory pipeline trigger
      - Databricks workflow
    """
    print("=" * 60)
    print("  STEP 1: DATA INGESTION (Bronze Layer)")
    print("=" * 60)

    # ── Step A: Fetch data from the API ────────────────────────────
    data = fetch_weather_data()

    if data is None:
        print("⚠️  Ingestion failed. No data to save.")
        return None

    # ── Step B: Save raw data to Bronze Layer ──────────────────────
    filepath = save_raw_data(data)

    print(f"\n✅ Ingestion complete! Raw file: {filepath}\n")
    return filepath


# ──────────────────────────────────────────────────────────────
# Entry Point
# ──────────────────────────────────────────────────────────────
# This block runs ONLY when you execute this script directly:
#   python 01_ingest.py
# It does NOT run when this file is imported by another script.
if __name__ == "__main__":
    run_ingestion()
