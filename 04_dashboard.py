"""
04_dashboard.py — Analytics Dashboard Generator
=================================================
This script generates a beautiful, interactive HTML dashboard
from the pipeline's Silver and Gold layer data.

It reads the CSV files produced by the pipeline and creates
a standalone HTML file with:
  - KPI cards (temperature, wind speed, weather)
  - Charts (powered by Chart.js)
  - A data table with all observations
  - Auto-refresh metadata

In real-world pipelines, dashboards are built with tools like:
  - Tableau, Power BI, Looker (enterprise BI)
  - Grafana (operational dashboards)
  - Streamlit, Dash (Python-based dashboards)
  - Metabase (open-source BI)

We generate a standalone HTML file here for simplicity — no
extra dependencies or servers required.
"""

import os
import json
import pandas as pd
from datetime import datetime

import config

DASHBOARD_FILE = os.path.join(config.ANALYTICS_DATA_DIR, "dashboard.html")


def load_data():
    """Load Silver layer data for the dashboard."""
    if not os.path.exists(config.CLEAN_CSV_FILE):
        print("⚠️  No Silver layer data found. Run the pipeline first.")
        return pd.DataFrame()

    df = pd.read_csv(
        config.CLEAN_CSV_FILE,
        parse_dates=["observation_time", "ingestion_timestamp"]
    )
    return df


