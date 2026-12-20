def serve(client, counter="LAB-1"):
    token = client.post("/queue/tokens", json={"counter": counter}).json()
    client.post(f"/queue/tokens/{token['id']}/call")
    client.post(f"/queue/tokens/{token['id']}/complete")


def estimate(client, counter="LAB-1"):
    return client.get("/queue/estimate", params={"counter": counter}).json()


def test_no_history_means_no_estimate(client):
    body = estimate(client)
    assert body["sample_size"] == 0
    assert body["estimated_wait_seconds"] is None


def test_needs_three_served_tokens(client):
    serve(client)
    serve(client)
    body = estimate(client)
    assert body["sample_size"] == 2
    assert body["estimated_wait_seconds"] is None


def test_estimate_grows_with_queue_length(client):
    for _ in range(3):
        serve(client)
    client.post("/queue/tokens", json={"counter": "LAB-1"})
    short = estimate(client)
    for _ in range(3):
        client.post("/queue/tokens", json={"counter": "LAB-1"})
    longer = estimate(client)

    assert short["waiting"] == 1
    assert longer["waiting"] == 4
    assert longer["estimated_wait_seconds"] > short["estimated_wait_seconds"]