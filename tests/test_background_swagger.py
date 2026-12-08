from fastapi.testclient import TestClient

from app.services.background import notification_logs


def test_background_tasks_on_register_task_assign_and_comment(client: TestClient):
    res_reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "bguser@example.com",
            "full_name": "Background User",
            "password": "Password123!",
        },
    )
    assert res_reg.status_code == 201
    user_id = res_reg.json()["id"]

    welcome_events = [
        item for item in notification_logs if item["event"] == "welcome_email"
    ]
    assert len(welcome_events) == 1
    assert welcome_events[0]["email"] == "bguser@example.com"

    token = client.post(
        "/api/v1/auth/login",
        json={"email": "bguser@example.com", "password": "Password123!"},
    ).json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    res_task = client.post(
        "/api/v1/tasks",
        headers=headers,
        json={"title": "Background Assigned Task", "assignee_id": user_id},
    )
    assert res_task.status_code == 201
    task_id = res_task.json()["id"]

    assign_events = [
        item for item in notification_logs if item["event"] == "task_assigned"
    ]
    assert len(assign_events) == 1
    assert assign_events[0]["task_id"] == task_id
    assert assign_events[0]["assignee_id"] == user_id

    res_comment = client.post(
        f"/api/v1/tasks/{task_id}/comments",
        headers=headers,
        json={"content": "Ping in background"},
    )
    assert res_comment.status_code == 201
    comment_id = res_comment.json()["id"]

    comment_events = [
        item for item in notification_logs if item["event"] == "comment_added"
    ]
    assert len(comment_events) == 1
    assert comment_events[0]["comment_id"] == comment_id
    assert comment_events[0]["task_id"] == task_id


def test_swagger_openapi_and_health_endpoints(client: TestClient):
    res_health = client.get("/healthy")
    assert res_health.status_code == 200
    assert res_health.json()["status"] == "Healthy"

    res_docs = client.get("/docs")
    assert res_docs.status_code == 200

    res_redoc = client.get("/redoc")
    assert res_redoc.status_code == 200

    res_openapi = client.get("/openapi.json")
    assert res_openapi.status_code == 200
    schema = res_openapi.json()
    tag_names = [tag["name"] for tag in schema["tags"]]
    for expected in (
        "system",
        "auth",
        "users",
        "workspaces",
        "projects",
        "labels",
        "tasks",
        "comments",
    ):
        assert expected in tag_names
    assert "HTTPBearer" in schema["components"]["securitySchemes"]
