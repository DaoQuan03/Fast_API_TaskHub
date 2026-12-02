from typing import Annotated
from fastapi import APIRouter, Depends, status

from app.dependencies import (
    LabelIdPath,
    PaginationDep,
    ProjectReadDep,
    ProjectWriteActiveDep,
    TaskReadDep,
    TaskWriteActiveDep,
)
from app.schemas.label import (
    LabelCreate,
    LabelListResponse,
    LabelResponse,
    LabelUpdate,
)
from app.schemas.task import TaskResponse
from app.services.label import LabelService, get_label_service

project_labels_router = APIRouter()
task_labels_router = APIRouter()

LabelServiceDep = Annotated[LabelService, Depends(get_label_service)]

AUTH_RESPONSES = {
    status.HTTP_401_UNAUTHORIZED: {"description": "Unauthorized"},
}
ACCESS_RESPONSES = {
    **AUTH_RESPONSES,
    status.HTTP_403_FORBIDDEN: {"description": "Forbidden"},
    status.HTTP_404_NOT_FOUND: {"description": "Resource not found"},
}
WRITE_RESPONSES = {
    **ACCESS_RESPONSES,
    status.HTTP_409_CONFLICT: {"description": "Conflict or archived project"},
    status.HTTP_422_UNPROCESSABLE_ENTITY: {"description": "Validation error"},
}


@project_labels_router.post(
    "/{project_id}/labels",
    response_model=LabelResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a label in project",
    responses={
        status.HTTP_201_CREATED: {"description": "Label created successfully"},
        **WRITE_RESPONSES,
    },
)
async def create_label(
    data: LabelCreate,
    access: ProjectWriteActiveDep,
    service: LabelServiceDep,
) -> LabelResponse:
    return await service.create_label(access, data)


@project_labels_router.get(
    "/{project_id}/labels",
    response_model=LabelListResponse,
    summary="List labels in project",
    responses={
        status.HTTP_200_OK: {"description": "Labels retrieved successfully"},
        **ACCESS_RESPONSES,
    },
)
async def list_labels(
    access: ProjectReadDep,
    pagination: PaginationDep,
    service: LabelServiceDep,
) -> LabelListResponse:
    return await service.list_labels(access, pagination=pagination)


@project_labels_router.get(
    "/{project_id}/labels/{label_id}",
    response_model=LabelResponse,
    summary="Get label details in project",
    responses={
        status.HTTP_200_OK: {"description": "Label retrieved successfully"},
        **ACCESS_RESPONSES,
    },
)
async def get_label(
    label_id: LabelIdPath,
    access: ProjectReadDep,
    service: LabelServiceDep,
) -> LabelResponse:
    return await service.get_label(access, label_id)


@project_labels_router.patch(
    "/{project_id}/labels/{label_id}",
    response_model=LabelResponse,
    summary="Update a label in project",
    responses={
        status.HTTP_200_OK: {"description": "Label updated successfully"},
        **WRITE_RESPONSES,
    },
)
async def update_label(
    label_id: LabelIdPath,
    data: LabelUpdate,
    access: ProjectWriteActiveDep,
    service: LabelServiceDep,
) -> LabelResponse:
    return await service.update_label(access, label_id, data)


@project_labels_router.delete(
    "/{project_id}/labels/{label_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a label in project",
    responses={
        status.HTTP_204_NO_CONTENT: {"description": "Label deleted successfully"},
        **WRITE_RESPONSES,
    },
)
async def delete_label(
    label_id: LabelIdPath,
    access: ProjectWriteActiveDep,
    service: LabelServiceDep,
) -> None:
    await service.delete_label(access, label_id)


@task_labels_router.get(
    "/{task_id}/labels",
    response_model=LabelListResponse,
    summary="List labels attached to a task",
    responses={
        status.HTTP_200_OK: {"description": "Task labels retrieved successfully"},
        **ACCESS_RESPONSES,
    },
)
async def list_task_labels(
    access: TaskReadDep,
    pagination: PaginationDep,
    service: LabelServiceDep,
) -> LabelListResponse:
    return await service.list_task_labels(access, pagination=pagination)


@task_labels_router.post(
    "/{task_id}/labels/{label_id}",
    response_model=TaskResponse,
    summary="Attach a label to a task",
    responses={
        status.HTTP_200_OK: {"description": "Label attached successfully"},
        **WRITE_RESPONSES,
    },
)
async def attach_label_to_task(
    label_id: LabelIdPath,
    access: TaskWriteActiveDep,
    service: LabelServiceDep,
) -> TaskResponse:
    return await service.attach_label(access, label_id)


@task_labels_router.delete(
    "/{task_id}/labels/{label_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Detach a label from a task",
    responses={
        status.HTTP_204_NO_CONTENT: {"description": "Label detached successfully"},
        **WRITE_RESPONSES,
    },
)
async def detach_label_from_task(
    label_id: LabelIdPath,
    access: TaskWriteActiveDep,
    service: LabelServiceDep,
) -> None:
    await service.detach_label(access, label_id)
