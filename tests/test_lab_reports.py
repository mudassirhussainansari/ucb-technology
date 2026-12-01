"""Tests for the lab report and prescription CRUD endpoints."""

NEW_REPORT = {
    "patient_id": 1,
    "test_name": "HbA1c",
    "result_value": "5.9",
    "unit": "%",
    "reference_range": "4.0 - 5.6",
    "status": "abnormal",
}

NEW_PRESCRIPTION = {
    "patient_id": 1,
    "medicine": "Metformin",
    "dosage": "500 mg",
    "frequency": "Twice a day",
    "prescribed_by": "Dr. N. Rao",
}


def test_seed_loads_sample_data(seeded_client):
    reports = seeded_client.get("/lab-reports").json()
    assert len(reports) == 15
    prescriptions = seeded_client.get("/prescriptions").json()
    assert len(prescriptions) == 9


def test_create_lab_report_for_missing_patient(client):
    bad = {**NEW_REPORT, "patient_id": 99999}
    assert client.post("/lab-reports", json=bad).status_code == 404


def test_create_lab_report(seeded_client):
    response = seeded_client.post("/lab-reports", json=NEW_REPORT)
    assert response.status_code == 201
    assert response.json()["test_name"] == "HbA1c"
    assert response.json()["status"] == "abnormal"


def test_filter_lab_reports_by_status(seeded_client):
    abnormal = seeded_client.get(
        "/lab-reports", params={"status": "abnormal"}
    ).json()
    assert len(abnormal) == 9
    assert all(r["status"] == "abnormal" for r in abnormal)


def test_filter_lab_reports_by_patient(seeded_client):
    reports = seeded_client.get(
        "/lab-reports", params={"patient_id": 1}
    ).json()
    assert len(reports) == 3
    assert all(r["patient_id"] == 1 for r in reports)


def test_update_and_delete_lab_report(seeded_client):
    created = seeded_client.post("/lab-reports", json=NEW_REPORT).json()
    updated = seeded_client.put(
        f"/lab-reports/{created['id']}", json={"status": "normal"}
    ).json()
    assert updated["status"] == "normal"
    assert seeded_client.delete(f"/lab-reports/{created['id']}").status_code == 204


def test_create_prescription_for_missing_patient(client):
    bad = {**NEW_PRESCRIPTION, "patient_id": 99999}
    assert client.post("/prescriptions", json=bad).status_code == 404


def test_prescription_end_date_before_start_rejected(seeded_client):
    bad = {
        **NEW_PRESCRIPTION,
        "start_date": "2026-11-20",
        "end_date": "2026-11-10",
    }
    assert seeded_client.post("/prescriptions", json=bad).status_code == 422


def test_create_and_list_prescriptions(seeded_client):
    response = seeded_client.post("/prescriptions", json=NEW_PRESCRIPTION)
    assert response.status_code == 201
    by_patient = seeded_client.get(
        "/prescriptions", params={"patient_id": 1}
    ).json()
    assert len(by_patient) == 3  # 2 seeded + 1 just created
