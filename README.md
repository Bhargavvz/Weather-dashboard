# 🌦️ Weather Data Pipeline — A Hands-On Data Engineering Tutorial

> **Build a mini end-to-end data engineering pipeline** using the Open Meteo Weather API.
> Learn how real-world data pipelines work: ingestion, storage, transformation, and analytics.

---

## 📐 Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    WEATHER DATA PIPELINE                     │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│   ☁️  Open Meteo API  (Data Source)                         │
│        │                                                    │
│        ▼                                                    │
│   📡  01_ingest.py   ──→  data/raw/*.json     (BRONZE)     │
│        │                   Raw API responses                │
│        ▼                                                    │
│   🔧  02_transform.py ──→ data/processed/     (SILVER)     │
│        │                   weather_clean.csv                │
│        ▼                                                    │
│   📊  03_analytics.py ──→ data/analytics/      (GOLD)      │
│                            weather_summary.csv              │
│                                                             │
│   🔄  run_pipeline.py  ── Orchestrates all steps            │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

### How This Relates to Enterprise Pipelines

| This Project | Enterprise Equivalent |
|---|---|
| Open Meteo API | Kafka, databases, SaaS APIs, IoT sensors |
| `01_ingest.py` | Spark Streaming, Fivetran, Airbyte, custom connectors |
| JSON files in `data/raw/` | S3, Azure Data Lake, GCS, HDFS |
| `02_transform.py` | Spark jobs, dbt models, AWS Glue scripts |
| CSV in `data/processed/` | Delta Lake, Parquet in a data lake |
| `03_analytics.py` | Aggregation tables in Snowflake/BigQuery |
| `run_pipeline.py` | Airflow DAG, ADF pipeline, Databricks workflow |

---

## 📁 Project Structure

```
weather_pipeline/
├── README.md              ← You are here!
├── requirements.txt       ← Python dependencies
├── config.py              ← Central configuration (API URL, paths)
├── import_helper.py       ← Utility for importing numbered modules
├── 01_ingest.py           ← Step 1: API → Bronze Layer
├── 02_transform.py        ← Step 2: Bronze → Silver Layer
├── 03_analytics.py        ← Step 3: Silver → Gold Layer
├── run_pipeline.py        ← Orchestrator (runs all steps)
└── data/
    ├── raw/               ← 🥉 BRONZE: Raw JSON files
    ├── processed/         ← 🥈 SILVER: Clean CSV
    └── analytics/         ← 🥇 GOLD: Analytics summary
```

---

## Step 1 — Environment Setup

### What You Need

| Tool | What It Does |
|---|---|
| **Python 3.8+** | The programming language we write our pipeline in |
| **requests** | Makes HTTP calls to the Weather API |
| **pandas** | Loads, cleans, and analyzes tabular data |
| **pyspark** *(optional)* | Distributed data processing (industry standard for big data) |

### Install Dependencies

```bash
# Navigate to the project
cd weather_pipeline

# Install all required packages
pip install -r requirements.txt
```

#### What each library does:

- **`requests`** — The standard Python library for making HTTP requests. Every data pipeline that pulls data from an API uses something like this. In Java, the equivalent is `HttpClient`; in Scala, it's `sttp`.

- **`pandas`** — The go-to library for data manipulation in Python. Think of it as "Excel for programmers". It gives you DataFrames (tables with rows and columns) and powerful functions for filtering, grouping, joining, and aggregating data.

- **`pyspark`** — The Python API for Apache Spark, the industry standard for processing large datasets (terabytes+). While we use Pandas here for simplicity, real pipelines at scale use Spark. PySpark is listed in requirements for learning purposes.

---

## Step 2 — API Data Ingestion

> **File:** `01_ingest.py`

### What is Data Ingestion?

Data ingestion is the **first step in any data pipeline**. It's the process of collecting data from external sources and bringing it into your system.

Sources can be:
- **APIs** (what we do here)
- **Databases** (MySQL, PostgreSQL, MongoDB)
- **Files** (CSV uploads, FTP servers)
- **Streams** (Kafka, Kinesis, Event Hubs)

### How HTTP Requests Work

```
Your Script                    Open Meteo Server
    │                               │
    │── GET /v1/forecast?lat=... ──▶│
    │                               │── Processes request
    │◀── 200 OK + JSON response ───│
    │                               │
```

1. Our script sends an **HTTP GET request** to the API URL
2. The server processes our request and returns weather data
3. The response comes back as **JSON** (JavaScript Object Notation)
4. We parse the JSON into a Python dictionary

### The Code — Line by Line

```python
# Send the HTTP GET request to the API
response = requests.get(config.API_URL, timeout=30)
```
- `requests.get()` sends a GET request (like opening a URL in a browser)
- `timeout=30` prevents hanging if the server doesn't respond within 30 seconds
- The result is a `Response` object containing the server's reply

```python
# Check if the request was successful
if response.status_code != 200:
    print(f"❌ API request failed: {response.status_code}")
    return None
```
- HTTP status `200` means "OK, success"
- `400` means "bad request" (wrong parameters)
- `500` means "server error"
- In production, you'd also handle `429` (rate limited) with retries

```python
# Parse the JSON response into a Python dictionary
data = response.json()
```
- `.json()` converts the JSON text into a Python `dict`
- The resulting dictionary looks like:

```json
{
  "latitude": 17.38,
  "longitude": 78.48,
  "current_weather": {
    "temperature": 28.5,
    "windspeed": 12.3,
    "weathercode": 0,
    "time": "2026-03-06T01:30"
  }
}
```

### Run It

```bash
python 01_ingest.py
```

You'll see output like:
```
📡 Fetching weather data from: https://api.open-meteo.com/...
✅ Successfully fetched weather data!
   Temperature: 28.5°C
   Wind Speed:  12.3 km/h
💾 Raw data saved to: data/raw/weather_20260306_013000.json
```

---

## Step 3 — Raw Data Storage (Bronze Layer)

> **File:** `01_ingest.py` (second half)

### What is the Bronze Layer?

The **Bronze Layer** (also called Raw Layer) is the **first storage tier** in a data lakehouse architecture.

**Key principles:**
1. **Store data exactly as received** — Never modify raw data
2. **Timestamp every file** — Know when each record was ingested
3. **Keep it forever** — Raw data is your insurance policy. If downstream processing has bugs, you can always reprocess from raw.

### Why Preserve Raw Data?

Imagine you build a transformation that calculates "average temperature". Later, you discover a bug — you were dividing by the wrong number. If you kept the raw data, you just fix the bug and re-run. If you didn't, **the data is gone forever**.

> ⚠️ **Golden Rule:** Never throw away raw data. Storage is cheap; re-collecting data is expensive (or impossible).

### The Code — How We Save Raw Data

```python
# Generate a timestamped filename
timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
filename = f"weather_{timestamp}.json"
```
- Each pipeline run creates a **unique file** (e.g., `weather_20260306_013000.json`)
- This supports **incremental ingestion** — each run adds data, never overwrites

```python
# Wrap the raw data with metadata
raw_record = {
    "ingestion_timestamp": datetime.now().isoformat(),
    "source": config.API_URL,
    "city": config.CITY_NAME,
    "raw_response": data  # Original API response, untouched
}
```
- We wrap the API response with **metadata** (when, from where)
- The original data is preserved in `raw_response`
- This is a common pattern called **data lineage** — tracking where data came from

```python
# Write to disk as pretty-printed JSON
with open(filepath, "w") as f:
    json.dump(raw_record, f, indent=2)
```
- `json.dump()` serializes the Python dict to JSON format
- `indent=2` makes it human-readable

---

## Step 4 — Data Transformation (Silver Layer)

> **File:** `02_transform.py`

### What is ETL?

**ETL** stands for **Extract, Transform, Load** — the three stages of data processing:

| Stage | What Happens | Our Code |
|---|---|---|
| **Extract** | Read data from the source | Load JSON from `data/raw/` |
| **Transform** | Clean, filter, reshape data | Extract fields, add columns |
| **Load** | Write to the destination | Save CSV to `data/processed/` |

### The Transformations We Perform

1. **Flattening** — The API response is nested (dict within dict). We flatten it into a single-level table.

2. **Field selection** — The raw response has many fields. We pick only what we need:
   - `temperature_c`, `windspeed_kmh`, `weather_code`, `observation_time`

3. **Data type conversion** — Strings like `"2026-03-06T01:30"` are converted to proper datetime objects.

4. **Enrichment** — We add a `weather_description` column by mapping weather codes to human-readable text.

### The Code — Line by Line

```python
# Find all JSON files in the Bronze Layer
pattern = os.path.join(config.RAW_DATA_DIR, "weather_*.json")
raw_files = sorted(glob.glob(pattern))
```
- `glob.glob()` finds files matching a pattern (like `ls *.json` in terminal)
- We process ALL files to build a complete dataset

```python
# Extract relevant fields from nested JSON
row = {
    "city":           record.get("city", "Unknown"),
    "temperature_c":  current.get("temperature"),
    "windspeed_kmh":  current.get("windspeed"),
    "weather_code":   current.get("weathercode"),
    "observation_time": current.get("time"),
}
```
- `.get()` safely accesses dictionary keys (returns `None` if key doesn't exist)
- We rename fields to be more descriptive (`temperature` → `temperature_c`)

```python
# Create a DataFrame
df = pd.DataFrame(clean_rows)
```
- `pd.DataFrame()` creates a table from a list of dictionaries
- Each dict becomes a row; keys become column names
- This is equivalent to creating a SQL table in memory

```python
# Convert string dates to datetime objects
df["observation_time"] = pd.to_datetime(df["observation_time"])
```
- Proper datetime types enable time-based operations (sorting, filtering by date range, computing time differences)

```python
# Map weather codes to descriptions (enrichment)
weather_descriptions = {0: "Clear sky", 1: "Mainly clear", ...}
df["weather_description"] = df["weather_code"].map(weather_descriptions)
```
- `.map()` replaces values using a lookup dictionary
- This is called **data enrichment** — adding value to raw data

### Run It

```bash
python 02_transform.py
```

---

## Step 5 — Store Clean Data (Silver Layer)

> **File:** `02_transform.py` (save function)

### What is the Silver Layer?

The **Silver Layer** contains **clean, validated, structured data**. It's the "single source of truth" for your organization.

| Bronze (Raw) | Silver (Clean) |
|---|---|
| Exactly as received | Cleaned and validated |
| Nested JSON | Flat table (CSV/Parquet) |
| May have duplicates | Deduplicated |
| Inconsistent types | Correct data types |
| All fields | Only relevant fields |

### Why Store Separately from Raw Data?

1. **Different purposes** — Raw data is for recovery; clean data is for analysis
2. **Different access patterns** — Analysts query Silver; only engineers touch Bronze
3. **Reprocessing** — You can regenerate Silver from Bronze anytime
4. **Performance** — Clean CSV/Parquet is much faster to query than nested JSON

### The Code

```python
# Save the clean DataFrame as CSV
df.to_csv(config.CLEAN_CSV_FILE, index=False)
```
- `index=False` prevents Pandas from adding a row number column
- In production, you'd use **Parquet** format instead of CSV (faster, smaller, typed)

---

## Step 6 — Analytics Dataset (Gold Layer)

> **File:** `03_analytics.py`

### What is the Gold Layer?

The **Gold Layer** contains **business-ready, aggregated data**. This is what dashboards and reports consume.

| Silver (Clean) | Gold (Analytics) |
|---|---|
| Row-level detail | Aggregated summaries |
| All records | KPIs and metrics |
| Used by engineers | Used by stakeholders & dashboards |

### Analytics We Compute

```python
avg_temp = df["temperature_c"].mean()       # Average temperature
max_temp = df["temperature_c"].max()        # Hottest reading
min_temp = df["temperature_c"].min()        # Coldest reading
avg_wind = df["windspeed_kmh"].mean()       # Average wind speed
max_wind = df["windspeed_kmh"].max()        # Peak wind speed
```

These are **aggregation functions** — they summarize many rows into a single value. They're equivalent to SQL:

```sql
SELECT AVG(temperature_c), MAX(temperature_c), MIN(temperature_c)
FROM weather_clean;
```

### Run It

```bash
python 03_analytics.py
```

Output:
```
──────────────────────────────────────────────────
  📈  WEATHER ANALYTICS SUMMARY
──────────────────────────────────────────────────
  City:              Hyderabad
  Avg Temperature:   28.50°C
  Max Temperature:   28.50°C
  Max Wind Speed:    12.30 km/h
  Most Common:       Clear sky
──────────────────────────────────────────────────
```

---

## Step 7 — Run the Full Pipeline & Simulate Incremental Ingestion

> **File:** `run_pipeline.py`

### Single Run

```bash
python run_pipeline.py
```

This executes: **Ingest → Transform → Analytics** in sequence.

### Simulate Incremental Pipeline (Multiple Runs)

```bash
# Run 3 times, 10 seconds apart
python run_pipeline.py --repeat 3 --interval 10
```

Each run:
1. Fetches **fresh** data from the API
2. Saves a **new** timestamped JSON (Bronze)
3. Rebuilds Silver from **all** raw files
4. Recomputes Gold analytics

After 3 runs, you'll have 3 JSON files in `data/raw/` and the analytics will reflect all 3 observations.

### Scheduling in Production

In real systems, `run_pipeline.py` would be **scheduled**, not run manually:

| Tool | How It Works |
|---|---|
| **Cron** (Linux) | `0 * * * * python run_pipeline.py` — runs every hour |
| **Apache Airflow** | Define a DAG with tasks for ingest, transform, analytics |
| **Azure Data Factory** | Visual pipeline designer with triggers |
| **Databricks Workflows** | Notebook-based multi-step jobs |

#### Example Airflow DAG (conceptual):

```python
# This is what a real Airflow DAG would look like
from airflow import DAG
from airflow.operators.python import PythonOperator

dag = DAG("weather_pipeline", schedule_interval="@hourly")

ingest_task = PythonOperator(task_id="ingest", python_callable=run_ingestion, dag=dag)
transform_task = PythonOperator(task_id="transform", python_callable=run_transformation, dag=dag)
analytics_task = PythonOperator(task_id="analytics", python_callable=run_analytics, dag=dag)

# Define execution order (DAG = Directed Acyclic Graph)
ingest_task >> transform_task >> analytics_task
```

---

## 🚀 Quick Start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run the full pipeline once
python run_pipeline.py

# 3. Check the output
ls data/raw/          # Bronze: raw JSON files
cat data/processed/weather_clean.csv   # Silver: clean data
cat data/analytics/weather_summary.csv # Gold: analytics

# 4. Simulate incremental pipeline (3 runs, 10s apart)
python run_pipeline.py --repeat 3 --interval 10
```

---

## 🔮 Possible Improvements

| Improvement | Why |
|---|---|
| **Use Parquet instead of CSV** | Parquet is columnar, compressed, and 10x faster for analytics queries |
| **Add PySpark transformations** | Handle terabytes of data with distributed processing |
| **Store in a data lake (S3/GCS/ADLS)** | Cloud-native, scalable, durable storage |
| **Add data quality checks** | Validate: are temperatures realistic? Are there nulls? |
| **Streaming ingestion** | Use Kafka + Spark Streaming for real-time data |
| **Add logging** | Use Python's `logging` module instead of `print()` |
| **Containerize with Docker** | Makes the pipeline portable and reproducible |
| **Add unit tests** | Test each function with sample data |

---

## 🎓 Key Takeaways

1. **Always preserve raw data** — It's your insurance policy (Bronze Layer)
2. **Separate raw from processed** — Different purposes, different access patterns
3. **ETL is the backbone** — Extract → Transform → Load is the core pattern of every pipeline
4. **Timestamps enable incremental processing** — Only process new data each run
5. **Orchestration is essential** — Pipelines need to run reliably on schedule
6. **Layered architecture** — Bronze → Silver → Gold gives you flexibility and safety

This project is small, but it teaches the **exact same concepts** used in pipelines processing billions of records at companies like Netflix, Uber, and Airbnb. The only differences are **scale** (Spark instead of Pandas), **storage** (S3 instead of local files), and **orchestration** (Airflow instead of a script).
