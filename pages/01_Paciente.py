from __future__ import annotations
import streamlit as st
from src.database import init_db
from src.i18n import t
from src.repository import get_or_create_vet, list_patients_for_vet, save_owner_and_patient

init_db()
lang = st.session_state.get("lang", "pt")

st.title("1. " + t("patient_form_header", lang))

with st.form("clinical_registration"):
    col1, col2 = st.columns(2)
    with col1:
        st.subheader(t("vet_header", lang))
        vet_name = st.text_input(t("vet_name", lang), value=st.session_state.get("vet_name", "Dr. Silva"))
        vet_license = st.text_input(t("vet_license", lang), value="OMV-1234")
        clinic_name = st.text_input(t("clinic_name", lang), value="Clínica Veterinária Central")

        st.subheader(t("owner_header", lang))
        owner_name = st.text_input(t("owner_name", lang), value="João Martins")
        owner_contact = st.text_input(t("owner_contact", lang), value="joao@exemplo.com")

    with col2:
        st.subheader(t("patient_form_header", lang))
        patient_name = st.text_input(t("patient_name", lang), value="Max")
        species = st.selectbox(t("species", lang), ["dog", "cat"], format_func=lambda x: t(x, lang))
        breed = st.text_input(t("breed", lang), value="Labrador")
        neutered = st.checkbox(t("neutered", lang), value=True)
        weight_kg = st.number_input(t("weight", lang), min_value=0.2, max_value=120.0, value=15.0, step=0.1)
        condition = st.text_input(t("condition", lang), value="Manutenção adulto")

    submitted = st.form_submit_button(t("save_patient_btn", lang), type="primary")
    if submitted and vet_name and owner_name and patient_name:
        vet_id = get_or_create_vet(vet_name, vet_license, clinic_name)
        patient_id = save_owner_and_patient(
            vet_id=vet_id,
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
        st.session_state["vet_id"] = vet_id
        st.session_state["vet_name"] = vet_name
        st.session_state["patient"].update(
            {
                "id": patient_id,
                "name": patient_name,
                "species": species,
                "current_weight_kg": weight_kg,
                "neutered": neutered,
                "primary_condition": condition,
            }
        )
        st.success(f"{t('saved_success', lang)} (ID Paciente: {patient_id})")

if "vet_id" in st.session_state:
    st.divider()
    patients = list_patients_for_vet(st.session_state["vet_id"])
    if patients:
        st.subheader("Pacientes Registados")
        st.dataframe(patients, use_container_width=True)
