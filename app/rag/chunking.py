"""Chunking — turn database rows into short searchable text chunks.

RAG works on text, not database rows. Each patient, lab report and
prescription becomes one plain-English chunk, for example:

    "Lab report for Aarav Sharma (age 34, blood group O+): HbA1c is 6.8 %
     (reference range 4.0 - 5.6), status abnormal, reported on 2026-11-20."

Long text is split into overlapping word windows so no fact is cut in half
at a chunk boundary. Every chunk carries metadata (record type + id) so the
answer can cite exactly which record it came from.
"""

from app import models

# Words per chunk, and how many words two neighbouring chunks share.
CHUNK_WORDS = 120
CHUNK_OVERLAP = 20


def _split_words(text: str, words: int = CHUNK_WORDS, overlap: int = CHUNK_OVERLAP):
    """Split text into overlapping word windows."""
    tokens = text.split()
    if len(tokens) <= words:
        return [text]
    chunks, start = [], 0
    while start < len(tokens):
        chunks.append(" ".join(tokens[start : start + words]))
        if start + words >= len(tokens):
            break
        start += words - overlap
    return chunks


def patient_to_text(patient: models.Patient) -> str:
    return (
        f"Patient {patient.full_name}, age {patient.age}, gender {patient.gender}, "
        f"blood group {patient.blood_group}. "
        f"Contact phone {patient.phone}, email {patient.email}."
    )


def lab_report_to_text(report: models.LabReport, patient_name: str) -> str:
    return (
        f"Lab report for {patient_name}: {report.test_name} is "
        f"{report.result_value} {report.unit} "
        f"(reference range {report.reference_range or 'not given'}), "
        f"status {report.status}, reported on {report.reported_at}."
    )


def prescription_to_text(rx: models.Prescription, patient_name: str) -> str:
    end = rx.end_date.isoformat() if rx.end_date else "ongoing"
    return (
        f"Prescription for {patient_name}: {rx.medicine} {rx.dosage}, "
        f"{rx.frequency}, prescribed by {rx.prescribed_by}, "
        f"from {rx.start_date} to {end}. Notes: {rx.notes}"
    )


def build_chunks(db) -> list[dict]:
    """Read every row from the database and return a list of chunks.

    Each chunk: {"id": "lab_report:3", "text": "...", "metadata": {...}}.
    """
    chunks: list[dict] = []

    patients = db.query(models.Patient).all()
    names = {p.id: p.full_name for p in patients}

    for patient in patients:
        for i, piece in enumerate(_split_words(patient_to_text(patient))):
            chunks.append(
                {
                    "id": f"patient:{patient.id}:{i}",
                    "text": piece,
                    "metadata": {
                        "record_type": "patient",
                        "record_id": patient.id,
                        "patient_name": patient.full_name,
                    },
                }
            )

    for report in db.query(models.LabReport).all():
        text = lab_report_to_text(report, names.get(report.patient_id, "unknown"))
        for i, piece in enumerate(_split_words(text)):
            chunks.append(
                {
                    "id": f"lab_report:{report.id}:{i}",
                    "text": piece,
                    "metadata": {
                        "record_type": "lab_report",
                        "record_id": report.id,
                        "patient_name": names.get(report.patient_id, "unknown"),
                    },
                }
            )

    for rx in db.query(models.Prescription).all():
        text = prescription_to_text(rx, names.get(rx.patient_id, "unknown"))
        for i, piece in enumerate(_split_words(text)):
            chunks.append(
                {
                    "id": f"prescription:{rx.id}:{i}",
                    "text": piece,
                    "metadata": {
                        "record_type": "prescription",
                        "record_id": rx.id,
                        "patient_name": names.get(rx.patient_id, "unknown"),
                    },
                }
            )

    return chunks
