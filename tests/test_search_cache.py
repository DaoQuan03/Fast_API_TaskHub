from datetime import datetime, timedelta, timezone
from fastapi.testclient import TestClient

from app.core.cache import SimpleTTLCache, cache


def test_simple_ttl_cache_operations():
    local_cache = SimpleTTLCache()
    local_cache.set("tasks:list:1", {"total": 1}, ttl_seconds=60)
    assert local_cache.get("tasks:list:1") == {"total": 1}

    local_cache.delete_prefix("tasks:")
    assert local_cache.get("tasks:list:1") is None

    local_cache.set("expired:key", "old", ttl_seconds=-1)
    assert local_cache.get("expired:key") is None


def test_task_search_filter_sort_and_pagination(
    client: TestClient,
    auth_headers: dict[str, str],
):
    ws_id = client.post(
        "/api/v1/workspaces",
        headers=auth_headers,
        json={"name": "Search Workspace"},
    ).json()["id"]
    proj_id = client.post(
        f"/api/v1/workspaces/{ws_id}/projects",
        headers=auth_headers,
        json={"name": "Alpha Project", "description": "Backend API"},
    ).json()["id"]
    label_id = client.post(
        f"/api/v1/projects/{proj_id}/labels",
        headers=auth_headers,
        json={"name": "Backend", "color": "#2563EB"},
    ).json()["id"]

    due_soon = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()
    due_later = (datetime.now(timezone.utc) + timedelta(days=5)).isoformat()

    t1 = client.post(
        "/api/v1/tasks",
        headers=auth_headers,
        json={
            "title": "Build FastAPI login",
            "description": "Implement JWT auth",
            "priority": "HIGH",
            "project_id": proj_id,
            "due_date": due_soon,
        },
    ).json()
    t2 = client.post(
        "/api/v1/tasks",
        headers=auth_headers,
        json={
            "title": "Write Docker setup",
            "description": "Containerize database",
            "priority": "LOW",
            "project_id": proj_id,
            "due_date": due_later,
        },
    ).json()
    t3 = client.post(
        "/api/v1/tasks",
        headers=auth_headers,
        json={
            "title": "Alpha task",
            "description": "Extra work",
            "priority": "MEDIUM",
            "project_id": proj_id,
        },
    ).json()

    client.post(
        f"/api/v1/tasks/{t1['id']}/labels/{label_id}",
        headers=auth_headers,
    )

    res_search = client.get("/api/v1/tasks?q=jwt", headers=auth_headers)
    assert res_search.status_code == 200
    assert res_search.json()["total"] == 1
    assert res_search.json()["items"][0]["id"] == t1["id"]

    res_label = client.get(
        f"/api/v1/tasks?label_id={label_id}",
        headers=auth_headers,
    )
    assert res_label.status_code == 200
    assert res_label.json()["total"] == 1
    assert res_label.json()["items"][0]["id"] == t1["id"]

    res_sort = client.get(
        "/api/v1/tasks?sort_by=title&sort_order=asc&page=1&limit=2",
        headers=auth_headers,
    )
    assert res_sort.status_code == 200
    sort_data = res_sort.json()
    assert sort_data["total"] == 3
    assert sort_data["page"] == 1
    assert sort_data["limit"] == 2
    assert sort_data["total_pages"] == 2
    assert sort_data["items"][0]["id"] == t3["id"]
    assert sort_data["items"][1]["id"] == t1["id"]

    res_proj_search = client.get(
        f"/api/v1/workspaces/{ws_id}/projects?q=alpha&status=ACTIVE",
        headers=auth_headers,
    )
    assert res_proj_search.status_code == 200
    assert res_proj_search.json()["total"] == 1

    res_ws_search = client.get(
        "/api/v1/workspaces?q=search",
        headers=auth_headers,
    )
    assert res_ws_search.status_code == 200
    assert res_ws_search.json()["total"] == 1


def test_task_list_cache_and_invalidation(
    client: TestClient,
    auth_headers: dict[str, str],
):
    client.post("/api/v1/tasks", headers=auth_headers, json={"title": "Cached Task 1"})

    res1 = client.get("/api/v1/tasks", headers=auth_headers)
    assert res1.status_code == 200
    assert res1.json()["total"] == 1
    assert len(cache._store) >= 1

    res2 = client.get("/api/v1/tasks", headers=auth_headers)
    assert res2.status_code == 200
    assert res2.json()["total"] == 1

    client.post("/api/v1/tasks", headers=auth_headers, json={"title": "Cached Task 2"})

    res3 = client.get("/api/v1/tasks", headers=auth_headers)
    assert res3.status_code == 200
    assert res3.json()["total"] == 2
