from __future__ import annotations
import streamlit as st
from src.database import init_db
from src.repository import list_vets, upsert_vet

init_db()
lang = st.session_state.get("lang", "pt")

TITLES = {
    "pt": ("0. Médico-Veterinário & Clínica", "Seleccionar Perfil Existente", "Registar / Actualizar Veterinário e Clínica", "Guardar Perfil Profissional", "Perfil activo definido com sucesso!"),
    "fr": ("0. Vétérinaire & Clinique", "Sélectionner un Profil Existant", "Enregistrer / Mettre à jour Vétérinaire et Clinique", "Enregistrer le Profil Professionnel", "Profil actif défini avec succès !"),
    "en": ("0. Veterinarian & Clinic", "Select Existing Profile", "Register / Update Veterinarian & Clinic", "Save Professional Profile", "Active profile set successfully!"),
}
title_txt, sel_txt, reg_txt, btn_txt, ok_txt = TITLES.get(lang, TITLES["pt"])

st.title(title_txt)

vets = list_vets()
current_vet = st.session_state.get("vet_data", {})

if vets:
    st.subheader(sel_txt)
    vet_map = {f"{v['name']} ({v['license_number']}) — {v['clinic_name']}": v for v in vets}
    chosen_label = st.selectbox("Veterinário / Clínica", list(vet_map.keys()))
    if st.button("Activar Perfil Seleccionado"):
        chosen_vet = vet_map[chosen_label]
        st.session_state["vet_id"] = chosen_vet["id"]
        st.session_state["vet_name"] = chosen_vet["name"]
        st.session_state["vet_data"] = chosen_vet
        st.success(f"{ok_txt} ({chosen_vet['name']})")
    st.divider()

st.subheader(reg_txt)
with st.form("vet_clinic_form"):
    col1, col2 = st.columns(2)
    with col1:
        vet_name = st.text_input("Nome do Médico-Veterinário *", value=current_vet.get("name", ""))
        license_number = st.text_input("Cédula Profissional / Licença *", value=current_vet.get("license_number", ""))
    with col2:
        clinic_name = st.text_input("Nome da Clínica / Hospital *", value=current_vet.get("clinic_name", ""))
        clinic_contact = st.text_input("Telefone / Email da Clínica", value=current_vet.get("clinic_contact", ""))

    clinic_address = st.text_input("Morada / Endereço da Clínica / Hospital", value=current_vet.get("clinic_address", ""))

    submitted = st.form_submit_button(btn_txt, type="primary")
    if submitted:
        if not vet_name.strip() or not license_number.strip() or not clinic_name.strip():
            st.error("Preencha o Nome do Veterinário, Licença e Clínica/Hospital.")
        else:
            saved = upsert_vet(
                name=vet_name,
                license_number=license_number,
                clinic_name=clinic_name,
                clinic_address=clinic_address,
                clinic_contact=clinic_contact,
            )
            st.session_state["vet_id"] = saved["id"]
            st.session_state["vet_name"] = saved["name"]
            st.session_state["vet_data"] = saved
            st.success(ok_txt)

if "vet_data" in st.session_state and st.session_state["vet_data"]:
    st.info(
        f"**Perfil Activo:** {st.session_state['vet_data']['name']} | "
        f"Licença: {st.session_state['vet_data']['license_number']} | "
        f"{st.session_state['vet_data']['clinic_name']}"
    )
