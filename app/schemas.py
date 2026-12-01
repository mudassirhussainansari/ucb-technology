"""Pydantic schemas — request validation and response shapes.

The API never trusts raw JSON: every create/update body is validated here
(so a bad age, an unknown blood group or a missing field gets a clear 422
error instead of a broken database row).
"""

from datetime import date

from pydantic import BaseModel, ConfigDict, Field, field_validator


# ---------------------------------------------------------------------------
# Patients
# ---------------------------------------------------------------------------
class PatientCreate(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    age: int = Field(..., ge=0, le=120)
    gender: str = Field(..., pattern="^(Male|Female|Other)$")
    blood_group: str = Field(
        ..., pattern="^(A\\+|A-|B\\+|B-|AB\\+|AB-|O\\+|O-)$"
    )
    phone: str = ""
    email: str = ""


class PatientUpdate(BaseModel):
    full_name: str | None = Field(None, min_length=2, max_length=120)
    age: int | None = Field(None, ge=0, le=120)
    gender: str | None = Field(None, pattern="^(Male|Female|Other)$")
    blood_group: str | None = Field(
        None, pattern="^(A\\+|A-|B\\+|B-|AB\\+|AB-|O\\+|O-)$"
    )
    phone: str | None = None
    email: str | None = None


class PatientOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    age: int
    gender: str
    blood_group: str
    phone: str
    email: str


# ---------------------------------------------------------------------------
# Lab reports
# ---------------------------------------------------------------------------
class LabReportCreate(BaseModel):
    patient_id: int
    test_name: str = Field(..., min_length=2, max_length=120)
    result_value: str = Field(..., min_length=1, max_length=50)
    unit: str = ""
    reference_range: str = ""
    status: str = Field("normal", pattern="^(normal|abnormal|critical)$")
    reported_at: date | None = None


class LabReportUpdate(BaseModel):
    test_name: str | None = Field(None, min_length=2, max_length=120)
    result_value: str | None = Field(None, min_length=1, max_length=50)
    unit: str | None = None
    reference_range: str | None = None
    status: str | None = Field(None, pattern="^(normal|abnormal|critical)$")
    reported_at: date | None = None


class LabReportOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    patient_id: int
    test_name: str
    result_value: str
    unit: str
    reference_range: str
    status: str
    reported_at: date


# ---------------------------------------------------------------------------
# Prescriptions
# ---------------------------------------------------------------------------
class PrescriptionCreate(BaseModel):
    patient_id: int
    medicine: str = Field(..., min_length=2, max_length=120)
    dosage: str = Field(..., min_length=1, max_length=50)
    frequency: str = Field(..., min_length=1, max_length=80)
    prescribed_by: str = ""
    start_date: date | None = None
    end_date: date | None = None
    notes: str = ""

    @field_validator("end_date")
    @classmethod
    def end_after_start(cls, v, info):
        start = info.data.get("start_date")
        if v is not None and start is not None and v < start:
            raise ValueError("end_date must be on or after start_date")
        return v


class PrescriptionUpdate(BaseModel):
    medicine: str | None = Field(None, min_length=2, max_length=120)
    dosage: str | None = Field(None, min_length=1, max_length=50)
    frequency: str | None = Field(None, min_length=1, max_length=80)
    prescribed_by: str | None = None
    start_date: date | None = None
    end_date: date | None = None
    notes: str | None = None


class PrescriptionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    patient_id: int
    medicine: str
    dosage: str
    frequency: str
    prescribed_by: str
    start_date: date
    end_date: date | None
    notes: str


# ---------------------------------------------------------------------------
# RAG — "Ask your records"
# ---------------------------------------------------------------------------
class AskRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=500)
    top_k: int = Field(5, ge=1, le=10)


class AskSource(BaseModel):
    """One retrieved chunk, cited so the answer can be checked."""

    record_type: str  # "patient" | "lab_report" | "prescription"
    record_id: int
    text: str
    score: float


class AskResponse(BaseModel):
    question: str
    answer: str
    # "llm" = answered by the configured LLM; "extractive" = built from the
    # retrieved chunks only, no LLM was called (no API key configured).
    mode: str
    sources: list[AskSource]
