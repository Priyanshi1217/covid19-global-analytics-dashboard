"""KPI calculations and dataset aggregations for the COVID-19 dashboard."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class DashboardKPIs:
    """Summary KPI values computed dynamically from filtered data."""

    total_confirmed: int
    total_deaths: int
    total_recovered: int
    total_active: int
    cfr_pct: float
    recovery_rate_pct: float
    period_new_cases: int
    period_new_deaths: int
    period_new_recovered: int
    snapshot_date: date | None
    country_count: int
    region_count: int


def filter_covid_data(
    df: pd.DataFrame,
    selected_regions: list[str] | None = None,
    selected_countries: list[str] | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
) -> pd.DataFrame:
    """Filter the dataset by WHO Region, Country/Region, and Date range."""
    filtered = df
    if selected_regions:
        filtered = filtered[filtered["WHO Region"].isin(selected_regions)]
    if selected_countries:
        filtered = filtered[filtered["Country/Region"].isin(selected_countries)]
    if start_date is not None:
        filtered = filtered[filtered["Date"] >= pd.Timestamp(start_date)]
    if end_date is not None:
        filtered = filtered[filtered["Date"] <= pd.Timestamp(end_date)]
    return filtered


def _latest_country_snapshots(df_filtered: pd.DataFrame) -> pd.DataFrame:
    """Return each country's latest available cumulative row in the filtered window."""
    if df_filtered.empty:
        return df_filtered.copy()
    return (
        df_filtered.sort_values("Date")
        .groupby("Country/Region", as_index=False)
        .last()
    )


def compute_kpis(df_filtered: pd.DataFrame) -> DashboardKPIs:
    """Compute cumulative snapshot KPIs and period deltas safely."""
    if df_filtered.empty:
        return DashboardKPIs(
            total_confirmed=0,
            total_deaths=0,
            total_recovered=0,
            total_active=0,
            cfr_pct=0.0,
            recovery_rate_pct=0.0,
            period_new_cases=0,
            period_new_deaths=0,
            period_new_recovered=0,
            snapshot_date=None,
            country_count=0,
            region_count=0,
        )

    latest = _latest_country_snapshots(df_filtered)

    total_confirmed = int(latest["Confirmed"].sum())
    total_deaths = int(latest["Deaths"].sum())
    total_recovered = int(latest["Recovered"].sum())
    total_active = int(latest["Active"].sum())

    cfr_pct = (total_deaths / total_confirmed * 100.0) if total_confirmed > 0 else 0.0
    recovery_rate_pct = (
        (total_recovered / total_confirmed * 100.0) if total_confirmed > 0 else 0.0
    )

    period_new_cases = int(df_filtered["New cases"].sum())
    period_new_deaths = int(df_filtered["New deaths"].sum())
    period_new_recovered = int(df_filtered["New recovered"].sum())

    max_ts = pd.to_datetime(df_filtered["Date"].max())

    return DashboardKPIs(
        total_confirmed=total_confirmed,
        total_deaths=total_deaths,
        total_recovered=total_recovered,
        total_active=total_active,
        cfr_pct=cfr_pct,
        recovery_rate_pct=recovery_rate_pct,
        period_new_cases=period_new_cases,
        period_new_deaths=period_new_deaths,
        period_new_recovered=period_new_recovered,
        snapshot_date=max_ts.date(),
        country_count=int(latest["Country/Region"].nunique()),
        region_count=int(latest["WHO Region"].nunique()),
    )


