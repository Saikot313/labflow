NEW_USER = {"username": "tech.rina", "password": "strong-pass-1", "role": "technician"}
RESULT = {"patient_code": "PT-1", "test_code": "HGB", "value": 14, "unit": "g/dL"}


def test_requests_without_token_are_rejected(anon):
    assert anon.get("/lab-results").status_code == 401
    assert anon.post("/queue/tokens", json={"counter": "LAB-1"}).status_code == 401


def test_garbage_token_is_rejected(anon):
    res = anon.get("/lab-results", headers={"Authorization": "Bearer nonsense"})
    assert res.status_code == 401


def test_login_and_me(client, anon):
    assert client.post("/auth/users", json=NEW_USER).status_code == 201
    res = anon.post(
        "/auth/login", json={"username": "tech.rina", "password": "strong-pass-1"}
    )
    assert res.status_code == 200
    body = res.json()
    assert body["user"]["role"] == "technician"

    me = anon.get(
        "/auth/me", headers={"Authorization": f"Bearer {body['access_token']}"}
    )
    assert me.json()["username"] == "tech.rina"


def test_wrong_password(client, anon):
    client.post("/auth/users", json=NEW_USER)
    res = anon.post("/auth/login", json={"username": "tech.rina", "password": "nope"})
    assert res.status_code == 401


def test_doctor_reads_but_cannot_write(as_role):
    doctor = as_role("doctor")
    assert doctor.get("/lab-results").status_code == 200
    assert doctor.get("/queue/tokens").status_code == 200
    assert doctor.post("/lab-results", json=RESULT).status_code == 403
    assert doctor.post("/queue/tokens", json={"counter": "LAB-1"}).status_code == 403


def test_technician_can_write(as_role):
    tech = as_role("technician")
    assert tech.post("/lab-results", json=RESULT).status_code == 201
    assert tech.post("/queue/tokens", json={"counter": "LAB-1"}).status_code == 201


def test_only_admin_creates_users(as_role):
    assert as_role("technician").post("/auth/users", json=NEW_USER).status_code == 403


def test_duplicate_username(client):
    assert client.post("/auth/users", json=NEW_USER).status_code == 201
    assert client.post("/auth/users", json=NEW_USER).status_code == 409


def test_short_password_rejected(client):
    res = client.post("/auth/users", json={**NEW_USER, "password": "short"})
    assert res.status_code == 422