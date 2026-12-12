"""COVID-19 Global Analytics Dashboard — Streamlit Application."""

from __future__ import annotations

from datetime import date, timedelta

import pandas as pd
import streamlit as st

from src.charts import (
    BLUE_SCALE,
    DEATH_CORAL,
    DEATH_SCALE,
    DEEP_NAVY,
    PRIMARY_BLUE,
    RECOVERY_GREEN,
    RECOVERY_SCALE,
    plot_cfr_vs_recovery_scatter,
    plot_country_statistics,
    plot_geo_distribution,
    plot_top_n_bar,
    plot_top_rate_bar,
    plot_trends_over_time,
    plot_who_region_breakdown,
)
from src.data_loader import load_covid_data
from src.metrics import (
    DashboardKPIs,
    build_country_summary,
    build_region_summary,
    build_time_series,
    compute_kpis,
    filter_covid_data,
)

st.set_page_config(
    page_title="COVID-19 Global Analytics Dashboard",
    page_icon="🌐",
    layout="wide",
    initial_sidebar_state="expanded",
)

CUSTOM_CSS = """
<style>
    .block-container {
        padding-top: 1.4rem;
        padding-bottom: 2.5rem;
        max-width: 1440px;
    }
    section[data-testid="stSidebar"] {
        background-color: #FFFFFF;
        border-right: 1px solid #DCE8F8;
    }
    .hero-banner {
        background: linear-gradient(135deg, #12239E 0%, #118DFF 100%);
        color: #FFFFFF;
        padding: 1.35rem 1.75rem;
        border-radius: 14px;
        margin-bottom: 1.15rem;
        box-shadow: 0 6px 20px rgba(18, 35, 158, 0.16);
        display: flex;
        flex-wrap: wrap;
        justify-content: space-between;
        align-items: center;
        gap: 0.75rem;
    }
    .hero-title {
        font-size: 1.65rem;
        font-weight: 700;
        margin: 0;
        letter-spacing: -0.02em;
        color: #FFFFFF;
    }
    .hero-subtitle {
        font-size: 0.92rem;
        margin: 0.25rem 0 0 0;
        color: #E3F0FF;
    }
    .hero-badge {
        background: rgba(255, 255, 255, 0.16);
        border: 1px solid rgba(255, 255, 255, 0.28);
        padding: 0.45rem 0.9rem;
        border-radius: 999px;
        font-size: 0.84rem;
        font-weight: 600;
        color: #FFFFFF;
        white-space: nowrap;
    }
    .kpi-grid {
        display: grid;
        grid-template-columns: repeat(6, minmax(0, 1fr));
        gap: 0.85rem;
        margin-bottom: 1.25rem;
    }
    @media (max-width: 1200px) {
        .kpi-grid {
            grid-template-columns: repeat(3, minmax(0, 1fr));
        }
    }
    @media (max-width: 680px) {
        .kpi-grid {
            grid-template-columns: repeat(2, minmax(0, 1fr));
        }
    }
    .kpi-card {
        background: #FFFFFF;
        border: 1px solid #D9E8FB;
        border-top: 4px solid var(--accent-color, #118DFF);
        border-radius: 12px;
        padding: 0.95rem 1rem;
        box-shadow: 0 2px 10px rgba(17, 141, 255, 0.06);
        transition: transform 0.15s ease, box-shadow 0.15s ease;
    }
    .kpi-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 6px 16px rgba(17, 141, 255, 0.12);
    }
    .kpi-label {
        font-size: 0.78rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.04em;
        color: #5A6B8C;
        margin-bottom: 0.35rem;
    }
    .kpi-value {
        font-size: 1.55rem;
        font-weight: 700;
        color: #12239E;
        line-height: 1.15;
        margin-bottom: 0.3rem;
    }
    .kpi-sub {
        font-size: 0.76rem;
        color: #4A6085;
        font-weight: 500;
    }
    .section-header {
        font-size: 1.08rem;
        font-weight: 700;
        color: #12239E;
        margin: 0.35rem 0 0.55rem 0;
        padding-left: 0.65rem;
        border-left: 4px solid #118DFF;
    }
    .filter-pill-bar {
        background: #EAF3FF;
        border: 1px solid #CCE0FA;
        border-radius: 10px;
        padding: 0.55rem 0.95rem;
        margin-bottom: 1rem;
        font-size: 0.86rem;
        color: #1B2A4A;
    }
</style>
"""


