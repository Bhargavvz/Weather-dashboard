"""
config.py — Central Configuration for the Weather Data Pipeline
================================================================
This file stores all configuration constants in one place.
In real-world pipelines, config is often managed via:
  - Environment variables (for secrets like API keys)
  - YAML/JSON config files
  - Tools like AWS Parameter Store, Azure Key Vault, etc.

For this project, we keep it simple with Python constants.
"""

import os

# ──────────────────────────────────────────────────────────────
# API Configuration
# ──────────────────────────────────────────────────────────────
# Open Meteo is a free weather API — no API key required.
# In production, most APIs require authentication (API keys, OAuth tokens).
API_BASE_URL = "https://api.open-meteo.com/v1/forecast"

# Coordinates for Hyderabad, India (latitude, longitude)
# You can change these to any city's coordinates.
LATITUDE = 17.38
LONGITUDE = 78.48

# The full API URL with query parameters
API_URL = (
    f"{API_BASE_URL}"
    f"?latitude={LATITUDE}"
    f"&longitude={LONGITUDE}"
    f"&current_weather=true"
)

# City name — used as a label in the processed data
CITY_NAME = "Hyderabad"

# ──────────────────────────────────────────────────────────────
# Folder Paths  (Bronze / Silver / Gold layers)
# ──────────────────────────────────────────────────────────────
# os.path.dirname(__file__) gives us the folder where THIS file lives,
# so all paths are relative to the project root.
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))

RAW_DATA_DIR = os.path.join(PROJECT_ROOT, "data", "raw")           # Bronze
PROCESSED_DATA_DIR = os.path.join(PROJECT_ROOT, "data", "processed")  # Silver
ANALYTICS_DATA_DIR = os.path.join(PROJECT_ROOT, "data", "analytics")  # Gold

# ──────────────────────────────────────────────────────────────
# File Names
# ──────────────────────────────────────────────────────────────
LATEST_RAW_FILE = os.path.join(RAW_DATA_DIR, "weather_latest.json")
CLEAN_CSV_FILE = os.path.join(PROCESSED_DATA_DIR, "weather_clean.csv")
SUMMARY_CSV_FILE = os.path.join(ANALYTICS_DATA_DIR, "weather_summary.csv")
