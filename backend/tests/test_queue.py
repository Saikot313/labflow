def payload(**changes):
    data = {
        "patient_code": "PT-1001",
        "test_code": "HGB",
        "value": 14.0,
        "unit": "g/dL",
    }
    data.update(changes)
    return data


def test_create_normal_result(client):
    res = client.post("/lab-results", json=payload())
    assert res.status_code == 201
    body = res.json()
    assert body["flag"] == "NORMAL"
    assert body["issues"] == []


def test_test_code_is_cleaned_up(client):
    res = client.post("/lab-results", json=payload(test_code=" hgb "))
    assert res.status_code == 201
    assert res.json()["test_code"] == "HGB"


def test_critical_value_is_flagged(client):
    res = client.post("/lab-results", json=payload(value=6.5))
    assert res.json()["flag"] == "CRITICAL"


def test_wrong_unit_needs_review(client):
    res = client.post("/lab-results", json=payload(test_code="GLU", value=110, unit="mmol/L"))
    assert res.json()["flag"] == "REVIEW"


def test_negative_value_is_rejected(client):
    res = client.post("/lab-results", json=payload(value=-5))
    assert res.status_code == 422


def test_patient_code_with_spaces_is_rejected(client):
    res = client.post("/lab-results", json=payload(patient_code="PT 1001"))
    assert res.status_code == 422


def test_filter_by_flag(client):
    client.post("/lab-results", json=payload(value=14.0))
    client.post("/lab-results", json=payload(value=18.5))
    client.post("/lab-results", json=payload(value=6.0))

    res = client.get("/lab-results", params={"flag": "high"})
    assert res.status_code == 200
    assert [r["flag"] for r in res.json()] == ["HIGH"]


def test_filter_by_patient(client):
    client.post("/lab-results", json=payload(patient_code="PT-1"))
    client.post("/lab-results", json=payload(patient_code="PT-2"))
    client.post("/lab-results", json=payload(patient_code="PT-2"))

    res = client.get("/lab-results", params={"patient_code": "PT-2"})
    assert len(res.json()) == 2


def test_missing_result_returns_404(client):
    assert client.get("/lab-results/999").status_code == 404


def test_tests_endpoint_lists_reference_ranges(client):
    res = client.get("/tests")
    codes = {t["code"] for t in res.json()}
    assert {"HGB", "WBC", "PLT", "GLU", "CREA"} <= codes