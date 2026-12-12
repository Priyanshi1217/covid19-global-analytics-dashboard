# COVID-19 Global Analytics Dashboard (Streamlit)

An interactive **COVID-19 Global Analytics Dashboard** built with **Python**, **Streamlit**, **Pandas**, and **Plotly**, migrated from the original Microsoft Power BI dashboard (`Covid_19_Analytics_Power_BI_Dashboard.pbix`) and powered by `full_grouped.csv`.

## Features

- **Executive KPI Cards**:
  - Total Confirmed Cases
  - Total Deaths
  - Total Recovered Cases
  - Total Active Cases
  - Case Fatality Rate (CFR %)
  - Recovery Rate %
- **Dynamic Sidebar Filters**:
  - WHO Region multi-select (dynamically scopes available countries)
  - Country/Region multi-select
  - Date range selector with quick presets (Full Period, Last 30/60/90 Days, Custom)
  - Minimum Confirmed Cases threshold for fatality/recovery rate rankings
  - One-click filter reset
- **Interactive Plotly Visualizations**:
  - Confirmed, Deaths, and Recovered trends over time (Cumulative & Daily New with 7-day rolling average)
  - Interactive Global Distribution Map (Choropleth & Bubble Map views across multiple metrics)
  - Top 10 Countries by Confirmed Cases & Top 10 Countries by Deaths
  - Country-wise COVID-19 Statistics comparison & WHO Region breakdown
  - Fatality Rate (CFR %) vs. Recovery Rate (%) rankings and scatter analysis
  - Searchable, sortable Country-wise Data Table with one-click CSV export

## Project Structure

```text
covid19-global-analytics-dashboard/
├── .streamlit/
│   └── config.toml          # Blue-and-white theme configuration
├── data/
│   └── full_grouped.csv     # Unmodified COVID-19 dataset (35,156 rows, 187 countries)
├── src/
│   ├── __init__.py
│   ├── charts.py            # Interactive Plotly chart builders
│   ├── country_codes.py     # Verified ISO-3 country mapping
│   ├── data_loader.py       # Relative path loading, validation, and cleaning
│   └── metrics.py           # KPI calculations and aggregations
├── tests/
│   └── test_metrics.py      # Automated unit tests
├── app.py                   # Main Streamlit application
├── requirements.txt         # Python dependencies
└── README.md
```

## Run Locally

```bash
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# macOS/Linux:
# source .venv/bin/activate

pip install -r requirements.txt
streamlit run app.py
```

## Run Tests

```bash
python -m unittest discover -s tests -v
```

## Deploy to Streamlit Community Cloud

1. Push this repository to GitHub.
2. Go to [share.streamlit.io](https://share.streamlit.io/) and sign in with GitHub.
3. Click **Create app** -> **Yup, I have an app**.
4. Select your GitHub repository, branch (e.g., `main`), and set **Main file path** to `app.py`.
5. Click **Deploy**.
