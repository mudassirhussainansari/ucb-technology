"""Synthetic seed data — clearly fake patients, lab values and prescriptions.

This data exists only so the API and the RAG demo work out of the box.
It is NOT real patient information: names, phone numbers and emails are
invented, and lab values are illustrative only.
"""

from datetime import date

PATIENTS = [
    {
        "full_name": "Aarav Sharma",
        "age": 34,
        "gender": "Male",
        "blood_group": "O+",
        "phone": "+91 90000 00001",
        "email": "aarav.sharma@example.com",
    },
    {
        "full_name": "Meera Patel",
        "age": 41,
        "gender": "Female",
        "blood_group": "A+",
        "phone": "+91 90000 00002",
        "email": "meera.patel@example.com",
    },
    {
        "full_name": "Rohan Verma",
        "age": 28,
        "gender": "Male",
        "blood_group": "B+",
        "phone": "+91 90000 00003",
        "email": "rohan.verma@example.com",
    },
    {
        "full_name": "Ananya Iyer",
        "age": 52,
        "gender": "Female",
        "blood_group": "AB-",
        "phone": "+91 90000 00004",
        "email": "ananya.iyer@example.com",
    },
    {
        "full_name": "Kabir Singh",
        "age": 47,
        "gender": "Male",
        "blood_group": "O-",
        "phone": "+91 90000 00005",
        "email": "kabir.singh@example.com",
    },
    {
        "full_name": "Sana Khan",
        "age": 23,
        "gender": "Female",
        "blood_group": "B-",
        "phone": "+91 90000 00006",
        "email": "sana.khan@example.com",
    },
]

# Each entry: (patient index in PATIENTS, test, value, unit, range, status, date)
LAB_REPORTS = [
    (0, "HbA1c", "6.8", "%", "4.0 - 5.6", "abnormal", date(2026, 11, 20)),
    (0, "Fasting Blood Sugar", "142", "mg/dL", "70 - 99", "abnormal", date(2026, 11, 20)),
    (0, "Total Cholesterol", "210", "mg/dL", "125 - 200", "abnormal", date(2026, 11, 20)),
    (1, "Haemoglobin", "11.2", "g/dL", "12.0 - 15.5", "abnormal", date(2026, 11, 18)),
    (1, "Vitamin D", "18", "ng/mL", "30 - 100", "abnormal", date(2026, 11, 18)),
    (1, "Thyroid TSH", "2.4", "mIU/L", "0.4 - 4.0", "normal", date(2026, 11, 18)),
    (2, "Complete Blood Count", "Normal", "", "", "normal", date(2026, 11, 15)),
    (2, "Creatinine", "0.9", "mg/dL", "0.7 - 1.3", "normal", date(2026, 11, 15)),
    (3, "HbA1c", "5.4", "%", "4.0 - 5.6", "normal", date(2026, 11, 12)),
    (3, "Blood Pressure", "150/95", "mmHg", "90/60 - 120/80", "abnormal", date(2026, 11, 12)),
    (3, "LDL Cholesterol", "145", "mg/dL", "0 - 100", "abnormal", date(2026, 11, 12)),
    (4, "Liver Function Test", "Normal", "", "", "normal", date(2026, 11, 10)),
    (4, "Uric Acid", "8.1", "mg/dL", "3.4 - 7.0", "abnormal", date(2026, 11, 10)),
    (5, "Haemoglobin", "12.8", "g/dL", "12.0 - 15.5", "normal", date(2026, 11, 8)),
    (5, "Iron Studies", "Low ferritin", "", "", "abnormal", date(2026, 11, 8)),
]

# Each entry: (patient index, medicine, dosage, frequency, doctor, start, end, notes)
PRESCRIPTIONS = [
    (0, "Metformin", "500 mg", "Twice a day after meals", "Dr. N. Rao", date(2026, 11, 21), date(2027, 2, 21), "For blood sugar control. Recheck HbA1c in 3 months."),
    (0, "Atorvastatin", "10 mg", "Once a day at night", "Dr. N. Rao", date(2026, 11, 21), date(2027, 2, 21), "For cholesterol."),
    (1, "Iron tablets", "100 mg", "Once a day", "Dr. S. Menon", date(2026, 11, 19), date(2027, 1, 19), "Take with vitamin C. Avoid tea within 1 hour."),
    (1, "Vitamin D3", "60000 IU", "Once a week", "Dr. S. Menon", date(2026, 11, 19), date(2027, 1, 19), "Weekly dose for 8 weeks."),
    (2, "Paracetamol", "650 mg", "As needed, max 3 per day", "Dr. A. Gupta", date(2026, 11, 16), date(2026, 11, 23), "For fever. Drink plenty of fluids."),
    (3, "Amlodipine", "5 mg", "Once a day in the morning", "Dr. R. Das", date(2026, 11, 13), date(2027, 5, 13), "For blood pressure. Check BP weekly."),
    (3, "Atorvastatin", "20 mg", "Once a day at night", "Dr. R. Das", date(2026, 11, 13), date(2027, 5, 13), "For LDL cholesterol."),
    (4, "Allopurinol", "100 mg", "Once a day", "Dr. K. Jain", date(2026, 11, 11), date(2027, 2, 11), "For uric acid. Drink 2-3 litres of water daily."),
    (5, "Iron tablets", "100 mg", "Once a day", "Dr. S. Menon", date(2026, 11, 9), date(2026, 12, 9), "For low ferritin."),
]


def load_seed(db) -> dict:
    """Insert the synthetic data. Safe to run twice — it skips if data exists."""
    from app import models

    if db.query(models.Patient).count() > 0:
        return {"patients": 0, "lab_reports": 0, "prescriptions": 0, "skipped": True}

    patients = []
    for row in PATIENTS:
        patient = models.Patient(**row)
        db.add(patient)
        patients.append(patient)
    db.commit()
    for patient in patients:
        db.refresh(patient)

    lab_count = 0
    for idx, test, value, unit, ref, status, reported in LAB_REPORTS:
        db.add(
            models.LabReport(
                patient_id=patients[idx].id,
                test_name=test,
                result_value=value,
                unit=unit,
                reference_range=ref,
                status=status,
                reported_at=reported,
            )
        )
        lab_count += 1

    rx_count = 0
    for idx, med, dose, freq, doctor, start, end, notes in PRESCRIPTIONS:
        db.add(
            models.Prescription(
                patient_id=patients[idx].id,
                medicine=med,
                dosage=dose,
                frequency=freq,
                prescribed_by=doctor,
                start_date=start,
                end_date=end,
                notes=notes,
            )
        )
        rx_count += 1

    db.commit()
    return {
        "patients": len(patients),
        "lab_reports": lab_count,
        "prescriptions": rx_count,
        "skipped": False,
    }
