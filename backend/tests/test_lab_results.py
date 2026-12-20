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


def test_first_result_has_no_delta(client):
    res = client.post("/lab-results", json=payload())
    assert res.json()["delta_percent"] is None


def test_small_change_keeps_flag(client):
    client.post("/lab-results", json=payload(value=14.0))
    res = client.post("/lab-results", json=payload(value=14.5))
    body = res.json()
    assert body["flag"] == "NORMAL"
    assert body["delta_percent"] == 3.6
    assert body["issues"] == []


def test_sudden_drop_inside_range_goes_to_review(client):
    client.post("/lab-results", json=payload(value=16.0))
    res = client.post("/lab-results", json=payload(value=12.5))
    body = res.json()
    assert body["flag"] == "REVIEW"
    assert body["delta_percent"] == -21.9
    assert "drop" in body["issues"][0]


def test_delta_is_per_patient(client):
    client.post("/lab-results", json=payload(patient_code="PT-1", value=16.0))
    res = client.post("/lab-results", json=payload(patient_code="PT-2", value=12.5))
    assert res.json()["flag"] == "NORMAL"
    assert res.json()["delta_percent"] is None


def test_trend_is_oldest_first(client):
    for v in (14.0, 15.0, 16.0):
        client.post("/lab-results", json=payload(value=v))
    client.post("/lab-results", json=payload(test_code="WBC", value=7.0, unit="10^3/uL"))

    res = client.get("/patients/PT-1001/trend", params={"test_code": "hgb"})
    assert res.status_code == 200
    assert [r["value"] for r in res.json()] == [14.0, 15.0, 16.0]

def test_tests_endpoint_exposes_limits(client):
    hgb = next(t for t in client.get("/tests").json() if t["code"] == "HGB")
    assert hgb["critical_low"] == 7.0
    assert hgb["delta_limit"] == 20.0