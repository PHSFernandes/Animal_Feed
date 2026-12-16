from __future__ import annotations
from pathlib import Path
import pandas as pd
import streamlit as st
from src.i18n import COUNTRY_CONFIG


@st.cache_data(show_spinner=False)
def load_country_foods(country_code: str) -> pd.DataFrame:
    config = COUNTRY_CONFIG[country_code]
    p_parquet = Path(config["parquet_path"])
    if p_parquet.exists():
        return pd.read_parquet(p_parquet)
    p_csv = p_parquet.with_suffix(".csv")
    return pd.read_csv(p_csv)


@st.cache_data(show_spinner=False)
def load_reference_table(country_code: str, species: str) -> pd.DataFrame:
    if country_code == "US":
        path = Path("data/reference/aafco_adult.csv")
    else:
        path = Path(f"data/reference/fediaf_{species}_adult.csv")
    return pd.read_csv(path)