def build_time_series(df_filtered: pd.DataFrame) -> pd.DataFrame:
    """Aggregate global/filtered metrics by Date with 7-day rolling averages."""
    if df_filtered.empty:
        return pd.DataFrame(
            columns=[
                "Date",
                "Confirmed",
                "Deaths",
                "Recovered",
                "Active",
                "New cases",
                "New deaths",
                "New recovered",
                "New cases (7d avg)",
                "New deaths (7d avg)",
                "New recovered (7d avg)",
            ]
        )

    ts = (
        df_filtered.groupby("Date", as_index=False)[
            [
                "Confirmed",
                "Deaths",
                "Recovered",
                "Active",
                "New cases",
                "New deaths",
                "New recovered",
            ]
        ]
        .sum()
        .sort_values("Date")
        .reset_index(drop=True)
    )

    ts["New cases (7d avg)"] = ts["New cases"].rolling(window=7, min_periods=1).mean()
    ts["New deaths (7d avg)"] = ts["New deaths"].rolling(window=7, min_periods=1).mean()
    ts["New recovered (7d avg)"] = (
        ts["New recovered"].rolling(window=7, min_periods=1).mean()
    )
    return ts


def build_country_summary(df_filtered: pd.DataFrame) -> pd.DataFrame:
    """Build per-country summary combining latest cumulative totals and period deltas."""
    if df_filtered.empty:
        return pd.DataFrame(
            columns=[
                "Country/Region",
                "WHO Region",
                "ISO3",
                "Confirmed",
                "Deaths",
                "Recovered",
                "Active",
                "Period New Cases",
                "Period New Deaths",
                "Period New Recovered",
                "CFR (%)",
                "Recovery Rate (%)",
            ]
        )

    latest = _latest_country_snapshots(df_filtered)[
        [
            "Country/Region",
            "WHO Region",
            "ISO3",
            "Confirmed",
            "Deaths",
            "Recovered",
            "Active",
        ]
    ]

    period_sums = (
        df_filtered.groupby("Country/Region", as_index=False)[
            ["New cases", "New deaths", "New recovered"]
        ]
        .sum()
        .rename(
            columns={
                "New cases": "Period New Cases",
                "New deaths": "Period New Deaths",
                "New recovered": "Period New Recovered",
            }
        )
    )

    summary = latest.merge(period_sums, on="Country/Region", how="left")
    confirmed_arr = summary["Confirmed"].to_numpy(dtype=float)
    summary["CFR (%)"] = np.where(
        confirmed_arr > 0,
        summary["Deaths"].to_numpy(dtype=float) / confirmed_arr * 100.0,
        0.0,
    ).round(2)
    summary["Recovery Rate (%)"] = np.where(
        confirmed_arr > 0,
        summary["Recovered"].to_numpy(dtype=float) / confirmed_arr * 100.0,
        0.0,
    ).round(2)

    return summary.sort_values("Confirmed", ascending=False).reset_index(drop=True)


def build_region_summary(country_summary: pd.DataFrame) -> pd.DataFrame:
    """Aggregate latest country snapshots by WHO Region."""
    if country_summary.empty:
        return pd.DataFrame(
            columns=[
                "WHO Region",
                "Countries",
                "Confirmed",
                "Deaths",
                "Recovered",
                "Active",
                "CFR (%)",
                "Recovery Rate (%)",
            ]
        )

    region_df = (
        country_summary.groupby("WHO Region", as_index=False)
        .agg(
            Countries=("Country/Region", "count"),
            Confirmed=("Confirmed", "sum"),
            Deaths=("Deaths", "sum"),
            Recovered=("Recovered", "sum"),
            Active=("Active", "sum"),
        )
        .sort_values("Confirmed", ascending=False)
        .reset_index(drop=True)
    )
    confirmed_arr = region_df["Confirmed"].to_numpy(dtype=float)
    region_df["CFR (%)"] = np.where(
        confirmed_arr > 0,
        region_df["Deaths"].to_numpy(dtype=float) / confirmed_arr * 100.0,
        0.0,
    ).round(2)
    region_df["Recovery Rate (%)"] = np.where(
        confirmed_arr > 0,
        region_df["Recovered"].to_numpy(dtype=float) / confirmed_arr * 100.0,
        0.0,
    ).round(2)
    return region_df
