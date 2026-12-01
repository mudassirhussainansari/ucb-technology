"""Tests for the patient CRUD endpoints."""

NEW_PATIENT = {
    "full_name": "Test Kumar",
    "age": 30,
    "gender": "Male",
    "blood_group": "A+",
    "phone": "+91 90000 00999",
    "email": "test.kumar@example.com",
}


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_create_patient(client):
    response = client.post("/patients", json=NEW_PATIENT)
    assert response.status_code == 201
    body = response.json()
    assert body["id"] > 0
    assert body["full_name"] == "Test Kumar"
    assert body["blood_group"] == "A+"


def test_create_patient_rejects_bad_age(client):
    bad = {**NEW_PATIENT, "age": 200}
    assert client.post("/patients", json=bad).status_code == 422


def test_create_patient_rejects_bad_blood_group(client):
    bad = {**NEW_PATIENT, "blood_group": "X"}
    assert client.post("/patients", json=bad).status_code == 422


def test_get_patient_404(client):
    assert client.get("/patients/99999").status_code == 404


def test_list_and_search_patients(seeded_client):
    all_patients = seeded_client.get("/patients").json()
    assert len(all_patients) == 6

    found = seeded_client.get("/patients", params={"search": "Meera"}).json()
    assert len(found) == 1
    assert found[0]["full_name"] == "Meera Patel"


def test_update_patient(client):
    created = client.post("/patients", json=NEW_PATIENT).json()
    updated = client.put(
        f"/patients/{created['id']}", json={"age": 31}
    ).json()
    assert updated["age"] == 31
    assert updated["full_name"] == "Test Kumar"


def test_delete_patient(client):
    created = client.post("/patients", json=NEW_PATIENT).json()
    assert client.delete(f"/patients/{created['id']}").status_code == 204
    assert client.get(f"/patients/{created['id']}").status_code == 404