def _format_int(value: int) -> str:
    return f"{value:,}"


def _render_kpi_cards(kpis: DashboardKPIs) -> None:
    """Render all 6 executive KPI cards in a responsive blue-and-white grid."""
    cards = [
        (
            "Total Confirmed Cases",
            _format_int(kpis.total_confirmed),
            f"+{kpis.period_new_cases:,} new in period",
            PRIMARY_BLUE,
        ),
        (
            "Total Deaths",
            _format_int(kpis.total_deaths),
            f"+{kpis.period_new_deaths:,} new in period",
            DEATH_CORAL,
        ),
        (
            "Total Recovered Cases",
            _format_int(kpis.total_recovered),
            f"+{kpis.period_new_recovered:,} new in period",
            RECOVERY_GREEN,
        ),
        (
            "Total Active Cases",
            _format_int(kpis.total_active),
            "Confirmed − Deaths − Recovered",
            DEEP_NAVY,
        ),
        (
            "Case Fatality Rate (CFR)",
            f"{kpis.cfr_pct:.2f}%",
            "Deaths / Confirmed",
            "#E66C37",
        ),
        (
            "Recovery Rate",
            f"{kpis.recovery_rate_pct:.2f}%",
            "Recovered / Confirmed",
            "#0091D5",
        ),
    ]

    cards_html = "".join(
        f"""
        <div class="kpi-card" style="--accent-color: {accent};">
            <div class="kpi-label">{label}</div>
            <div class="kpi-value">{value}</div>
            <div class="kpi-sub">{sub}</div>
        </div>
        """
        for label, value, sub, accent in cards
    )
    st.markdown(f'<div class="kpi-grid">{cards_html}</div>', unsafe_allow_html=True)


def _reset_filters(min_date: date, max_date: date) -> None:
    st.session_state["who_regions"] = []
    st.session_state["countries"] = []
    st.session_state["date_preset"] = "Full Period"
    st.session_state["date_range"] = (min_date, max_date)
    st.session_state["min_cases_rate"] = 1000


