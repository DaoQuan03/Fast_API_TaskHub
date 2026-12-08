import asyncio
from fastapi.testclient import TestClient

from app.core.messages import INVALID_LABEL_COLOR
from app.core.security import hash_password
from app.models.enums import UserRole
from app.models.user import User
from tests.conftest import TestingSessionLocal


def _register_and_headers(
    client: TestClient,
    email: str,
) -> tuple[int, dict[str, str]]:
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "full_name": "Label Comment User",
            "password": "Password123!",
        },
    )
    assert reg.status_code == 201
    uid = reg.json()["id"]
    login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "Password123!"},
    )
    return uid, {"Authorization": f"Bearer {login.json()['access_token']}"}


def _seed_admin_and_headers(
    client: TestClient,
    email: str = "lc_admin@example.com",
) -> tuple[int, dict[str, str]]:
    async def _seed() -> int:
        async with TestingSessionLocal() as session:
            admin = User(
                email=email,
                full_name="System Admin",
                hashed_password=hash_password("AdminPass123!"),
                role=UserRole.ADMIN,
                is_active=True,
            )
            session.add(admin)
            await session.commit()
            await session.refresh(admin)
            return admin.id

    admin_id = asyncio.run(_seed())
    login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "AdminPass123!"},
    )
    return admin_id, {"Authorization": f"Bearer {login.json()['access_token']}"}


def _setup_workspace_project_task(client: TestClient) -> dict:
    owner_id, owner_headers = _register_and_headers(client, "lc_owner@example.com")
    editor_id, editor_headers = _register_and_headers(client, "lc_editor@example.com")
    viewer_id, viewer_headers = _register_and_headers(client, "lc_viewer@example.com")
    _, outsider_headers = _register_and_headers(client, "lc_outsider@example.com")

    ws_id = client.post(
        "/api/v1/workspaces",
        headers=owner_headers,
        json={"name": "Day 6 Workspace"},
    ).json()["id"]

    client.post(
        f"/api/v1/workspaces/{ws_id}/members",
        headers=owner_headers,
        json={"user_id": editor_id, "role": "EDITOR"},
    )
    client.post(
        f"/api/v1/workspaces/{ws_id}/members",
        headers=owner_headers,
        json={"user_id": viewer_id, "role": "VIEWER"},
    )

    proj1_id = client.post(
        f"/api/v1/workspaces/{ws_id}/projects",
        headers=owner_headers,
        json={"name": "Project 1"},
    ).json()["id"]
    proj2_id = client.post(
        f"/api/v1/workspaces/{ws_id}/projects",
        headers=owner_headers,
        json={"name": "Project 2"},
    ).json()["id"]

    task_id = client.post(
        "/api/v1/tasks",
        headers=editor_headers,
        json={"title": "Task for Labels & Comments", "project_id": proj1_id},
    ).json()["id"]

    return {
        "owner_id": owner_id,
        "owner_headers": owner_headers,
        "editor_id": editor_id,
        "editor_headers": editor_headers,
        "viewer_id": viewer_id,
        "viewer_headers": viewer_headers,
        "outsider_headers": outsider_headers,
        "ws_id": ws_id,
        "proj1_id": proj1_id,
        "proj2_id": proj2_id,
        "task_id": task_id,
    }