def generate_dashboard(df):
    """Generate a standalone HTML dashboard."""
    if df.empty:
        print("⚠️  No data to visualize.")
        return

    # Compute stats
    avg_temp = round(df["temperature_c"].mean(), 1)
    max_temp = df["temperature_c"].max()
    min_temp = df["temperature_c"].min()
    avg_wind = round(df["windspeed_kmh"].mean(), 1)
    max_wind = df["windspeed_kmh"].max()
    total_obs = len(df)
    latest_weather = df.iloc[-1]["weather_description"]
    latest_temp = df.iloc[-1]["temperature_c"]
    latest_wind = df.iloc[-1]["windspeed_kmh"]
    latest_time = df.iloc[-1]["observation_time"]
    city = df.iloc[-1]["city"]

    # Prepare chart data
    temps = df["temperature_c"].tolist()
    winds = df["windspeed_kmh"].tolist()
    labels = [t.strftime("%H:%M:%S") if hasattr(t, "strftime") else str(t) for t in df["ingestion_timestamp"]]
    weather_counts = df["weather_description"].value_counts()
    weather_labels = weather_counts.index.tolist()
    weather_values = weather_counts.values.tolist()

    # Table rows
    table_rows = ""
    for _, row in df.iterrows():
        obs_time = row["observation_time"]
        if hasattr(obs_time, "strftime"):
            obs_time = obs_time.strftime("%Y-%m-%d %H:%M")
        table_rows += f"""
            <tr>
                <td>{row['city']}</td>
                <td>{row['temperature_c']}°C</td>
                <td>{row['windspeed_kmh']} km/h</td>
                <td>{row.get('wind_direction_deg', 'N/A')}°</td>
                <td><span class="badge">{row['weather_description']}</span></td>
                <td>{obs_time}</td>
            </tr>"""

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>🌦️ Weather Pipeline Dashboard — {city}</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.0/dist/chart.umd.min.js"></script>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap" rel="stylesheet">
    <style>
        :root {{
            --bg-primary: #0f0f1a;
            --bg-card: #1a1a2e;
            --bg-card-hover: #1f1f35;
            --accent-blue: #4facfe;
            --accent-cyan: #00f2fe;
            --accent-purple: #a855f7;
            --accent-pink: #f472b6;
            --accent-orange: #fb923c;
            --accent-green: #4ade80;
            --accent-red: #f87171;
            --text-primary: #e8e8f0;
            --text-secondary: #9898b0;
            --text-muted: #6b6b85;
            --border: #2a2a42;
            --glow-blue: rgba(79, 172, 254, 0.15);
            --glow-purple: rgba(168, 85, 247, 0.15);
        }}

        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}

        body {{
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
            background: var(--bg-primary);
            color: var(--text-primary);
            min-height: 100vh;
            overflow-x: hidden;
        }}

        /* Animated background */
        body::before {{
            content: '';
            position: fixed;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            background:
                radial-gradient(ellipse at 20% 50%, rgba(79, 172, 254, 0.06) 0%, transparent 50%),
                radial-gradient(ellipse at 80% 20%, rgba(168, 85, 247, 0.06) 0%, transparent 50%),
                radial-gradient(ellipse at 50% 80%, rgba(0, 242, 254, 0.04) 0%, transparent 50%);
            z-index: -1;
            animation: bgShift 20s ease-in-out infinite alternate;
        }}

        @keyframes bgShift {{
            0% {{ opacity: 0.7; }}
            100% {{ opacity: 1; }}
        }}

        .container {{
            max-width: 1280px;
            margin: 0 auto;
            padding: 2rem;
        }}

        /* Header */
        .header {{
            text-align: center;
            margin-bottom: 2.5rem;
            animation: fadeInDown 0.6s ease-out;
        }}

        .header h1 {{
            font-size: 2.2rem;
            font-weight: 800;
            background: linear-gradient(135deg, var(--accent-blue), var(--accent-cyan), var(--accent-purple));
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            background-clip: text;
            letter-spacing: -0.5px;
        }}

        .header .subtitle {{
            color: var(--text-secondary);
            font-size: 0.95rem;
            margin-top: 0.5rem;
            font-weight: 400;
        }}

        .header .meta {{
            display: inline-flex;
            align-items: center;
            gap: 0.5rem;
            margin-top: 1rem;
            padding: 0.4rem 1rem;
            background: var(--bg-card);
            border: 1px solid var(--border);
            border-radius: 100px;
            font-size: 0.8rem;
            color: var(--text-muted);
        }}

        .header .meta .dot {{
            width: 6px;
            height: 6px;
            background: var(--accent-green);
            border-radius: 50%;
            animation: pulse 2s ease-in-out infinite;
        }}

        @keyframes pulse {{
            0%, 100% {{ opacity: 1; transform: scale(1); }}
            50% {{ opacity: 0.5; transform: scale(0.8); }}
        }}

        /* KPI Cards */
        .kpi-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 1.25rem;
            margin-bottom: 2rem;
        }}

        .kpi-card {{
            background: var(--bg-card);
            border: 1px solid var(--border);
            border-radius: 16px;
            padding: 1.5rem;
            position: relative;
            overflow: hidden;
            transition: all 0.3s ease;
            animation: fadeInUp 0.5s ease-out both;
        }}

        .kpi-card:hover {{
            transform: translateY(-4px);
            border-color: rgba(79, 172, 254, 0.3);
            box-shadow: 0 8px 32px rgba(79, 172, 254, 0.1);
        }}

        .kpi-card::before {{
            content: '';
            position: absolute;
            top: 0;
            left: 0;
            right: 0;
            height: 3px;
            border-radius: 16px 16px 0 0;
        }}

        .kpi-card:nth-child(1)::before {{ background: linear-gradient(90deg, var(--accent-orange), var(--accent-pink)); }}
        .kpi-card:nth-child(2)::before {{ background: linear-gradient(90deg, var(--accent-blue), var(--accent-cyan)); }}
        .kpi-card:nth-child(3)::before {{ background: linear-gradient(90deg, var(--accent-purple), var(--accent-pink)); }}
        .kpi-card:nth-child(4)::before {{ background: linear-gradient(90deg, var(--accent-green), var(--accent-cyan)); }}
        .kpi-card:nth-child(5)::before {{ background: linear-gradient(90deg, var(--accent-cyan), var(--accent-blue)); }}

        .kpi-card:nth-child(1) {{ animation-delay: 0.1s; }}
        .kpi-card:nth-child(2) {{ animation-delay: 0.15s; }}
        .kpi-card:nth-child(3) {{ animation-delay: 0.2s; }}
        .kpi-card:nth-child(4) {{ animation-delay: 0.25s; }}
        .kpi-card:nth-child(5) {{ animation-delay: 0.3s; }}

        .kpi-icon {{
            font-size: 1.5rem;
            margin-bottom: 0.75rem;
        }}

        .kpi-label {{
            font-size: 0.75rem;
            font-weight: 500;
            color: var(--text-muted);
            text-transform: uppercase;
            letter-spacing: 1px;
            margin-bottom: 0.4rem;
        }}

        .kpi-value {{
            font-size: 1.8rem;
            font-weight: 700;
            color: var(--text-primary);
            line-height: 1.2;
        }}

        .kpi-sub {{
            font-size: 0.8rem;
            color: var(--text-secondary);
            margin-top: 0.3rem;
        }}

        /* Chart Section */
        .charts-grid {{
            display: grid;
            grid-template-columns: 2fr 1fr;
            gap: 1.25rem;
            margin-bottom: 2rem;
        }}

        @media (max-width: 768px) {{
            .charts-grid {{
                grid-template-columns: 1fr;
            }}
        }}

        .chart-card {{
            background: var(--bg-card);
            border: 1px solid var(--border);
            border-radius: 16px;
            padding: 1.5rem;
            transition: all 0.3s ease;
            animation: fadeInUp 0.6s ease-out 0.35s both;
        }}

        .chart-card:hover {{
            border-color: rgba(79, 172, 254, 0.2);
        }}

        .chart-card h3 {{
            font-size: 1rem;
            font-weight: 600;
            color: var(--text-primary);
            margin-bottom: 1rem;
            display: flex;
            align-items: center;
            gap: 0.5rem;
        }}

        .chart-container {{
            position: relative;
            width: 100%;
            height: 280px;
        }}

        /* Data Table */
        .table-card {{
            background: var(--bg-card);
            border: 1px solid var(--border);
            border-radius: 16px;
            padding: 1.5rem;
            overflow: hidden;
            animation: fadeInUp 0.6s ease-out 0.45s both;
        }}

        .table-card h3 {{
            font-size: 1rem;
            font-weight: 600;
            margin-bottom: 1rem;
            display: flex;
            align-items: center;
            gap: 0.5rem;
        }}

        .table-wrapper {{
            overflow-x: auto;
        }}

        table {{
            width: 100%;
            border-collapse: separate;
            border-spacing: 0;
        }}

        thead th {{
            background: rgba(79, 172, 254, 0.08);
            color: var(--text-secondary);
            font-size: 0.7rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 1px;
            padding: 0.75rem 1rem;
            text-align: left;
            border-bottom: 1px solid var(--border);
            white-space: nowrap;
        }}

        thead th:first-child {{ border-radius: 8px 0 0 0; }}
        thead th:last-child {{ border-radius: 0 8px 0 0; }}

        tbody td {{
            padding: 0.75rem 1rem;
            font-size: 0.85rem;
            color: var(--text-primary);
            border-bottom: 1px solid rgba(42, 42, 66, 0.5);
            white-space: nowrap;
        }}

        tbody tr {{
            transition: background 0.2s ease;
        }}

        tbody tr:hover {{
            background: var(--bg-card-hover);
        }}

        .badge {{
            display: inline-block;
            padding: 0.2rem 0.6rem;
            background: rgba(79, 172, 254, 0.12);
            color: var(--accent-cyan);
            border-radius: 100px;
            font-size: 0.75rem;
            font-weight: 500;
        }}

        /* Architecture section */
        .arch-card {{
            background: var(--bg-card);
            border: 1px solid var(--border);
            border-radius: 16px;
            padding: 1.5rem 2rem;
            margin-top: 2rem;
            animation: fadeInUp 0.6s ease-out 0.55s both;
        }}

        .arch-card h3 {{
            font-size: 1rem;
            font-weight: 600;
            margin-bottom: 1.25rem;
            display: flex;
            align-items: center;
            gap: 0.5rem;
        }}

        .pipeline-flow {{
            display: flex;
            align-items: center;
            justify-content: center;
            flex-wrap: wrap;
            gap: 0.5rem;
        }}

        .pipeline-step {{
            display: flex;
            flex-direction: column;
            align-items: center;
            padding: 1rem 1.25rem;
            background: rgba(79, 172, 254, 0.06);
            border: 1px solid var(--border);
            border-radius: 12px;
            min-width: 130px;
            transition: all 0.3s ease;
        }}

        .pipeline-step:hover {{
            background: rgba(79, 172, 254, 0.12);
            transform: translateY(-2px);
        }}

        .pipeline-step .step-icon {{ font-size: 1.5rem; margin-bottom: 0.4rem; }}
        .pipeline-step .step-name {{ font-size: 0.8rem; font-weight: 600; color: var(--text-primary); }}
        .pipeline-step .step-detail {{ font-size: 0.65rem; color: var(--text-muted); margin-top: 0.2rem; }}

        .pipeline-arrow {{
            font-size: 1.2rem;
            color: var(--text-muted);
        }}

        /* Footer */
        .footer {{
            text-align: center;
            padding: 2rem 0 1rem;
            color: var(--text-muted);
            font-size: 0.75rem;
        }}

        /* Animations */
        @keyframes fadeInUp {{
            from {{ opacity: 0; transform: translateY(20px); }}
            to {{ opacity: 1; transform: translateY(0); }}
        }}

        @keyframes fadeInDown {{
            from {{ opacity: 0; transform: translateY(-20px); }}
            to {{ opacity: 1; transform: translateY(0); }}
        }}
    </style>
