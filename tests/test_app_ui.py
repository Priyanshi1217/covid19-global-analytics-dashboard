"""End-to-end Streamlit AppTest verification for app.py."""

from __future__ import annotations

from pathlib import Path
import unittest
from streamlit.testing.v1 import AppTest

APP_PATH = str(Path(__file__).resolve().parent.parent / "app.py")


class TestStreamlitApp(unittest.TestCase):
    def test_initial_render_no_exceptions(self) -> None:
        at = AppTest.from_file(APP_PATH, default_timeout=30)
        at.run()
        self.assertFalse(at.exception, f"App raised exception: {at.exception}")
        self.assertFalse(at.error, f"App displayed error: {at.error}")
        self.assertFalse(at.warning, f"App displayed warning: {at.warning}")
        self.assertGreaterEqual(len(at.dataframe), 1)

    def test_filters_update_dashboard_without_errors(self) -> None:
        at = AppTest.from_file(APP_PATH, default_timeout=30)
        at.run()
        self.assertFalse(at.exception)

        # Filter by WHO Region = Europe
        at.sidebar.multiselect[0].select("Europe").run()
        self.assertFalse(at.exception)
        self.assertFalse(at.error)

        # Filter by Date preset = Last 30 Days
        at.sidebar.selectbox[0].select("Last 30 Days").run()
        self.assertFalse(at.exception)
        self.assertFalse(at.error)

        # Reset filters button
        at.sidebar.button[0].click().run()
        self.assertFalse(at.exception)
        self.assertEqual(at.sidebar.multiselect[0].value, [])


if __name__ == "__main__":
    unittest.main()
