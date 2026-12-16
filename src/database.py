from __future__ import annotations
from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any

from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Text, create_engine
from sqlalchemy.orm import declarative_base, relationship, sessionmaker
from sqlalchemy.pool import NullPool

DB_PATH = Path("/tmp/vet_nutrition.db")

engine = create_engine(
    f"sqlite:///{DB_PATH}",
    connect_args={"check_same_thread": False},
    poolclass=NullPool,
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()


class Vet(Base):
    __tablename__ = "vets"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(150), nullable=False)
    license_number = Column(String(50), nullable=True)
    clinic_name = Column(String(150), nullable=True)
    clinic_address = Column(String(250), nullable=True)
    clinic_contact = Column(String(150), nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    owners = relationship("Owner", back_populates="vet")
    templates = relationship("CustomDietTemplate", back_populates="vet")


class Owner(Base):
    __tablename__ = "owners"
    id = Column(Integer, primary_key=True, index=True)
    vet_id = Column(Integer, ForeignKey("vets.id"), nullable=False)
    name = Column(String(150), nullable=False)
    contact = Column(String(150), nullable=True)

    vet = relationship("Vet", back_populates="owners")
    patients = relationship("Patient", back_populates="owner")


class Patient(Base):
    __tablename__ = "patients"
    id = Column(Integer, primary_key=True, index=True)
    owner_id = Column(Integer, ForeignKey("owners.id"), nullable=False)
    name = Column(String(100), nullable=False)
    species = Column(String(10), nullable=False)
    breed = Column(String(100), nullable=True)
    neutered = Column(Boolean, default=True)
    current_weight_kg = Column(Float, nullable=False)
    primary_condition = Column(String(100), nullable=True)

    owner = relationship("Owner", back_populates="patients")
    diets = relationship("PatientDiet", back_populates="patient", order_by="desc(PatientDiet.created_at)")


class PatientDiet(Base):
    __tablename__ = "patient_diets"
    id = Column(Integer, primary_key=True, index=True)
    patient_id = Column(Integer, ForeignKey("patients.id"), nullable=False)
    vet_id = Column(Integer, ForeignKey("vets.id"), nullable=False)
    title = Column(String(150), nullable=False)
    country_db = Column(String(5), nullable=False)
    target_kcal = Column(Float, nullable=False)
    items_json = Column(Text, nullable=False)
    clinical_notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    patient = relationship("Patient", back_populates="diets")

    @property
    def items(self) -> list[dict[str, Any]]:
        return json.loads(self.items_json)


class CustomDietTemplate(Base):
    __tablename__ = "custom_diet_templates"
    id = Column(Integer, primary_key=True, index=True)
    vet_id = Column(Integer, ForeignKey("vets.id"), nullable=False)
    template_name = Column(String(150), nullable=False)
    species = Column(String(10), nullable=False)
    condition_tag = Column(String(100), nullable=True)
    country_db = Column(String(5), nullable=False)
    reference_kcal = Column(Float, nullable=False)
    items_json = Column(Text, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    vet = relationship("Vet", back_populates="templates")

    @property
    def items(self) -> list[dict[str, Any]]:
        return json.loads(self.items_json)


def init_db() -> None:
    Base.metadata.create_all(bind=engine)