def _render_sidebar(
    df: pd.DataFrame, min_date: date, max_date: date
) -> tuple[list[str], list[str], date, date, int]:
    """Render interactive sidebar filters and return selected filter state."""
    st.sidebar.markdown(
        """
        <div style="padding: 0.4rem 0 0.8rem 0;">
            <h2 style="margin:0; color:#12239E; font-size:1.25rem;">🌐 Dashboard Filters</h2>
            <p style="margin:0.25rem 0 0 0; color:#5A6B8C; font-size:0.83rem;">
                Slice global COVID-19 metrics dynamically by region, country, and date.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if "who_regions" not in st.session_state:
        st.session_state["who_regions"] = []
    if "countries" not in st.session_state:
        st.session_state["countries"] = []
    if "date_preset" not in st.session_state:
        st.session_state["date_preset"] = "Full Period"
    if "date_range" not in st.session_state:
        st.session_state["date_range"] = (min_date, max_date)
    if "min_cases_rate" not in st.session_state:
        st.session_state["min_cases_rate"] = 1000

    all_regions = sorted(df["WHO Region"].unique().tolist())
    selected_regions = st.sidebar.multiselect(
        "WHO Region",
        options=all_regions,
        key="who_regions",
        placeholder="All WHO Regions",
    )

    scoped_df = (
        df[df["WHO Region"].isin(selected_regions)] if selected_regions else df
    )
    available_countries = sorted(scoped_df["Country/Region"].unique().tolist())

    # Keep only countries that remain valid under the selected WHO Region(s).
    valid_existing_countries = [
        c for c in st.session_state["countries"] if c in available_countries
    ]
    if valid_existing_countries != st.session_state["countries"]:
        st.session_state["countries"] = valid_existing_countries

    selected_countries = st.sidebar.multiselect(
        "Country / Region",
        options=available_countries,
        key="countries",
        placeholder="All Countries",
    )

    st.sidebar.markdown("---")
    preset = st.sidebar.selectbox(
        "Quick Date Range",
        options=["Full Period", "Last 30 Days", "Last 60 Days", "Last 90 Days", "Custom"],
        key="date_preset",
    )

    if preset == "Full Period":
        st.session_state["date_range"] = (min_date, max_date)
    elif preset == "Last 30 Days":
        st.session_state["date_range"] = (
            max(min_date, max_date - timedelta(days=29)),
            max_date,
        )
    elif preset == "Last 60 Days":
        st.session_state["date_range"] = (
            max(min_date, max_date - timedelta(days=59)),
            max_date,
        )
    elif preset == "Last 90 Days":
        st.session_state["date_range"] = (
            max(min_date, max_date - timedelta(days=89)),
            max_date,
        )

    picked_dates = st.sidebar.date_input(
        "Date Range",
        min_value=min_date,
        max_value=max_date,
        key="date_range",
    )

    if isinstance(picked_dates, tuple) and len(picked_dates) == 2:
        start_date, end_date = picked_dates
    elif isinstance(picked_dates, tuple) and len(picked_dates) == 1:
        start_date = end_date = picked_dates[0]
    else:
        start_date = end_date = picked_dates

    if start_date > end_date:
        start_date, end_date = end_date, start_date

    st.sidebar.markdown("---")
    min_cases_rate = st.sidebar.slider(
        "Min Confirmed Cases (for Rate Rankings)",
        min_value=0,
        max_value=50000,
        step=500,
        key="min_cases_rate",
        help="Filters out tiny sample sizes when ranking highest CFR (%) and Recovery Rate (%). Set to 0 to include every country.",
    )

    st.sidebar.button(
        "↺ Reset All Filters",
        on_click=_reset_filters,
        args=(min_date, max_date),
        width="stretch",
    )

    st.sidebar.markdown("---")
    st.sidebar.caption(
        f"Dataset: `full_grouped.csv` · {len(df):,} rows · "
        f"{df['Country/Region'].nunique()} countries · "
        f"{min_date.strftime('%b %d, %Y')} – {max_date.strftime('%b %d, %Y')}"
    )

    return selected_regions, selected_countries, start_date, end_date, min_cases_rate


def main() -> None:
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

    try:
        df = load_covid_data()
    except FileNotFoundError as exc:
        st.error(f"Dataset file could not be found: {exc}")
        st.stop()
    except ValueError as exc:
        st.error(f"Dataset validation error: {exc}")
        st.stop()
    except Exception as exc:
        st.error(f"Unexpected error loading dataset: {exc}")
        st.stop()

    min_date = df["Date"].min().date()
    max_date = df["Date"].max().date()

    selected_regions, selected_countries, start_date, end_date, min_cases_rate = (
        _render_sidebar(df, min_date, max_date)
    )

    filtered_df = filter_covid_data(
        df,
        selected_regions=selected_regions,
        selected_countries=selected_countries,
        start_date=start_date,
        end_date=end_date,
    )

    st.markdown(
        f"""
        <div class="hero-banner">
            <div>
                <h1 class="hero-title">COVID-19 Global Analytics Dashboard</h1>
                <p class="hero-subtitle">
                    Interactive global epidemiological tracker migrated from Power BI to Streamlit &amp; Plotly
                </p>
            </div>
            <div class="hero-badge">
                Snapshot: {start_date.strftime('%b %d, %Y')} → {end_date.strftime('%b %d, %Y')}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if filtered_df.empty:
        st.warning(
            "No records match the current filter combination. Please adjust your sidebar selections or click **Reset All Filters**."
        )
        st.stop()

    kpis = compute_kpis(filtered_df)
    ts_df = build_time_series(filtered_df)
    country_summary = build_country_summary(filtered_df)
    region_summary = build_region_summary(country_summary)

    region_label = (
        ", ".join(selected_regions) if selected_regions else f"All {kpis.region_count} WHO Regions"
    )
    country_label = (
        f"{len(selected_countries)} Selected Countries"
        if selected_countries
        else f"All {kpis.country_count} Countries"
    )
    st.markdown(
        f"""
        <div class="filter-pill-bar">
            <strong>Active Scope:</strong> {region_label} &nbsp;|&nbsp;
            {country_label} &nbsp;|&nbsp;
            <strong>Latest Snapshot Date:</strong> {kpis.snapshot_date.strftime('%Y-%m-%d') if kpis.snapshot_date else 'N/A'}
        </div>
        """,
        unsafe_allow_html=True,
    )

    # A. KPI Cards
    _render_kpi_cards(kpis)

    # B. Trends Over Time & Geographical Distribution
    col_trend, col_map = st.columns([1.05, 1.0], gap="medium")

    with col_trend:
        with st.container(border=True):
            st.markdown(
                '<div class="section-header">Confirmed, Deaths & Recovered Trends Over Time</div>',
                unsafe_allow_html=True,
            )
            t_col1, t_col2 = st.columns([1.2, 1])
            with t_col1:
                trend_mode = st.radio(
                    "Trend View",
                    options=["Cumulative", "Daily New"],
                    horizontal=True,
                    label_visibility="collapsed",
                )
            with t_col2:
                show_rolling = (
                    st.checkbox("7-day rolling avg", value=True)
                    if trend_mode == "Daily New"
                    else False
                )
            st.plotly_chart(
                plot_trends_over_time(ts_df, mode=trend_mode, show_rolling=show_rolling),
                width="stretch",
            )

    with col_map:
        with st.container(border=True):
            st.markdown(
                '<div class="section-header">Geographical Distribution of Cases</div>',
                unsafe_allow_html=True,
            )
            m_col1, m_col2 = st.columns([1.1, 1])
            with m_col1:
                map_metric = st.selectbox(
                    "Map Metric",
                    options=[
                        "Confirmed",
                        "Deaths",
                        "Recovered",
                        "Active",
                        "CFR (%)",
                        "Recovery Rate (%)",
                    ],
                    label_visibility="collapsed",
                )
            with m_col2:
                map_style = st.radio(
                    "Map Type",
                    options=["Choropleth", "Bubble Map"],
                    horizontal=True,
                    label_visibility="collapsed",
                )
            st.plotly_chart(
                plot_geo_distribution(
                    country_summary, metric=map_metric, map_style=map_style
                ),
                width="stretch",
            )

    # C. Top 10 Confirmed & Top 10 Deaths
    col_top_conf, col_top_death = st.columns(2, gap="medium")

    with col_top_conf:
        with st.container(border=True):
            st.markdown(
                '<div class="section-header">Top 10 Countries by Confirmed Cases</div>',
                unsafe_allow_html=True,
            )
            st.plotly_chart(
                plot_top_n_bar(
                    country_summary, metric="Confirmed", n=10, color_scale=BLUE_SCALE
                ),
                width="stretch",
            )

    with col_top_death:
        with st.container(border=True):
            st.markdown(
                '<div class="section-header">Top 10 Countries by Deaths</div>',
                unsafe_allow_html=True,
            )
            st.plotly_chart(
                plot_top_n_bar(
                    country_summary, metric="Deaths", n=10, color_scale=DEATH_SCALE
                ),
                width="stretch",
            )

    # D. Country-wise COVID-19 Statistics & WHO Region Breakdown
    col_country_stats, col_who_region = st.columns(2, gap="medium")

    with col_country_stats:
        with st.container(border=True):
            st.markdown(
                '<div class="section-header">Country-wise COVID-19 Statistics (Confirmed, Recovered & Deaths)</div>',
                unsafe_allow_html=True,
            )
            top_n_compare = st.slider(
                "Countries to compare",
                min_value=5,
                max_value=min(20, max(5, len(country_summary))),
                value=min(10, len(country_summary)),
                key="top_n_compare",
            )
            st.plotly_chart(
                plot_country_statistics(country_summary, top_n=top_n_compare),
                width="stretch",
            )

    with col_who_region:
        with st.container(border=True):
            st.markdown(
                '<div class="section-header">WHO Region Distribution</div>',
                unsafe_allow_html=True,
            )
            st.caption(
                "Regional comparison of cumulative Confirmed cases, Deaths, Recovered, CFR %, and Recovery Rate %."
            )
            st.plotly_chart(
                plot_who_region_breakdown(region_summary),
                width="stretch",
            )

    # E. Recovery Rate & Fatality Rate Comparisons
    with st.container(border=True):
        st.markdown(
            f'<div class="section-header">Case Fatality Rate (CFR) & Recovery Rate Comparisons (Min Confirmed ≥ {min_cases_rate:,})</div>',
            unsafe_allow_html=True,
        )
        r_col1, r_col2 = st.columns(2, gap="medium")
        with r_col1:
            st.markdown("**Top 10 Countries by Case Fatality Rate (CFR %)**")
            st.plotly_chart(
                plot_top_rate_bar(
                    country_summary,
                    rate_col="CFR (%)",
                    min_confirmed=min_cases_rate,
                    top_n=10,
                    color_scale=DEATH_SCALE,
                ),
                width="stretch",
            )
        with r_col2:
            st.markdown("**Top 10 Countries by Recovery Rate (%)**")
            st.plotly_chart(
                plot_top_rate_bar(
                    country_summary,
                    rate_col="Recovery Rate (%)",
                    min_confirmed=min_cases_rate,
                    top_n=10,
                    color_scale=RECOVERY_SCALE,
                ),
                width="stretch",
            )

        st.markdown("**CFR (%) vs. Recovery Rate (%) Across Countries**")
        st.plotly_chart(
            plot_cfr_vs_recovery_scatter(
                country_summary, min_confirmed=min_cases_rate
            ),
            width="stretch",
        )

    # F. Detailed Country-wise Data Table
    with st.container(border=True):
        st.markdown(
            '<div class="section-header">Detailed Country-wise Data Table</div>',
            unsafe_allow_html=True,
        )
        tbl_col1, tbl_col2 = st.columns([2.5, 1])
        with tbl_col1:
            search_query = st.text_input(
                "Search Country or WHO Region",
                placeholder="Type a country or region name (e.g., India, US, Europe)...",
                label_visibility="collapsed",
            )
        display_df = country_summary.drop(columns=["ISO3"]).copy()
        if search_query.strip():
            mask = display_df["Country/Region"].str.contains(
                search_query.strip(), case=False, na=False
            ) | display_df["WHO Region"].str.contains(
                search_query.strip(), case=False, na=False
            )
            display_df = display_df[mask]

        with tbl_col2:
            csv_bytes = display_df.to_csv(index=False).encode("utf-8")
            st.download_button(
                label="⬇ Download Filtered CSV",
                data=csv_bytes,
                file_name=f"covid19_country_summary_{start_date}_{end_date}.csv",
                mime="text/csv",
                width="stretch",
            )

        st.dataframe(
            display_df,
            width="stretch",
            hide_index=True,
            height=420,
            column_config={
                "Country/Region": st.column_config.TextColumn("Country / Region", width="medium"),
                "WHO Region": st.column_config.TextColumn("WHO Region", width="medium"),
                "Confirmed": st.column_config.NumberColumn("Confirmed", format="%d"),
                "Deaths": st.column_config.NumberColumn("Deaths", format="%d"),
                "Recovered": st.column_config.NumberColumn("Recovered", format="%d"),
                "Active": st.column_config.NumberColumn("Active", format="%d"),
                "Period New Cases": st.column_config.NumberColumn("Period New Cases", format="%d"),
                "Period New Deaths": st.column_config.NumberColumn("Period New Deaths", format="%d"),
                "Period New Recovered": st.column_config.NumberColumn("Period New Recovered", format="%d"),
                "CFR (%)": st.column_config.NumberColumn("CFR (%)", format="%.2f%%"),
                "Recovery Rate (%)": st.column_config.NumberColumn(
                    "Recovery Rate (%)", format="%.2f%%"
                ),
            },
        )


if __name__ == "__main__":
    main()
