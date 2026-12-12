"""Data loading, schema validation, and cleaning utilities."""

from __future__ import annotations

from pathlib import Path
from typing import Callable, TypeVar

import pandas as pd

from src.country_codes import COUNTRY_TO_ISO3

F = TypeVar("F", bound=Callable[..., pd.DataFrame])

REQUIRED_COLUMNS: tuple[str, ...] = (
    "Date",
    "Country/Region",
    "Confirmed",
    "Deaths",
    "Recovered",
    "Active",
    "New cases",
    "New deaths",
    "New recovered",
    "WHO Region",
)

NUMERIC_COLUMNS: tuple[str, ...] = (
    "Confirmed",
    "Deaths",
    "Recovered",
    "Active",
    "New cases",
    "New deaths",
    "New recovered",
)


def _cache_data_wrapper(func: F) -> F:
    """Use st.cache_data when Streamlit runtime is available; no-op in unit tests."""
    try:
        import streamlit as st

        return st.cache_data(show_spinner=False)(func)  # type: ignore[return-value]
    except Exception:
        return func


def resolve_dataset_path(custom_path: str | Path | None = None) -> Path:
    """Resolve the relative path to ``full_grouped.csv`` safely."""
    if custom_path is not None:
        candidate = Path(custom_path)
        if candidate.is_file():
            return candidate
        raise FileNotFoundError(f"Dataset file not found at specified path: {candidate}")

    project_root = Path(__file__).resolve().parent.parent
    candidates = [
        project_root / "data" / "full_grouped.csv",
        project_root / "full_grouped.csv",
    ]
    for candidate in candidates:
        if candidate.is_file():
            return candidate

    searched = ", ".join(str(p) for p in candidates)
    raise FileNotFoundError(
        f"Could not locate 'full_grouped.csv'. Checked relative paths: {searched}"
    )


def clean_covid_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Validate schema, parse dates, handle missing values, and add ISO-3 codes."""
    missing_cols = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing_cols:
        raise ValueError(
            f"Dataset is missing required columns: {', '.join(missing_cols)}"
        )

    cleaned = df.copy()

    # Parse dates cleanly and drop rows with unparseable dates.
    cleaned["Date"] = pd.to_datetime(cleaned["Date"], errors="coerce")
    cleaned = cleaned.dropna(subset=["Date"])

    # Clean string dimensions.
    for col in ("Country/Region", "WHO Region"):
        cleaned[col] = (
            cleaned[col]
            .fillna("Unknown")
            .astype(str)
            .str.strip()
            .replace("", "Unknown")
        )

    # Coerce numeric columns and fill missing values with 0.
    for col in NUMERIC_COLUMNS:
        cleaned[col] = (
            pd.to_numeric(cleaned[col], errors="coerce").fillna(0).astype("int64")
        )

    cleaned["ISO3"] = cleaned["Country/Region"].map(COUNTRY_TO_ISO3).fillna("")
    cleaned = cleaned.sort_values(["Date", "Country/Region"]).reset_index(drop=True)
    return cleaned


@_cache_data_wrapper
def load_covid_data(file_path: str | None = None) -> pd.DataFrame:
    """Load, validate, and clean the COVID-19 dataset."""
    resolved_path = resolve_dataset_path(file_path)
    raw_df = pd.read_csv(resolved_path)
    if raw_df.empty:
        raise ValueError("The loaded COVID-19 dataset is empty.")
    return clean_covid_dataframe(raw_df)
