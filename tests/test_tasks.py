def test_create_task(client, auth_headers):
    response = client.post(
        "/tasks/",
        json={"title": "Write README", "description": "Explain setup steps"},
        headers=auth_headers,
    )
    assert response.status_code == 201
    body = response.json()
    assert body["title"] == "Write README"
    assert body["status"] == "pending"


def test_list_tasks_is_scoped_to_owner(client, auth_headers):
    # Create tasks as user A
    client.post("/tasks/", json={"title": "Task 1"}, headers=auth_headers)
    client.post("/tasks/", json={"title": "Task 2"}, headers=auth_headers)

    # Register and log in as a second user
    client.post("/auth/register", json={"email": "other@example.com", "password": "password123"})
    login = client.post(
        "/auth/login", data={"username": "other@example.com", "password": "password123"}
    )
    other_headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    # User B should see zero tasks - not user A's
    response = client.get("/tasks/", headers=other_headers)
    assert response.status_code == 200
    assert response.json()["total"] == 0


def test_pagination(client, auth_headers):
    for i in range(15):
        client.post("/tasks/", json={"title": f"Task {i}"}, headers=auth_headers)

    response = client.get("/tasks/?page=1&page_size=10", headers=auth_headers)
    body = response.json()
    assert body["total"] == 15
    assert len(body["items"]) == 10

    response_page2 = client.get("/tasks/?page=2&page_size=10", headers=auth_headers)
    assert len(response_page2.json()["items"]) == 5


def test_filter_by_status(client, auth_headers):
    client.post("/tasks/", json={"title": "Done task", "status": "done"}, headers=auth_headers)
    client.post("/tasks/", json={"title": "Pending task"}, headers=auth_headers)

    response = client.get("/tasks/?status=done", headers=auth_headers)
    body = response.json()
    assert body["total"] == 1
    assert body["items"][0]["title"] == "Done task"


def test_update_task(client, auth_headers):
    create = client.post("/tasks/", json={"title": "Old title"}, headers=auth_headers)
    task_id = create.json()["id"]

    response = client.patch(
        f"/tasks/{task_id}", json={"title": "New title", "status": "in_progress"}, headers=auth_headers
    )
    assert response.status_code == 200
    assert response.json()["title"] == "New title"
    assert response.json()["status"] == "in_progress"


def test_delete_task(client, auth_headers):
    create = client.post("/tasks/", json={"title": "Temp task"}, headers=auth_headers)
    task_id = create.json()["id"]

    delete_response = client.delete(f"/tasks/{task_id}", headers=auth_headers)
    assert delete_response.status_code == 204

    get_response = client.get(f"/tasks/{task_id}", headers=auth_headers)
    assert get_response.status_code == 404


def test_get_nonexistent_task_returns_404(client, auth_headers):
    response = client.get("/tasks/9999", headers=auth_headers)
    assert response.status_code == 404
