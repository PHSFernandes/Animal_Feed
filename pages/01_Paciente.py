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

patients = list_patients_for_vet(vet_data["id"])

def _activate_patient(sel: dict) -> None:
    obesity_prone = "obes" in (sel["condition"] or "").lower()
    rer = calculate_rer(sel["weight_kg"])
    factor = default_mer_factor(
        species=sel["species"],
        neutered=sel["neutered"],
        obesity_prone=obesity_prone,
    )
    mer = calculate_mer(rer, factor)

    st.session_state["patient"] = {
        "id": sel["id"],
        "name": sel["patient_name"],
        "owner_name": sel["owner_name"],
        "species": sel["species"],
        "breed": sel["breed"],
        "current_weight_kg": sel["weight_kg"],
        "neutered": sel["neutered"],
        "primary_condition": sel["condition"],
        "rer": rer,
        "mer": mer,
    }
    st.success(
        f"Ficha carregada: **{sel['patient_name']}** (Tutor: {sel['owner_name']}) | "
        f"RER: {rer:.0f} kcal/dia | MER: {mer:.0f} kcal/dia"
    )

# --- BLOCO 1: CARREGAR FICHA CLÍNICA EXISTENTE (POR TUTOR OU POR ANIMAL) ---
if patients:
    with st.expander("Carregar Ficha Clínica Existente", expanded=True):
        search_mode = st.radio(
            "Pesquisar ficha por:",
            options=["Tutor", "Animal"],
            horizontal=True,
        )

        selected_patient_obj = None

        if search_mode == "Tutor":
            unique_owners = sorted({p["owner_name"] for p in patients})
            chosen_owner = st.selectbox("Seleccionar Tutor", unique_owners)
            owner_pets = [p for p in patients if p["owner_name"] == chosen_owner]

            pet_map = {
                f"{p['patient_name']} ({t(p['species'], lang)} | {p['breed'] or '-'} | {p['weight_kg']:.1f} kg | ID {p['id']})": p
                for p in owner_pets
            }
            chosen_pet_label = st.selectbox(
                f"Animais sob tutela de {chosen_owner} ({len(owner_pets)})",
                list(pet_map.keys()),
            )
            selected_patient_obj = pet_map[chosen_pet_label]

        else:
            all_pets_map = {
                f"{p['patient_name']} (Tutor: {p['owner_name']} | {t(p['species'], lang)} | {p['weight_kg']:.1f} kg | ID {p['id']})": p
                for p in sorted(patients, key=lambda x: x["patient_name"].lower())
            }
            chosen_pet_label = st.selectbox("Seleccionar Animal", list(all_pets_map.keys()))
            selected_patient_obj = all_pets_map[chosen_pet_label]

        if st.button("Carregar Paciente Seleccionado") and selected_patient_obj:
            _activate_patient(selected_patient_obj)

# --- BLOCO 2: REGISTAR NOVO ANIMAL (COM TUTOR EXISTENTE OU NOVO) ---
with st.form("clinical_registration"):
    st.subheader("Registar Novo Paciente")
    col1, col2 = st.columns(2)
    with col1:
        st.subheader(t("owner_header", lang))
        existing_owners = sorted({p["owner_name"] for p in patients}) if patients else []
        owner_choice = st.selectbox(
            "Tutor já registado (ou escolha 'Novo Tutor')",
            options=["+ Novo Tutor"] + existing_owners,
        )
        new_owner_name = st.text_input(t("owner_name", lang) + " (se Novo Tutor)", value="")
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
        final_owner_name = new_owner_name.strip() if owner_choice == "+ Novo Tutor" else owner_choice
        if not final_owner_name or not patient_name.strip():
            st.error("Preencha o nome do Tutor e do Paciente.")
        else:
            patient_id = save_owner_and_patient(
                vet_id=vet_data["id"],
                owner_name=final_owner_name,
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
            _activate_patient(
                {
                    "id": patient_id,
                    "patient_name": patient_name,
                    "owner_name": final_owner_name,
                    "species": species,
                    "breed": breed,
                    "weight_kg": weight_kg,
                    "neutered": neutered,
                    "condition": condition,
                }
            )

if st.session_state.get("patient", {}).get("id"):
    p_act = st.session_state["patient"]
    st.info(
        f"**Paciente Activo na Sessão:** {p_act['name']} (Tutor: {p_act.get('owner_name', '-')}) | "
        f"Peso: {p_act['current_weight_kg']:.1f} kg | MER: {p_act.get('mer', 0):.0f} kcal/dia"
    )

if patients:
    st.divider()
    st.subheader("Todos os Pacientes Registados")
    st.dataframe(patients, use_container_width=True)