</head>
<body>
    <div class="container">

        <!-- Header -->
        <div class="header">
            <h1>🌦️ Weather Pipeline Dashboard</h1>
            <p class="subtitle">{city} · Lat {df.iloc[-1]['latitude']}, Lon {df.iloc[-1]['longitude']}</p>
            <div class="meta">
                <span class="dot"></span>
                <span>Generated {datetime.now().strftime('%b %d, %Y at %I:%M %p')} · {total_obs} observations</span>
            </div>
        </div>

        <!-- KPI Cards -->
        <div class="kpi-grid">
            <div class="kpi-card">
                <div class="kpi-icon">🌡️</div>
                <div class="kpi-label">Current Temperature</div>
                <div class="kpi-value">{latest_temp}°C</div>
                <div class="kpi-sub">{latest_weather}</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-icon">📊</div>
                <div class="kpi-label">Avg Temperature</div>
                <div class="kpi-value">{avg_temp}°C</div>
                <div class="kpi-sub">Range: {min_temp}°C — {max_temp}°C</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-icon">💨</div>
                <div class="kpi-label">Current Wind</div>
                <div class="kpi-value">{latest_wind} <small>km/h</small></div>
                <div class="kpi-sub">Direction: {df.iloc[-1].get('wind_direction_deg', 'N/A')}°</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-icon">🌬️</div>
                <div class="kpi-label">Max Wind Speed</div>
                <div class="kpi-value">{max_wind} <small>km/h</small></div>
                <div class="kpi-sub">Avg: {avg_wind} km/h</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-icon">📈</div>
                <div class="kpi-label">Total Observations</div>
                <div class="kpi-value">{total_obs}</div>
                <div class="kpi-sub">Pipeline runs</div>
            </div>
        </div>

        <!-- Charts -->
        <div class="charts-grid">
            <div class="chart-card">
                <h3>📉 Temperature & Wind Over Time</h3>
                <div class="chart-container">
                    <canvas id="lineChart"></canvas>
                </div>
            </div>
            <div class="chart-card">
                <h3>☁️ Weather Distribution</h3>
                <div class="chart-container">
                    <canvas id="doughnutChart"></canvas>
                </div>
            </div>
        </div>

        <!-- Data Table -->
        <div class="table-card">
            <h3>📋 All Observations (Silver Layer)</h3>
            <div class="table-wrapper">
                <table>
                    <thead>
                        <tr>
                            <th>City</th>
                            <th>Temperature</th>
                            <th>Wind Speed</th>
                            <th>Wind Dir</th>
                            <th>Weather</th>
                            <th>Observation Time</th>
                        </tr>
                    </thead>
                    <tbody>
                        {table_rows}
                    </tbody>
                </table>
            </div>
        </div>

        <!-- Pipeline Architecture -->
        <div class="arch-card">
            <h3>🏗️ Pipeline Architecture</h3>
            <div class="pipeline-flow">
                <div class="pipeline-step">
                    <span class="step-icon">☁️</span>
                    <span class="step-name">Weather API</span>
                    <span class="step-detail">Data Source</span>
                </div>
                <span class="pipeline-arrow">→</span>
                <div class="pipeline-step" style="border-color: rgba(251, 146, 60, 0.4);">
                    <span class="step-icon">🥉</span>
                    <span class="step-name">Bronze</span>
                    <span class="step-detail">Raw JSON</span>
                </div>
                <span class="pipeline-arrow">→</span>
                <div class="pipeline-step" style="border-color: rgba(79, 172, 254, 0.4);">
                    <span class="step-icon">🥈</span>
                    <span class="step-name">Silver</span>
                    <span class="step-detail">Clean CSV</span>
                </div>
                <span class="pipeline-arrow">→</span>
                <div class="pipeline-step" style="border-color: rgba(250, 204, 21, 0.4);">
                    <span class="step-icon">🥇</span>
                    <span class="step-name">Gold</span>
                    <span class="step-detail">Analytics</span>
                </div>
                <span class="pipeline-arrow">→</span>
                <div class="pipeline-step" style="border-color: rgba(168, 85, 247, 0.4);">
                    <span class="step-icon">📊</span>
                    <span class="step-name">Dashboard</span>
                    <span class="step-detail">This Page</span>
                </div>
            </div>
        </div>

        <div class="footer">
            Built with the Weather Data Pipeline · Powered by Open Meteo API · Data Engineering Tutorial Project
        </div>
    </div>

    <script>
        // Chart.js global config
        Chart.defaults.color = '#9898b0';
        Chart.defaults.borderColor = 'rgba(42, 42, 66, 0.5)';
        Chart.defaults.font.family = "'Inter', sans-serif";

        // Line Chart — Temperature & Wind over time
        const lineCtx = document.getElementById('lineChart').getContext('2d');
        new Chart(lineCtx, {{
            type: 'line',
            data: {{
                labels: {json.dumps(labels)},
                datasets: [
                    {{
                        label: 'Temperature (°C)',
                        data: {json.dumps(temps)},
                        borderColor: '#fb923c',
                        backgroundColor: 'rgba(251, 146, 60, 0.1)',
                        fill: true,
                        tension: 0.4,
                        pointRadius: 5,
                        pointHoverRadius: 8,
                        pointBackgroundColor: '#fb923c',
                        pointBorderColor: '#0f0f1a',
                        pointBorderWidth: 2,
                        borderWidth: 2.5,
                    }},
                    {{
                        label: 'Wind Speed (km/h)',
                        data: {json.dumps(winds)},
                        borderColor: '#4facfe',
                        backgroundColor: 'rgba(79, 172, 254, 0.08)',
                        fill: true,
                        tension: 0.4,
                        pointRadius: 5,
                        pointHoverRadius: 8,
                        pointBackgroundColor: '#4facfe',
                        pointBorderColor: '#0f0f1a',
                        pointBorderWidth: 2,
                        borderWidth: 2.5,
                    }}
                ]
            }},
            options: {{
                responsive: true,
                maintainAspectRatio: false,
                interaction: {{ mode: 'index', intersect: false }},
                plugins: {{
                    legend: {{
                        labels: {{
                            usePointStyle: true,
                            pointStyle: 'circle',
                            padding: 20,
                            font: {{ size: 12, weight: '500' }}
                        }}
                    }}
                }},
                scales: {{
                    y: {{
                        grid: {{ color: 'rgba(42, 42, 66, 0.3)' }},
                        ticks: {{ font: {{ size: 11 }} }}
                    }},
                    x: {{
                        grid: {{ display: false }},
                        ticks: {{ font: {{ size: 10 }}, maxRotation: 45 }}
                    }}
                }}
            }}
        }});

        // Doughnut Chart — Weather distribution
        const doughnutCtx = document.getElementById('doughnutChart').getContext('2d');
        const weatherColors = ['#4facfe', '#a855f7', '#fb923c', '#4ade80', '#f472b6', '#00f2fe', '#f87171'];
        new Chart(doughnutCtx, {{
            type: 'doughnut',
            data: {{
                labels: {json.dumps(weather_labels)},
                datasets: [{{
                    data: {json.dumps(weather_values)},
                    backgroundColor: weatherColors.slice(0, {len(weather_labels)}),
                    borderColor: '#0f0f1a',
                    borderWidth: 3,
                    hoverOffset: 8
                }}]
            }},
            options: {{
                responsive: true,
                maintainAspectRatio: false,
                cutout: '65%',
                plugins: {{
                    legend: {{
                        position: 'bottom',
                        labels: {{
                            usePointStyle: true,
                            pointStyle: 'circle',
                            padding: 16,
                            font: {{ size: 12, weight: '500' }}
                        }}
                    }}
                }}
            }}
        }});
    </script>
</body>
</html>"""

    os.makedirs(config.ANALYTICS_DATA_DIR, exist_ok=True)

    with open(DASHBOARD_FILE, "w") as f:
        f.write(html)

    print(f"📊 Dashboard generated: {DASHBOARD_FILE}")
    return DASHBOARD_FILE


def run_dashboard():
    """Main function — load data and generate dashboard."""
    print("=" * 60)
    print("  STEP 4: ANALYTICS DASHBOARD")
    print("=" * 60)

    df = load_data()
    if df.empty:
        return None

    filepath = generate_dashboard(df)
    print(f"\n✅ Dashboard ready! Open in a browser:")
    print(f"   file://{filepath}\n")
    return filepath


if __name__ == "__main__":
    run_dashboard()
