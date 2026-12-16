from __future__ import annotations
from datetime import date
import pandas as pd
import streamlit as st
from src.i18n import COUNTRY_CONFIG, t
from src.loaders import load_country_foods, load_reference_table
from src.nutrition_calc import (
    calculate_recipe_nutrients,
    nutrients_dry_matter,
    nutrients_per_1000_kcal,
)
from src.pdf_report import generate_prescription_pdf

lang = st.session_state.get("lang", "pt")
country_code = st.session_state.get("selected_country", "PT")
patient = st.session_state.get("patient", {"species": "dog", "mer": 600.0})
vet_data = st.session_state.get(
    "vet_data",
    {"name": "MVD Não Registado", "license_number": "-", "clinic_name": "Clínica Veterinária"},
)

st.title("5. " + t("results_title", lang))

recipe = st.session_state.get("current_recipe", [])
if not recipe:
    st.warning("Nenhuma dieta formulada na sessão actual. Vá à página de Formulação.")
    st.stop()

foods_df = load_country_foods(country_code)
recipe_df = pd.DataFrame(recipe)

use_mod_atwater = st.checkbox("Usar factores de Atwater modificados (3.5 - 8.5 - 3.5 kcal/g)", value=True)
cooked_weight = st.number_input("Peso final após preparação (g) — opcional (0 = usar peso cru)", min_value=0.0, value=0.0, step=10.0)

totals, missing_report = calculate_recipe_nutrients(
    recipe_items=recipe_df,
    foods=foods_df,
    final_cooked_weight_g=cooked_weight if cooked_weight > 0 else None,
    use_modified_atwater=use_mod_atwater,
)

per_1000 = nutrients_per_1000_kcal(totals)
dm = nutrients_dry_matter(totals)

c1, c2, c3 = st.columns(3)
c1.metric("Energia Total (kcal)", f"{totals['energy_kcal']:.1f}", delta=f"Alvo MER: {patient.get('mer', 0):.0f}")
c2.metric("Peso Final (g)", f"{totals['total_weight_g']:.1f}")
c3.metric("Matéria Seca (g)", f"{dm['dry_matter_g']:.1f}")

st.subheader(f"Comparação com Norma ({COUNTRY_CONFIG[country_code]['guideline']})")
ref_df = load_reference_table(country_code, patient.get("species", "dog"))

comp_rows = []
for _, r in ref_df.iterrows():
    nutr = r["nutrient"]
    val = per_1000.get(f"{nutr}_per_1000kcal", 0.0)
    min_req = r["min_per_1000kcal"]
    status = "OK" if val >= min_req else "DÉFICE"
    comp_rows.append(
        {
            "Nutriente": nutr,
            "Unidade": r["unit"],
            "Dieta (/1000 kcal)": round(val, 2),
            "Mínimo Norma": min_req,
            "Estado": status,
        }
    )

st.dataframe(pd.DataFrame(comp_rows), use_container_width=True)

if missing_report:
    st.warning("Ingredientes com valores em falta (NaN) nas tabelas de origem:")
    for nutr, foods_missing in missing_report.items():
        if nutr in {"taurine_mg", "calcium_mg", "phosphorus_mg", "protein_g", "fat_g"}:
            st.write(f"- **{nutr}**: {', '.join(foods_missing)}")

st.divider()
st.subheader("Emissão de Prescrição Clínica (PDF)")

col_d, col_n = st.columns([1, 3])
with col_d:
    prescription_date = st.date_input("Data da Prescrição", value=date.today())
with col_n:
    clinical_notes = st.text_area(
        "Instruções de Preparação / Posologia (deixe em branco para usar o texto padrão no idioma seleccionado)",
        height=90,
    )

pdf_bytes = generate_prescription_pdf(
    lang=lang,
    vet_data=vet_data,
    patient_data=patient,
    recipe_items=recipe,
    total_kcal=float(totals["energy_kcal"]),
    total_weight_g=float(totals["total_weight_g"]),
    clinical_notes=clinical_notes,
    issue_date=prescription_date.strftime("%Y-%m-%d"),
)

patient_slug = str(patient.get("name", "paciente")).replace(" ", "_")
st.download_button(
    label=f"Descarregar Prescrição PDF ({lang.upper()})",
    data=pdf_bytes,
    file_name=f"Prescricao_{patient_slug}_{prescription_date.strftime('%Y%m%d')}.pdf",
    mime="application/pdf",
    type="primary",
)
