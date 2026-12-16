from __future__ import annotations
import streamlit as st
from src.database import init_db
from src.energy import calculate_mer, calculate_rer, default_mer_factor
from src.i18n import COUNTRY_CONFIG, t
from src.loaders import load_country_foods

st.set_page_config(page_title="Vet Nutrition Formulator", page_icon="🐾", layout="wide")
init_db()

if "patient" not in st.session_state:
    st.session_state["patient"] = {
        "id": None,
        "name": "Paciente Teste",
        "species": "dog",
        "current_weight_kg": 10.0,
        "neutered": True,
        "primary_condition": "Manutenção",
    }

with st.sidebar:
    country_code = st.selectbox(
        "País / Pays / Country",
        options=list(COUNTRY_CONFIG.keys()),
        format_func=lambda code: COUNTRY_CONFIG[code]["label"],
        key="selected_country",
    )
    lang = COUNTRY_CONFIG[country_code]["lang"]
    st.session_state["lang"] = lang
    st.caption(f"{t('active_db', lang)}: **{COUNTRY_CONFIG[country_code]['source_name']}**")
    st.caption(f"{t('guideline_ref', lang)}: **{COUNTRY_CONFIG[country_code]['guideline']}**")

    st.divider()
    st.header(t("patient_header", lang))

    p = st.session_state["patient"]
    species = st.selectbox(
        t("species", lang),
        options=["dog", "cat"],
        index=0 if p["species"] == "dog" else 1,
        format_func=lambda x: t(x, lang),
    )
    weight_kg = st.number_input(
        t("weight", lang),
        min_value=0.2,
        max_value=120.0,
        value=float(p["current_weight_kg"]),
        step=0.1,
    )
    neutered = st.checkbox(t("neutered", lang), value=bool(p["neutered"]))
    obesity_prone = st.checkbox(t("obesity_prone", lang), value=False)

    rer = calculate_rer(weight_kg)
    factor = default_mer_factor(species=species, neutered=neutered, obesity_prone=obesity_prone)
    mer = calculate_mer(rer, factor)

    st.session_state["patient"].update(
        {"species": species, "current_weight_kg": weight_kg, "neutered": neutered, "rer": rer, "mer": mer}
    )

    st.divider()
    st.metric(t("rer_label", lang), f"{rer:.0f} kcal/dia")
    st.metric(t("mer_label", lang), f"{mer:.0f} kcal/dia", delta=t("factor_delta", lang, factor=factor))

st.title(t("app_title", lang))
st.caption(t("app_subtitle", lang))
st.session_state["foods_df"] = load_country_foods(country_code)

st.info(t("select_module_info", lang))
st.dataframe(st.session_state["foods_df"].head(10), use_container_width=True)
