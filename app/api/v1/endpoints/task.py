from datetime import datetime
from typing import Annotated
from fastapi import APIRouter, Depends, Query, status
from pydantic import PositiveInt

from app.core.constants import SEARCH_QUERY_MAX_LENGTH
from app.dependencies import (
    CurrentUserDep,
    PaginationDep,
    TaskReadDep,
    TaskWriteActiveDep,
)
from app.models.enums import SortOrder, TaskPriority, TaskSortBy, TaskStatus
from app.schemas.task import (
    TaskCreate,
    TaskFilterParams,
    TaskListResponse,
    TaskResponse,
    TaskUpdate,
)
from app.services.task import TaskService, get_task_service

router = APIRouter()

TaskServiceDep = Annotated[TaskService, Depends(get_task_service)]

AUTH_RESPONSES = {
    status.HTTP_401_UNAUTHORIZED: {"description": "Unauthorized"},
}
NOT_FOUND_RESPONSE = {
    status.HTTP_404_NOT_FOUND: {"description": "Resource not found"},
}
FORBIDDEN_RESPONSE = {
    status.HTTP_403_FORBIDDEN: {"description": "Forbidden"},
}
TASK_WRITE_RESPONSES = {
    **AUTH_RESPONSES,
    **FORBIDDEN_RESPONSE,
    **NOT_FOUND_RESPONSE,
    status.HTTP_409_CONFLICT: {"description": "Project is archived or conflict"},
    status.HTTP_422_UNPROCESSABLE_ENTITY: {"description": "Validation error"},
}


@router.post(
    "",
    response_model=TaskResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new task",
    responses={
        status.HTTP_201_CREATED: {"description": "Task created successfully"},
        **TASK_WRITE_RESPONSES,
    },
)
async def create_task(
    data: TaskCreate,
    service: TaskServiceDep,
    current_user: CurrentUserDep,
) -> TaskResponse:
    return await service.create_task(data, current_user=current_user)


@router.get(
    "",
    response_model=TaskListResponse,
    summary="Search, filter, sort, and paginate tasks",
    responses={
        status.HTTP_200_OK: {"description": "List of tasks retrieved successfully"},
        **AUTH_RESPONSES,
        **FORBIDDEN_RESPONSE,
    },
)
async def list_tasks(
    service: TaskServiceDep,
    current_user: CurrentUserDep,
    pagination: PaginationDep,
    q: Annotated[
        str | None,
        Query(max_length=SEARCH_QUERY_MAX_LENGTH, description="Search keyword"),
    ] = None,
    status_filter: Annotated[
        list[TaskStatus] | None,
        Query(alias="status", description="Filter by task statuses"),
    ] = None,
    priority_filter: Annotated[
        list[TaskPriority] | None,
        Query(alias="priority", description="Filter by task priorities"),
    ] = None,
    assignee_id: Annotated[
        PositiveInt | None,
        Query(description="Filter by assignee user ID"),
    ] = None,
    project_id: Annotated[
        PositiveInt | None,
        Query(description="Filter by project ID"),
    ] = None,
    label_id: Annotated[
        PositiveInt | None,
        Query(description="Filter by attached label ID"),
    ] = None,
    due_from: Annotated[
        datetime | None,
        Query(description="Filter tasks due on or after this timestamp"),
    ] = None,
    due_to: Annotated[
        datetime | None,
        Query(description="Filter tasks due on or before this timestamp"),
    ] = None,
    sort_by: Annotated[
        TaskSortBy,
        Query(description="Sort field"),
    ] = TaskSortBy.CREATED_AT,
    sort_order: Annotated[
        SortOrder,
        Query(description="Sort direction"),
    ] = SortOrder.ASC,
) -> TaskListResponse:
    filters = TaskFilterParams(
        q=q,
        status=status_filter,
        priority=priority_filter,
        assignee_id=assignee_id,
        project_id=project_id,
        label_id=label_id,
        due_from=due_from,
        due_to=due_to,
        sort_by=sort_by,
        sort_order=sort_order,
    )
    return await service.list_tasks(
        current_user=current_user,
        pagination=pagination,
        filters=filters,
    )


@router.get(
    "/{task_id}",
    response_model=TaskResponse,
    summary="Get a task by ID",
    responses={
        status.HTTP_200_OK: {"description": "Task retrieved successfully"},
        **AUTH_RESPONSES,
        **FORBIDDEN_RESPONSE,
        **NOT_FOUND_RESPONSE,
    },
)
async def get_task(
    access: TaskReadDep,
    service: TaskServiceDep,
) -> TaskResponse:
    return await service.get_task(access)


@router.patch(
    "/{task_id}",
    response_model=TaskResponse,
    summary="Update a task by ID",
    responses={
        status.HTTP_200_OK: {"description": "Task updated successfully"},
        **TASK_WRITE_RESPONSES,
    },
)
async def update_task(
    data: TaskUpdate,
    access: TaskWriteActiveDep,
    service: TaskServiceDep,
) -> TaskResponse:
    return await service.update_task(access, data)


@router.delete(
    "/{task_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a task by ID",
    responses={
        status.HTTP_204_NO_CONTENT: {"description": "Task deleted successfully"},
        **TASK_WRITE_RESPONSES,
    },
)
async def delete_task(
    access: TaskWriteActiveDep,
    service: TaskServiceDep,
) -> None:
    await service.delete_task(access)
