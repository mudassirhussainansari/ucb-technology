"""Prescription endpoints: create, read, update, delete, filter by patient."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app import crud, schemas
from app.database import get_db

router = APIRouter(prefix="/prescriptions", tags=["prescriptions"])


@router.get("", response_model=list[schemas.PrescriptionOut])
def list_prescriptions(
    patient_id: int | None = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
):
    return crud.list_prescriptions(db, patient_id, skip, limit)


@router.get("/{prescription_id}", response_model=schemas.PrescriptionOut)
def get_prescription(prescription_id: int, db: Session = Depends(get_db)):
    rx = crud.get_prescription(db, prescription_id)
    if rx is None:
        raise HTTPException(status_code=404, detail="Prescription not found")
    return rx


@router.post("", response_model=schemas.PrescriptionOut, status_code=201)
def create_prescription(
    payload: schemas.PrescriptionCreate, db: Session = Depends(get_db)
):
    if crud.get_patient(db, payload.patient_id) is None:
        raise HTTPException(status_code=404, detail="Patient not found")
    data = payload.model_dump()
    if data.get("start_date") is None:
        data.pop("start_date")
    return crud.create_prescription(db, data)


@router.put("/{prescription_id}", response_model=schemas.PrescriptionOut)
def update_prescription(
    prescription_id: int,
    payload: schemas.PrescriptionUpdate,
    db: Session = Depends(get_db),
):
    rx = crud.get_prescription(db, prescription_id)
    if rx is None:
        raise HTTPException(status_code=404, detail="Prescription not found")
    changes = payload.model_dump(exclude_unset=True)
    return crud.update_prescription(db, rx, changes)


@router.delete("/{prescription_id}", status_code=204)
def delete_prescription(prescription_id: int, db: Session = Depends(get_db)):
    rx = crud.get_prescription(db, prescription_id)
    if rx is None:
        raise HTTPException(status_code=404, detail="Prescription not found")
    crud.delete_prescription(db, rx)
    return None
