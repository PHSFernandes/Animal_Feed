from __future__ import annotations
import json
from typing import Any
from src.database import CustomDietTemplate, Owner, Patient, PatientDiet, SessionLocal, Vet


def upsert_vet(
    name: str,
    license_number: str = "",
    clinic_name: str = "",
    clinic_address: str = "",
    clinic_contact: str = "",
) -> dict[str, Any]:
    with SessionLocal() as db:
        vet = db.query(Vet).filter(Vet.name == name.strip()).first()
        if not vet:
            vet = Vet(
                name=name.strip(),
                license_number=license_number.strip(),
                clinic_name=clinic_name.strip(),
                clinic_address=clinic_address.strip(),
                clinic_contact=clinic_contact.strip(),
            )
            db.add(vet)
        else:
            vet.license_number = license_number.strip()
            vet.clinic_name = clinic_name.strip()
            vet.clinic_address = clinic_address.strip()
            vet.clinic_contact = clinic_contact.strip()
        db.commit()
        db.refresh(vet)
        return {
            "id": vet.id,
            "name": vet.name,
            "license_number": vet.license_number,
            "clinic_name": vet.clinic_name,
            "clinic_address": vet.clinic_address,
            "clinic_contact": vet.clinic_contact,
        }


def get_or_create_vet(name: str, license_number: str = "", clinic_name: str = "") -> int:
    data = upsert_vet(name=name, license_number=license_number, clinic_name=clinic_name)
    return data["id"]


def list_vets() -> list[dict[str, Any]]:
    with SessionLocal() as db:
        return [
            {
                "id": v.id,
                "name": v.name,
                "license_number": v.license_number or "",
                "clinic_name": v.clinic_name or "",
                "clinic_address": v.clinic_address or "",
                "clinic_contact": v.clinic_contact or "",
            }
            for v in db.query(Vet).order_by(Vet.name).all()
        ]


def save_owner_and_patient(
    vet_id: int,
    owner_name: str,
    owner_contact: str,
    patient_data: dict[str, Any],
) -> int:
    with SessionLocal() as db:
        owner = db.query(Owner).filter(Owner.vet_id == vet_id, Owner.name == owner_name.strip()).first()
        if not owner:
            owner = Owner(vet_id=vet_id, name=owner_name.strip(), contact=owner_contact)
            db.add(owner)
            db.flush()

        patient = Patient(
            owner_id=owner.id,
            name=patient_data["name"],
            species=patient_data["species"],
            breed=patient_data.get("breed", ""),
            neutered=patient_data.get("neutered", True),
            current_weight_kg=patient_data["current_weight_kg"],
            primary_condition=patient_data.get("primary_condition", ""),
        )
        db.add(patient)
        db.commit()
        db.refresh(patient)
        return patient.id


def list_patients_for_vet(vet_id: int) -> list[dict[str, Any]]:
    with SessionLocal() as db:
        rows = (
            db.query(Patient, Owner)
            .join(Owner, Patient.owner_id == Owner.id)
            .filter(Owner.vet_id == vet_id)
            .all()
        )
        return [
            {
                "id": p.id,
                "patient_name": p.name,
                "owner_name": o.name,
                "species": p.species,
                "breed": p.breed,
                "neutered": p.neutered,
                "weight_kg": p.current_weight_kg,
                "condition": p.primary_condition,
            }
            for p, o in rows
        ]


def save_patient_diet(
    patient_id: int,
    vet_id: int,
    title: str,
    country_db: str,
    target_kcal: float,
    items: list[dict[str, Any]],
    clinical_notes: str = "",
) -> int:
    with SessionLocal() as db:
        diet = PatientDiet(
            patient_id=patient_id,
            vet_id=vet_id,
            title=title,
            country_db=country_db,
            target_kcal=target_kcal,
            items_json=json.dumps(items, ensure_ascii=False),
            clinical_notes=clinical_notes,
        )
        db.add(diet)
        db.commit()
        db.refresh(diet)
        return diet.id


def list_patient_diets(patient_id: int) -> list[dict[str, Any]]:
    with SessionLocal() as db:
        diets = (
            db.query(PatientDiet)
            .filter(PatientDiet.patient_id == patient_id)
            .order_by(PatientDiet.created_at.desc())
            .all()
        )
        return [
            {
                "id": d.id,
                "title": d.title,
                "country_db": d.country_db,
                "target_kcal": d.target_kcal,
                "items": d.items,
                "created_at": d.created_at.strftime("%Y-%m-%d %H:%M"),
            }
            for d in diets
        ]


def save_custom_template(
    vet_id: int,
    template_name: str,
    species: str,
    condition_tag: str,
    country_db: str,
    reference_kcal: float,
    items: list[dict[str, Any]],
) -> int:
    with SessionLocal() as db:
        tpl = CustomDietTemplate(
            vet_id=vet_id,
            template_name=template_name,
            species=species,
            condition_tag=condition_tag,
            country_db=country_db,
            reference_kcal=reference_kcal,
            items_json=json.dumps(items, ensure_ascii=False),
        )
        db.add(tpl)
        db.commit()
        db.refresh(tpl)
        return tpl.id


def list_vet_templates(vet_id: int, species: str | None = None) -> list[dict[str, Any]]:
    with SessionLocal() as db:
        q = db.query(CustomDietTemplate).filter(CustomDietTemplate.vet_id == vet_id)
        if species:
            q = q.filter(CustomDietTemplate.species == species)
        return [
            {
                "id": tpl.id,
                "template_name": tpl.template_name,
                "species": tpl.species,
                "condition_tag": tpl.condition_tag,
                "country_db": tpl.country_db,
                "reference_kcal": tpl.reference_kcal,
                "items": tpl.items,
            }
            for tpl in q.order_by(CustomDietTemplate.template_name).all()
        ]
