"""Interactive Plotly visualizations styled with the blue-and-white Power BI palette."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

# Color palette inspired by the Power BI CY23SU04 theme
PRIMARY_BLUE = "#118DFF"
DEEP_NAVY = "#12239E"
SKY_BLUE = "#4092FF"
DEATH_CORAL = "#D64550"
RECOVERY_GREEN = "#1AAB40"
TEXT_DARK = "#1B2A4A"
TEXT_MUTED = "#5A6B8C"
GRID_COLOR = "#E6EEF8"

BLUE_SCALE = ["#E6F2FF", "#99CCFF", "#4092FF", "#118DFF", "#0B5ED7", "#12239E"]
DEATH_SCALE = ["#FDECEC", "#F7B2B7", "#E66C75", "#D64550", "#A62632"]
RECOVERY_SCALE = ["#E8F8ED", "#9FE2B3", "#49C76E", "#1AAB40", "#0F7A2B"]


def _apply_base_layout(fig: go.Figure, height: int = 380) -> go.Figure:
    """Apply consistent blue-and-white typography, margins, and grid styling."""
    fig.update_layout(
        height=height,
        margin=dict(l=16, r=16, t=36, b=16),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(255,255,255,0.0)",
        font=dict(family="Segoe UI, Inter, sans-serif", color=TEXT_DARK, size=12),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1,
            bgcolor="rgba(255,255,255,0.8)",
        ),
        xaxis=dict(gridcolor=GRID_COLOR, zeroline=False, showline=False),
        yaxis=dict(gridcolor=GRID_COLOR, zeroline=False, showline=False),
    )
    return fig


def plot_trends_over_time(
    ts_df: pd.DataFrame,
    mode: str = "Cumulative",
    show_rolling: bool = True,
) -> go.Figure:
    """Plot Confirmed, Deaths, and Recovered trends over time."""
    fig = go.Figure()

    if mode == "Cumulative":
        series = [
            ("Confirmed", "Confirmed Cases", PRIMARY_BLUE, "rgba(17, 141, 255, 0.12)"),
            ("Recovered", "Recovered Cases", RECOVERY_GREEN, "rgba(26, 171, 64, 0.10)"),
            ("Deaths", "Deaths", DEATH_CORAL, "rgba(214, 69, 80, 0.08)"),
        ]
        for col, label, color, fill_rgba in series:
            fig.add_trace(
                go.Scatter(
                    x=ts_df["Date"],
                    y=ts_df[col],
                    name=label,
                    mode="lines",
                    line=dict(color=color, width=2.8),
                    fill="tozeroy" if col == "Confirmed" else None,
                    fillcolor=fill_rgba if col == "Confirmed" else None,
                    hovertemplate="%{y:,.0f}<extra>" + label + "</extra>",
                )
            )
    else:
        suffix = " (7d avg)" if show_rolling else ""
        series = [
            (
                f"New cases{suffix}",
                "Daily New Cases (7d avg)" if show_rolling else "Daily New Cases",
                PRIMARY_BLUE,
            ),
            (
                f"New recovered{suffix}",
                "Daily New Recovered (7d avg)"
                if show_rolling
                else "Daily New Recovered",
                RECOVERY_GREEN,
            ),
            (
                f"New deaths{suffix}",
                "Daily New Deaths (7d avg)" if show_rolling else "Daily New Deaths",
                DEATH_CORAL,
            ),
        ]
        for col, label, color in series:
            fig.add_trace(
                go.Scatter(
                    x=ts_df["Date"],
                    y=ts_df[col],
                    name=label,
                    mode="lines",
                    line=dict(color=color, width=2.5),
                    hovertemplate="%{y:,.0f}<extra>" + label + "</extra>",
                )
            )

    fig.update_layout(
        hovermode="x unified",
        yaxis_title="Cases",
        xaxis_title=None,
    )
    return _apply_base_layout(fig, height=400)


def plot_geo_distribution(
    country_df: pd.DataFrame,
    metric: str = "Confirmed",
    map_style: str = "Choropleth",
) -> go.Figure:
    """Plot interactive global distribution map (Choropleth or Bubble Map)."""
    mapped = country_df[country_df["ISO3"].astype(str).str.len() == 3].copy()
    if mapped.empty:
        return _apply_base_layout(go.Figure(), height=400)

    scale_map = {
        "Confirmed": BLUE_SCALE,
        "Active": BLUE_SCALE,
        "Deaths": DEATH_SCALE,
        "Recovered": RECOVERY_SCALE,
        "CFR (%)": DEATH_SCALE,
        "Recovery Rate (%)": RECOVERY_SCALE,
    }
    color_scale = scale_map.get(metric, BLUE_SCALE)

    custom_cols = [
        "Country/Region",
        "WHO Region",
        "Confirmed",
        "Deaths",
        "Recovered",
        "Active",
        "CFR (%)",
        "Recovery Rate (%)",
    ]

    if map_style == "Bubble Map":
        fig = px.scatter_geo(
            mapped,
            locations="ISO3",
            locationmode="ISO-3",
            size=metric if (mapped[metric] >= 0).all() else "Confirmed",
            color=metric,
            color_continuous_scale=color_scale,
            size_max=42,
            projection="natural earth",
            custom_data=custom_cols,
        )
        fig.update_traces(
            marker=dict(opacity=0.82, line=dict(width=0.7, color="#FFFFFF"))
        )
    else:
        fig = px.choropleth(
            mapped,
            locations="ISO3",
            locationmode="ISO-3",
            color=metric,
            color_continuous_scale=color_scale,
            projection="natural earth",
            custom_data=custom_cols,
        )
        fig.update_traces(marker_line_color="#FFFFFF", marker_line_width=0.5)

    hovertemplate = (
        "<b>%{customdata[0]}</b> (%{customdata[1]})<br>"
        "Confirmed: %{customdata[2]:,.0f}<br>"
        "Deaths: %{customdata[3]:,.0f}<br>"
        "Recovered: %{customdata[4]:,.0f}<br>"
        "Active: %{customdata[5]:,.0f}<br>"
        "CFR: %{customdata[6]:.2f}% | Recovery: %{customdata[7]:.2f}%"
        "<extra></extra>"
    )
    fig.update_traces(hovertemplate=hovertemplate)

    fig.update_geos(
        showframe=False,
        showcoastlines=True,
        coastlinecolor="#CBD9EC",
        showland=True,
        landcolor="#F1F5FA",
        showocean=True,
        oceancolor="#FAFCFF",
        bgcolor="rgba(0,0,0,0)",
    )
    fig.update_layout(
        height=400,
        margin=dict(l=0, r=0, t=10, b=0),
        paper_bgcolor="rgba(0,0,0,0)",
        coloraxis_colorbar=dict(
            title=dict(text=metric, font=dict(size=11, color=TEXT_DARK)),
            thickness=12,
            len=0.72,
        ),
        font=dict(family="Segoe UI, Inter, sans-serif", color=TEXT_DARK),
    )
    return fig


def plot_top_n_bar(
    country_df: pd.DataFrame,
    metric: str,
    n: int = 10,
    color_scale: list[str] | None = None,
) -> go.Figure:
    """Plot horizontal Top-N countries bar chart for a given metric."""
    if country_df.empty:
        return _apply_base_layout(go.Figure(), height=390)
    top_df = country_df.nlargest(n, metric).sort_values(metric, ascending=True)
    palette = color_scale or BLUE_SCALE

    fig = px.bar(
        top_df,
        x=metric,
        y="Country/Region",
        orientation="h",
        color=metric,
        color_continuous_scale=palette,
        text=metric,
        custom_data=["WHO Region", "Confirmed", "Deaths", "Recovered", "CFR (%)"],
    )
    fig.update_traces(
        texttemplate="%{text:,.0f}",
        textposition="outside",
        cliponaxis=False,
        hovertemplate=(
            "<b>%{y}</b> (%{customdata[0]})<br>"
            f"{metric}: " + "%{x:,.0f}<br>"
            "Confirmed: %{customdata[1]:,.0f} | Deaths: %{customdata[2]:,.0f}<br>"
            "Recovered: %{customdata[3]:,.0f} | CFR: %{customdata[4]:.2f}%"
            "<extra></extra>"
        ),
    )
    fig.update_layout(
        coloraxis_showscale=False,
        xaxis_title=metric,
        yaxis_title=None,
    )
    return _apply_base_layout(fig, height=390)


def plot_country_statistics(country_df: pd.DataFrame, top_n: int = 10) -> go.Figure:
    """Grouped bar chart comparing Confirmed, Recovered, and Deaths by country."""
    subset = country_df.nlargest(top_n, "Confirmed").sort_values(
        "Confirmed", ascending=True
    )
    fig = go.Figure()
    metrics = [
        ("Confirmed", PRIMARY_BLUE),
        ("Recovered", RECOVERY_GREEN),
        ("Deaths", DEATH_CORAL),
    ]
    for col, color in metrics:
        fig.add_trace(
            go.Bar(
                y=subset["Country/Region"],
                x=subset[col],
                name=col,
                orientation="h",
                marker_color=color,
                hovertemplate="%{y}: %{x:,.0f}<extra>" + col + "</extra>",
            )
        )

    fig.update_layout(
        barmode="group",
        xaxis_title="Cases",
        yaxis_title=None,
    )
    return _apply_base_layout(fig, height=410)


def plot_who_region_breakdown(region_df: pd.DataFrame) -> go.Figure:
    """Plot WHO Region share of Confirmed cases and key outcome counts."""
    fig = px.bar(
        region_df.sort_values("Confirmed", ascending=True),
        x="Confirmed",
        y="WHO Region",
        orientation="h",
        color="Confirmed",
        color_continuous_scale=BLUE_SCALE,
        text="Confirmed",
        custom_data=["Countries", "Deaths", "Recovered", "CFR (%)", "Recovery Rate (%)"],
    )
    fig.update_traces(
        texttemplate="%{text:,.0f}",
        textposition="outside",
        cliponaxis=False,
        hovertemplate=(
            "<b>%{y}</b> (%{customdata[0]} countries)<br>"
            "Confirmed: %{x:,.0f}<br>"
            "Deaths: %{customdata[1]:,.0f} (CFR: %{customdata[3]:.2f}%)<br>"
            "Recovered: %{customdata[2]:,.0f} (Recovery: %{customdata[4]:.2f}%)"
            "<extra></extra>"
        ),
    )
    fig.update_layout(
        coloraxis_showscale=False,
        xaxis_title="Confirmed Cases",
        yaxis_title=None,
    )
    return _apply_base_layout(fig, height=410)


def plot_top_rate_bar(
    country_df: pd.DataFrame,
    rate_col: str,
    min_confirmed: int = 1000,
    top_n: int = 10,
    color_scale: list[str] | None = None,
) -> go.Figure:
    """Plot Top-N countries by CFR (%) or Recovery Rate (%) above a case threshold."""
    if country_df.empty:
        return _apply_base_layout(go.Figure(), height=370)
    eligible = country_df[country_df["Confirmed"] >= min_confirmed]
    if eligible.empty:
        eligible = country_df

    top_df = eligible.nlargest(top_n, rate_col).sort_values(rate_col, ascending=True)
    fig = px.bar(
        top_df,
        x=rate_col,
        y="Country/Region",
        orientation="h",
        color=rate_col,
        color_continuous_scale=color_scale or BLUE_SCALE,
        text=rate_col,
        custom_data=["Confirmed", "Deaths", "Recovered", "WHO Region"],
    )
    fig.update_traces(
        texttemplate="%{text:.2f}%",
        textposition="outside",
        cliponaxis=False,
        hovertemplate=(
            "<b>%{y}</b> (%{customdata[3]})<br>"
            f"{rate_col}: " + "%{x:.2f}%<br>"
            "Confirmed: %{customdata[0]:,.0f}<br>"
            "Deaths: %{customdata[1]:,.0f} | Recovered: %{customdata[2]:,.0f}"
            "<extra></extra>"
        ),
    )
    fig.update_layout(
        coloraxis_showscale=False,
        xaxis_title=rate_col,
        yaxis_title=None,
        xaxis=dict(range=[0, max(float(top_df[rate_col].max()) * 1.18, 5.0)]),
    )
    return _apply_base_layout(fig, height=370)


def plot_cfr_vs_recovery_scatter(
    country_df: pd.DataFrame,
    min_confirmed: int = 1000,
) -> go.Figure:
    """Scatter comparison of CFR (%) vs. Recovery Rate (%) sized by Confirmed cases."""
    eligible = country_df[country_df["Confirmed"] >= min_confirmed].copy()
    if eligible.empty:
        eligible = country_df.copy()

    fig = px.scatter(
        eligible,
        x="Recovery Rate (%)",
        y="CFR (%)",
        size="Confirmed",
        color="WHO Region",
        hover_name="Country/Region",
        size_max=44,
        color_discrete_sequence=[
            PRIMARY_BLUE,
            DEEP_NAVY,
            "#00A6A6",
            "#E66C37",
            "#744EC2",
            RECOVERY_GREEN,
        ],
        custom_data=["Confirmed", "Deaths", "Recovered", "Active"],
    )
    fig.update_traces(
        marker=dict(opacity=0.8, line=dict(width=1, color="#FFFFFF")),
        hovertemplate=(
            "<b>%{hovertext}</b><br>"
            "Recovery Rate: %{x:.2f}%<br>"
            "CFR: %{y:.2f}%<br>"
            "Confirmed: %{customdata[0]:,.0f}<br>"
            "Deaths: %{customdata[1]:,.0f} | Recovered: %{customdata[2]:,.0f}"
            "<extra></extra>"
        ),
    )
    fig.update_layout(
        xaxis_title="Recovery Rate (%)",
        yaxis_title="Case Fatality Rate — CFR (%)",
    )
    return _apply_base_layout(fig, height=400)
