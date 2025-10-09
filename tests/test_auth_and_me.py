def test_register_login_me_flow(client):
    # register
    r = client.post("/auth/register", params={"username": "u1", "password": "p1"})
    assert r.status_code == 200

    # login
    r = client.post("/auth/login", data={"username": "u1", "password": "p1"})
    assert r.status_code == 200
    token = r.json()["access_token"]

    # me
    r = client.get("/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    body = r.json()
    assert body["username"] == "u1"
    assert body["is_admin"] is False