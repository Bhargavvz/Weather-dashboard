"""
run_pipeline.py — Pipeline Orchestrator (Step 7)
==================================================
This script ties everything together. It runs the full pipeline:
  1. Ingest   (Bronze)  →  01_ingest.py
  2. Transform (Silver) →  02_transform.py
  3. Analytics (Gold)   →  03_analytics.py

It also supports INCREMENTAL SIMULATION:
  python run_pipeline.py --repeat 3 --interval 10
  → Runs the pipeline 3 times, waiting 10 seconds between runs.

SCHEDULING IN REAL DATA ENGINEERING:
-------------------------------------
In production, pipelines are NOT run manually. They are SCHEDULED
using orchestration tools:

1. APACHE AIRFLOW (most popular open-source orchestrator)
   - Define pipelines as Python DAGs (Directed Acyclic Graphs)
   - Schedule with cron expressions: "0 * * * *" = every hour
   - Supports retries, alerts, dependencies between tasks
   - Used by: Airbnb, Slack, Robinhood

2. AZURE DATA FACTORY (ADF)
   - Microsoft's managed ETL service
   - Drag-and-drop pipeline designer
   - Integrates with Azure Blob Storage, Synapse, Databricks
   - Used by: Enterprise teams on Azure

3. DATABRICKS WORKFLOWS
   - Notebook-based scheduling on the Databricks platform
   - Great for Spark-based pipelines
   - Supports multi-task workflows with dependencies
   - Used by: Companies using the Lakehouse architecture

4. AWS STEP FUNCTIONS / GLUE WORKFLOWS
   - AWS's managed orchestration services
   - Serverless execution
   - Used by: Companies on the AWS ecosystem

5. PREFECT / DAGSTER (modern alternatives to Airflow)
   - Python-native, easier to test and debug
   - Growing in popularity

INCREMENTAL INGESTION EXPLAINED:
---------------------------------
Instead of fetching ALL historical data every time (full refresh),
incremental ingestion only fetches NEW data since the last run.

How it works:
  1. Each run records a TIMESTAMP (watermark).
  2. The next run only fetches data AFTER that timestamp.
  3. New data is APPENDED to existing data (not replaced).

Benefits:
  - Much faster (process only new data)
  - Lower API usage / costs
  - Reduced compute resources

Our pipeline simulates this by:
  - Creating timestamped JSON files (each run = new file)
  - The transform step reads ALL files and rebuilds Silver
"""

import time
import argparse

# Import the main functions from each pipeline step
from import_helper import import_step

# We use a helper to import from files named with numbers
ingest_module = import_step("01_ingest")
transform_module = import_step("02_transform")
analytics_module = import_step("03_analytics")
dashboard_module = import_step("04_dashboard")


def run_full_pipeline():
    """
    Execute the complete pipeline: Ingest → Transform → Analytics.

    This represents a single pipeline RUN. In production, each run
    is tracked with:
      - A unique run ID
      - Start/end timestamps
      - Success/failure status
      - Number of records processed
      - Error logs (if any)
    """
    print("\n" + "█" * 60)
    print("  🚀  RUNNING FULL WEATHER DATA PIPELINE")
    print("█" * 60 + "\n")

    # ── Stage 1: Ingest ────────────────────────────────────────────
    filepath = ingest_module.run_ingestion()
    if filepath is None:
        print("❌ Pipeline stopped: Ingestion failed.")
        return False

    # ── Stage 2: Transform ─────────────────────────────────────────
    df = transform_module.run_transformation()
    if df is None:
        print("❌ Pipeline stopped: Transformation failed.")
        return False

    # ── Stage 3: Analytics ─────────────────────────────────────────
    summary = analytics_module.run_analytics()

    # ── Stage 4: Dashboard ─────────────────────────────────────────
    dashboard_module.run_dashboard()

    print("\n" + "█" * 60)
    print("  ✅  PIPELINE COMPLETE!")
    print("█" * 60 + "\n")

    return True


def main():
    """
    Parse command-line arguments and run the pipeline.

    USAGE:
      python run_pipeline.py                     # Single run
      python run_pipeline.py --repeat 3          # Run 3 times (5s interval)
      python run_pipeline.py --repeat 5 --interval 10  # 5 runs, 10s apart
    """
    # ── Set up command-line argument parsing ───────────────────────
    # argparse lets users control behavior from the command line.
    parser = argparse.ArgumentParser(
        description="Weather Data Pipeline Orchestrator"
    )
    parser.add_argument(
        "--repeat", type=int, default=1,
        help="Number of times to run the pipeline (default: 1)"
    )
    parser.add_argument(
        "--interval", type=int, default=5,
        help="Seconds to wait between runs (default: 5)"
    )

    args = parser.parse_args()

    # ── Run the pipeline the specified number of times ─────────────
    for i in range(args.repeat):
        print(f"\n{'━' * 60}")
        print(f"  📋 Pipeline Run {i + 1} of {args.repeat}")
        print(f"{'━' * 60}")

        success = run_full_pipeline()

        if not success:
            print(f"⚠️  Run {i + 1} failed. Stopping.")
            break

        # Wait between runs (except after the last one)
        if i < args.repeat - 1:
            print(f"⏳ Waiting {args.interval} seconds before next run...")
            time.sleep(args.interval)

    print("\n🏁 All pipeline runs completed!")


# ──────────────────────────────────────────────────────────────
# Entry Point
# ──────────────────────────────────────────────────────────────
if __name__ == "__main__":
    main()
