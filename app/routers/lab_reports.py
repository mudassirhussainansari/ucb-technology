"""Lab report endpoints: create, read, update, delete, filter by patient/status."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app import crud, schemas
from app.database import get_db

router = APIRouter(prefix="/lab-reports", tags=["lab-reports"])


@router.get("", response_model=list[schemas.LabReportOut])
def list_lab_reports(
    patient_id: int | None = Query(None),
    status: str | None = Query(None, pattern="^(normal|abnormal|critical)$"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
):
    return crud.list_lab_reports(db, patient_id, status, skip, limit)


@router.get("/{report_id}", response_model=schemas.LabReportOut)
def get_lab_report(report_id: int, db: Session = Depends(get_db)):
    report = crud.get_lab_report(db, report_id)
    if report is None:
        raise HTTPException(status_code=404, detail="Lab report not found")
    return report


@router.post("", response_model=schemas.LabReportOut, status_code=201)
def create_lab_report(payload: schemas.LabReportCreate, db: Session = Depends(get_db)):
    if crud.get_patient(db, payload.patient_id) is None:
        raise HTTPException(status_code=404, detail="Patient not found")
    data = payload.model_dump()
    if data.get("reported_at") is None:
        data.pop("reported_at")
    return crud.create_lab_report(db, data)


@router.put("/{report_id}", response_model=schemas.LabReportOut)
def update_lab_report(
    report_id: int, payload: schemas.LabReportUpdate, db: Session = Depends(get_db)
):
    report = crud.get_lab_report(db, report_id)
    if report is None:
        raise HTTPException(status_code=404, detail="Lab report not found")
    changes = payload.model_dump(exclude_unset=True)
    return crud.update_lab_report(db, report, changes)


@router.delete("/{report_id}", status_code=204)
def delete_lab_report(report_id: int, db: Session = Depends(get_db)):
    report = crud.get_lab_report(db, report_id)
    if report is None:
        raise HTTPException(status_code=404, detail="Lab report not found")
    crud.delete_lab_report(db, report)
    return None
