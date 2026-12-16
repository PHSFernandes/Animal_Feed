from __future__ import annotations
import streamlit as st
from src.database import init_db
from src.energy import calculate_mer, calculate_rer, default_mer_factor
from src.i18n import t
from src.repository import list_patients_for_vet, save_owner_and_patient

init_db()
lang = st.session_state.get("lang", "pt")

if "patient" not in st.session_state:
    st.session_state["patient"] = {}

st.title("1. " + t("patient_form_header", lang))

vet_data = st.session_state.get("vet_data")
if not vet_data:
    st.warning("Registe ou seleccione primeiro o Médico-Veterinário e a Clínica na página '00_Veterinario'.")
    st.stop()

st.caption(f"MVD: **{vet_data['name']}** ({vet_data['license_number']}) — **{vet_data['clinic_name']}**")

with st.form("clinical_registration"):
    col1, col2 = st.columns(2)
    with col1:
        st.subheader(t("owner_header", lang))
        owner_name = st.text_input(t("owner_name", lang), value="")
        owner_contact = st.text_input(t("owner_contact", lang), value="")

    with col2:
        st.subheader(t("patient_form_header", lang))
        patient_name = st.text_input(t("patient_name", lang), value="")
        species = st.selectbox(t("species", lang), ["dog", "cat"], format_func=lambda x: t(x, lang))
        breed = st.text_input(t("breed", lang), value="")
        neutered = st.checkbox(t("neutered", lang), value=True)
        weight_kg = st.number_input(t("weight", lang), min_value=0.2, max_value=120.0, value=10.0, step=0.1)
        condition = st.text_input(t("condition", lang), value="Manutenção adulto")

    submitted = st.form_submit_button(t("save_patient_btn", lang), type="primary")
    if submitted:
        if not owner_name.strip() or not patient_name.strip():
            st.error("Preencha o nome do Tutor e do Paciente.")
        else:
            patient_id = save_owner_and_patient(
                vet_id=vet_data["id"],
                owner_name=owner_name,
                owner_contact=owner_contact,
                patient_data={
                    "name": patient_name,
                    "species": species,
                    "breed": breed,
                    "neutered": neutered,
                    "current_weight_kg": weight_kg,
                    "primary_condition": condition,
                },
            )
            obesity_prone = "obes" in condition.lower()
            rer = calculate_rer(weight_kg)
            factor = default_mer_factor(species=species, neutered=neutered, obesity_prone=obesity_prone)
            mer = calculate_mer(rer, factor)

            st.session_state["patient"].update(
                {
                    "id": patient_id,
                    "name": patient_name,
                    "owner_name": owner_name,
                    "species": species,
                    "breed": breed,
                    "current_weight_kg": weight_kg,
                    "neutered": neutered,
                    "primary_condition": condition,
                    "rer": rer,
                    "mer": mer,
                }
            )
            st.success(f"{t('saved_success', lang)} (ID Paciente: {patient_id} | MER: {mer:.0f} kcal/dia)")

patients = list_patients_for_vet(vet_data["id"])
if patients:
    st.divider()
    st.subheader("Pacientes Registados")
    st.dataframe(patients, use_container_width=True)
