"""CRUD helpers — the only place that talks to the database for the routers.

Routers handle HTTP; these functions handle the database. Keeping them apart
makes the code easy to test (tests call these through the API).
"""

from sqlalchemy.orm import Session

from app import models


# ---------------------------------------------------------------------------
# Patients
# ---------------------------------------------------------------------------
def list_patients(db: Session, search: str | None, skip: int, limit: int):
    query = db.query(models.Patient)
    if search:
        query = query.filter(models.Patient.full_name.ilike(f"%{search}%"))
    return query.order_by(models.Patient.id).offset(skip).limit(limit).all()


def get_patient(db: Session, patient_id: int):
    return db.query(models.Patient).filter(models.Patient.id == patient_id).first()


def create_patient(db: Session, data: dict):
    patient = models.Patient(**data)
    db.add(patient)
    db.commit()
    db.refresh(patient)
    return patient


def update_patient(db: Session, patient: models.Patient, data: dict):
    for key, value in data.items():
        setattr(patient, key, value)
    db.commit()
    db.refresh(patient)
    return patient


def delete_patient(db: Session, patient: models.Patient) -> None:
    db.delete(patient)
    db.commit()


# ---------------------------------------------------------------------------
# Lab reports
# ---------------------------------------------------------------------------
def list_lab_reports(
    db: Session, patient_id: int | None, status: str | None, skip: int, limit: int
):
    query = db.query(models.LabReport)
    if patient_id is not None:
        query = query.filter(models.LabReport.patient_id == patient_id)
    if status is not None:
        query = query.filter(models.LabReport.status == status)
    return query.order_by(models.LabReport.id).offset(skip).limit(limit).all()


def get_lab_report(db: Session, report_id: int):
    return (
        db.query(models.LabReport).filter(models.LabReport.id == report_id).first()
    )


def create_lab_report(db: Session, data: dict):
    report = models.LabReport(**data)
    db.add(report)
    db.commit()
    db.refresh(report)
    return report


def update_lab_report(db: Session, report: models.LabReport, data: dict):
    for key, value in data.items():
        setattr(report, key, value)
    db.commit()
    db.refresh(report)
    return report


def delete_lab_report(db: Session, report: models.LabReport) -> None:
    db.delete(report)
    db.commit()


# ---------------------------------------------------------------------------
# Prescriptions
# ---------------------------------------------------------------------------
def list_prescriptions(
    db: Session, patient_id: int | None, skip: int, limit: int
):
    query = db.query(models.Prescription)
    if patient_id is not None:
        query = query.filter(models.Prescription.patient_id == patient_id)
    return query.order_by(models.Prescription.id).offset(skip).limit(limit).all()


def get_prescription(db: Session, prescription_id: int):
    return (
        db.query(models.Prescription)
        .filter(models.Prescription.id == prescription_id)
        .first()
    )


def create_prescription(db: Session, data: dict):
    prescription = models.Prescription(**data)
    db.add(prescription)
    db.commit()
    db.refresh(prescription)
    return prescription


def update_prescription(db: Session, prescription: models.Prescription, data: dict):
    for key, value in data.items():
        setattr(prescription, key, value)
    db.commit()
    db.refresh(prescription)
    return prescription


def delete_prescription(db: Session, prescription: models.Prescription) -> None:
    db.delete(prescription)
    db.commit()
