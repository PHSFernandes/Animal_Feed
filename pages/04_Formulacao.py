from __future__ import annotations
import pandas as pd
import streamlit as st
from src.database import init_db
from src.i18n import COUNTRY_CONFIG, t
from src.loaders import load_country_foods
from src.optimisation import optimise_recipe
from src.repository import (
    get_or_create_vet,
    list_patient_diets,
    list_vet_templates,
    save_custom_template,
    save_patient_diet,
)

init_db()
lang = st.session_state.get("lang", "pt")
country_code = st.session_state.get("selected_country", "PT")
foods_df = load_country_foods(country_code)

vet_id = st.session_state.get("vet_id") or get_or_create_vet("Dr. Silva")
st.session_state["vet_id"] = vet_id

patient = st.session_state.get("patient", {"id": None, "name": "Paciente", "species": "dog", "mer": 600.0})
target_mer = float(patient.get("mer", 600.0))

st.title("4. " + t("formulation_title", lang))
st.caption(f"Paciente: **{patient.get('name')}** | MER Alvo: **{target_mer:.0f} kcal/dia** | Base: **{COUNTRY_CONFIG[country_code]['source_name']}**")

templates = list_vet_templates(vet_id, species=patient.get("species"))
if templates:
    with st.expander(t("templates_section", lang), expanded=True):
        tpl_map = {f"{tpl['template_name']} ({tpl['condition_tag']} - {tpl['reference_kcal']:.0f} kcal)": tpl for tpl in templates}
        chosen_label = st.selectbox("Modelo", list(tpl_map.keys()))
        if st.button(t("load_template_btn", lang)):
            chosen_tpl = tpl_map[chosen_label]
            scale = target_mer / chosen_tpl["reference_kcal"] if chosen_tpl["reference_kcal"] > 0 else 1.0
            scaled_items = [
                {"food_id": it["food_id"], "food_name": it["food_name"], "grams": round(it["grams"] * scale, 1)}
                for it in chosen_tpl["items"]
            ]
            st.session_state["current_recipe"] = scaled_items
            st.success(f"Modelo aplicado e escalado ({scale:.2f}x) para {target_mer:.0f} kcal/dia.")

st.subheader(t("ingredients_section", lang))
food_options = dict(zip(foods_df["food_name"], foods_df["food_id"]))

default_names = []
if "current_recipe" in st.session_state:
    id_to_name = dict(zip(foods_df["food_id"], foods_df["food_name"]))
    default_names = [id_to_name[i["food_id"]] for i in st.session_state["current_recipe"] if i["food_id"] in id_to_name]

if not default_names:
    default_names = list(food_options.keys())[:3]

selected_names = st.multiselect(t("select_foods", lang), options=list(food_options.keys()), default=default_names)

if selected_names:
    selected_ids = [food_options[n] for n in selected_names]
    cand_df = foods_df[foods_df["food_id"].isin(selected_ids)].copy()

    if st.button(t("optimise_btn", lang)):
        opt_df = optimise_recipe(
            candidate_foods=cand_df,
            target_kcal=target_mer,
            nutrient_bounds_per_1000kcal={"protein_g": (45.0, None), "fat_g": (13.75, None)},
        )
        st.session_state["current_recipe"] = opt_df.to_dict(orient="records")

    existing_grams = {
        it["food_id"]: it["grams"] for it in st.session_state.get("current_recipe", [])
    }
    recipe_rows = [
        {
            "food_id": fid,
            "food_name": name,
            "grams": float(existing_grams.get(fid, 100.0)),
        }
        for name, fid in zip(selected_names, selected_ids)
    ]

    edited_df = st.data_editor(
        pd.DataFrame(recipe_rows),
        column_config={"food_id": None, "grams": st.column_config.NumberColumn("Gramas / dia", min_value=0.0, step=5.0)},
        hide_index=True,
        use_container_width=True,
    )
    st.session_state["current_recipe"] = edited_df.to_dict(orient="records")

    col_a, col_b = st.columns(2)
    with col_a:
        diet_title = st.text_input(t("save_diet_title", lang), value=f"Dieta {patient.get('name', 'Paciente')}")
        if st.button(t("save_diet_btn", lang), type="primary"):
            if not patient.get("id"):
                st.warning("Registe primeiro o paciente na Página 1 para vincular ao histórico.")
            else:
                save_patient_diet(
                    patient_id=patient["id"],
                    vet_id=vet_id,
                    title=diet_title,
                    country_db=country_code,
                    target_kcal=target_mer,
                    items=st.session_state["current_recipe"],
                )
                st.success(t("saved_success", lang))

    with col_b:
        tpl_name = st.text_input(t("template_name_input", lang), value="Modelo Manutenção Base")
        if st.button(t("save_template_btn", lang)):
            save_custom_template(
                vet_id=vet_id,
                template_name=tpl_name,
                species=patient.get("species", "dog"),
                condition_tag=patient.get("primary_condition", "Geral"),
                country_db=country_code,
                reference_kcal=target_mer,
                items=st.session_state["current_recipe"],
            )
            st.success(t("saved_success", lang))

if patient.get("id"):
    history = list_patient_diets(patient["id"])
    if history:
        st.divider()
        st.subheader("Histórico de Dietas do Paciente")
        st.dataframe(history, use_container_width=True)
