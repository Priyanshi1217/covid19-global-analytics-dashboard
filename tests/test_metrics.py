"""Automated tests for COVID-19 data loading, KPI calculations, and chart builders."""

from __future__ import annotations

from datetime import date
import unittest

from src.charts import (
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
    build_country_summary,
    build_region_summary,
    build_time_series,
    compute_kpis,
    filter_covid_data,
)


class TestCovidDashboardPipeline(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.df = load_covid_data()

    def test_dataset_schema_and_completeness(self) -> None:
        self.assertEqual(len(self.df), 35156)
        self.assertEqual(self.df["Country/Region"].nunique(), 187)
        self.assertEqual(self.df["WHO Region"].nunique(), 6)
        self.assertEqual((self.df["ISO3"] == "").sum(), 0)

    def test_full_dataset_kpis_match_latest_snapshot(self) -> None:
        kpis = compute_kpis(self.df)
        self.assertEqual(kpis.total_confirmed, 16480485)
        self.assertEqual(kpis.total_deaths, 654036)
        self.assertEqual(kpis.total_recovered, 9468087)
        self.assertEqual(kpis.total_active, 6358362)
        self.assertAlmostEqual(kpis.cfr_pct, 3.968548255709708, places=4)
        self.assertAlmostEqual(kpis.recovery_rate_pct, 57.450293483474546, places=4)
        self.assertEqual(kpis.snapshot_date, date(2020, 7, 27))

    def test_filters_and_empty_handling(self) -> None:
        europe = filter_covid_data(self.df, selected_regions=["Europe"])
        self.assertGreater(len(europe), 0)
        self.assertTrue((europe["WHO Region"] == "Europe").all())

        india_june = filter_covid_data(
            self.df,
            selected_countries=["India"],
            start_date=date(2020, 6, 1),
            end_date=date(2020, 6, 30),
        )
        kpis = compute_kpis(india_june)
        self.assertEqual(kpis.country_count, 1)
        self.assertEqual(kpis.snapshot_date, date(2020, 6, 30))
        self.assertGreater(kpis.total_confirmed, 0)

        empty = filter_covid_data(self.df, selected_countries=["NonExistent"])
        empty_kpis = compute_kpis(empty)
        self.assertEqual(empty_kpis.total_confirmed, 0)
        self.assertEqual(empty_kpis.cfr_pct, 0.0)
        self.assertIsNone(empty_kpis.snapshot_date)

    def test_aggregations_and_charts(self) -> None:
        ts_df = build_time_series(self.df)
        country_df = build_country_summary(self.df)
        region_df = build_region_summary(country_df)

        self.assertEqual(len(ts_df), 188)
        self.assertEqual(len(country_df), 187)
        self.assertEqual(len(region_df), 6)
        self.assertEqual(country_df.iloc[0]["Country/Region"], "US")

        # Verify all Plotly figure builders execute cleanly
        self.assertGreater(len(plot_trends_over_time(ts_df, "Cumulative").data), 0)
        self.assertGreater(len(plot_trends_over_time(ts_df, "Daily New", True).data), 0)
        self.assertGreater(len(plot_geo_distribution(country_df, "Confirmed", "Choropleth").data), 0)
        self.assertGreater(len(plot_geo_distribution(country_df, "Deaths", "Bubble Map").data), 0)
        self.assertGreater(len(plot_top_n_bar(country_df, "Confirmed", 10).data), 0)
        self.assertGreater(len(plot_country_statistics(country_df, 10).data), 0)
        self.assertGreater(len(plot_who_region_breakdown(region_df).data), 0)
        self.assertGreater(len(plot_top_rate_bar(country_df, "CFR (%)", 1000, 10).data), 0)
        self.assertGreater(len(plot_cfr_vs_recovery_scatter(country_df, 1000).data), 0)


if __name__ == "__main__":
    unittest.main()
