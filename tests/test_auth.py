def test_register_new_user(client):
    response = client.post(
        "/auth/register", json={"email": "alice@example.com", "password": "password123"}
    )
    assert response.status_code == 201
    body = response.json()
    assert body["email"] == "alice@example.com"
    assert "id" in body


def test_register_duplicate_email_fails(client):
    client.post("/auth/register", json={"email": "bob@example.com", "password": "password123"})
    response = client.post(
        "/auth/register", json={"email": "bob@example.com", "password": "anotherpass"}
    )
    assert response.status_code == 400


def test_login_with_correct_credentials(client):
    client.post("/auth/register", json={"email": "carol@example.com", "password": "password123"})
    response = client.post(
        "/auth/login", data={"username": "carol@example.com", "password": "password123"}
    )
    assert response.status_code == 200
    assert "access_token" in response.json()


def test_login_with_wrong_password_fails(client):
    client.post("/auth/register", json={"email": "dave@example.com", "password": "password123"})
    response = client.post(
        "/auth/login", data={"username": "dave@example.com", "password": "wrongpass"}
    )
    assert response.status_code == 401


def test_protected_route_without_token_fails(client):
    response = client.get("/tasks/")
    assert response.status_code == 401