def test_label_crud_validation_and_task_attachment(client: TestClient):
    ctx = _setup_workspace_project_task(client)
    proj1_id = ctx["proj1_id"]
    proj2_id = ctx["proj2_id"]
    task_id = ctx["task_id"]

    res_bad_color = client.post(
        f"/api/v1/projects/{proj1_id}/labels",
        headers=ctx["editor_headers"],
        json={"name": "Urgent", "color": "not-a-hex"},
    )
    assert res_bad_color.status_code == 422
    assert INVALID_LABEL_COLOR in str(res_bad_color.json())

    res_viewer_create = client.post(
        f"/api/v1/projects/{proj1_id}/labels",
        headers=ctx["viewer_headers"],
        json={"name": "Blocked", "color": "#112233"},
    )
    assert res_viewer_create.status_code == 403

    res_create = client.post(
        f"/api/v1/projects/{proj1_id}/labels",
        headers=ctx["editor_headers"],
        json={"name": "  Feature  ", "color": "#10B981"},
    )
    assert res_create.status_code == 201
    label = res_create.json()
    label_id = label["id"]
    assert label["name"] == "Feature"
    assert label["color"] == "#10B981"

    res_bad_color_update = client.patch(
        f"/api/v1/projects/{proj1_id}/labels/{label_id}",
        headers=ctx["editor_headers"],
        json={"color": "bad-hex"},
    )
    assert res_bad_color_update.status_code == 422
    assert INVALID_LABEL_COLOR in str(res_bad_color_update.json())

    res_dup = client.post(
        f"/api/v1/projects/{proj1_id}/labels",
        headers=ctx["editor_headers"],
        json={"name": "Feature", "color": "#FFFFFF"},
    )
    assert res_dup.status_code == 409

    res_get = client.get(
        f"/api/v1/projects/{proj1_id}/labels/{label_id}",
        headers=ctx["viewer_headers"],
    )
    assert res_get.status_code == 200
    assert res_get.json()["name"] == "Feature"

    res_list = client.get(
        f"/api/v1/projects/{proj1_id}/labels",
        headers=ctx["viewer_headers"],
    )
    assert res_list.status_code == 200
    assert res_list.json()["total"] == 1

    res_update = client.patch(
        f"/api/v1/projects/{proj1_id}/labels/{label_id}",
        headers=ctx["editor_headers"],
        json={"name": "Enhancement", "color": "#2563EB"},
    )
    assert res_update.status_code == 200
    assert res_update.json()["name"] == "Enhancement"

    other_proj_label = client.post(
        f"/api/v1/projects/{proj2_id}/labels",
        headers=ctx["editor_headers"],
        json={"name": "Other", "color": "#999999"},
    ).json()

    res_cross = client.post(
        f"/api/v1/tasks/{task_id}/labels/{other_proj_label['id']}",
        headers=ctx["editor_headers"],
    )
    assert res_cross.status_code == 404

    res_missing = client.post(
        f"/api/v1/tasks/{task_id}/labels/99999",
        headers=ctx["editor_headers"],
    )
    assert res_missing.status_code == 404

    res_attach = client.post(
        f"/api/v1/tasks/{task_id}/labels/{label_id}",
        headers=ctx["editor_headers"],
    )
    assert res_attach.status_code == 200
    assert len(res_attach.json()["labels"]) == 1

    res_task_labels = client.get(
        f"/api/v1/tasks/{task_id}/labels",
        headers=ctx["viewer_headers"],
    )
    assert res_task_labels.status_code == 200
    assert res_task_labels.json()["total"] == 1

    res_attach_dup = client.post(
        f"/api/v1/tasks/{task_id}/labels/{label_id}",
        headers=ctx["editor_headers"],
    )
    assert res_attach_dup.status_code == 409

    res_detach = client.delete(
        f"/api/v1/tasks/{task_id}/labels/{label_id}",
        headers=ctx["editor_headers"],
    )
    assert res_detach.status_code == 204

    res_delete_label = client.delete(
        f"/api/v1/projects/{proj1_id}/labels/{label_id}",
        headers=ctx["editor_headers"],
    )
    assert res_delete_label.status_code == 204


def test_comment_crud_and_permissions(client: TestClient):
    ctx = _setup_workspace_project_task(client)
    task_id = ctx["task_id"]
    proj1_id = ctx["proj1_id"]

    res_viewer_post = client.post(
        f"/api/v1/tasks/{task_id}/comments",
        headers=ctx["viewer_headers"],
        json={"content": "Viewer cannot write"},
    )
    assert res_viewer_post.status_code == 403

    res_create = client.post(
        f"/api/v1/tasks/{task_id}/comments",
        headers=ctx["editor_headers"],
        json={"content": "  Initial comment  "},
    )
    assert res_create.status_code == 201
    comment = res_create.json()
    comment_id = comment["id"]
    assert comment["content"] == "Initial comment"
    assert comment["author_id"] == ctx["editor_id"]

    res_list = client.get(
        f"/api/v1/tasks/{task_id}/comments",
        headers=ctx["viewer_headers"],
    )
    assert res_list.status_code == 200
    assert res_list.json()["total"] == 1

    res_get_viewer = client.get(
        f"/api/v1/comments/{comment_id}",
        headers=ctx["viewer_headers"],
    )
    assert res_get_viewer.status_code == 200

    res_get_outsider = client.get(
        f"/api/v1/comments/{comment_id}",
        headers=ctx["outsider_headers"],
    )
    assert res_get_outsider.status_code == 403

    res_edit_author = client.patch(
        f"/api/v1/comments/{comment_id}",
        headers=ctx["editor_headers"],
        json={"content": "Updated by author"},
    )
    assert res_edit_author.status_code == 200
    assert res_edit_author.json()["content"] == "Updated by author"

    res_owner_comment = client.post(
        f"/api/v1/tasks/{task_id}/comments",
        headers=ctx["owner_headers"],
        json={"content": "Owner note"},
    )
    owner_comment_id = res_owner_comment.json()["id"]

    res_editor_del_owner = client.delete(
        f"/api/v1/comments/{owner_comment_id}",
        headers=ctx["editor_headers"],
    )
    assert res_editor_del_owner.status_code == 403

    res_owner_del_editor = client.delete(
        f"/api/v1/comments/{comment_id}",
        headers=ctx["owner_headers"],
    )
    assert res_owner_del_editor.status_code == 204

    client.post(f"/api/v1/projects/{proj1_id}/archive", headers=ctx["owner_headers"])
    res_archived_comment = client.post(
        f"/api/v1/tasks/{task_id}/comments",
        headers=ctx["owner_headers"],
        json={"content": "Blocked by archive"},
    )
    assert res_archived_comment.status_code == 409


def test_personal_task_comment_read_and_modify_permissions(client: TestClient):
    _, admin_headers = _seed_admin_and_headers(client)
    _, creator_headers = _register_and_headers(client, "personal_creator@example.com")
    assignee_id, assignee_headers = _register_and_headers(
        client,
        "personal_assignee@example.com",
    )
    _, outsider_headers = _register_and_headers(client, "personal_outsider@example.com")

    personal_task = client.post(
        "/api/v1/tasks",
        headers=creator_headers,
        json={"title": "Personal Task"},
    ).json()
    task_id = personal_task["id"]

    res_assign = client.patch(
        f"/api/v1/tasks/{task_id}",
        headers=admin_headers,
        json={"assignee_id": assignee_id},
    )
    assert res_assign.status_code == 200

    admin_comment = client.post(
        f"/api/v1/tasks/{task_id}/comments",
        headers=admin_headers,
        json={"content": "Admin note on personal task"},
    ).json()
    comment_id = admin_comment["id"]

    res_creator_read = client.get(
        f"/api/v1/comments/{comment_id}",
        headers=creator_headers,
    )
    assert res_creator_read.status_code == 200

    res_assignee_read = client.get(
        f"/api/v1/comments/{comment_id}",
        headers=assignee_headers,
    )
    assert res_assignee_read.status_code == 200

    res_outsider_read = client.get(
        f"/api/v1/comments/{comment_id}",
        headers=outsider_headers,
    )
    assert res_outsider_read.status_code == 403

    res_creator_edit_other = client.patch(
        f"/api/v1/comments/{comment_id}",
        headers=creator_headers,
        json={"content": "Cannot edit admin comment"},
    )
    assert res_creator_edit_other.status_code == 403
