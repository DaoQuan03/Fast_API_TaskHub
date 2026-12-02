from typing import Annotated, Any
from fastapi import Depends
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.exceptions import ConflictException
from app.core.messages import WORKSPACE_MEMBER_ALREADY_EXISTS
from app.dependencies import PaginationParams
from app.models.enums import ProjectStatus, WorkspaceRole
from app.models.project import Project
from app.models.workspace import Workspace, WorkspaceMember
from app.repositories.base import BaseRepository


class WorkspaceRepository(BaseRepository[Workspace]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Workspace, session)

    async def create_with_owner(
        self,
        *,
        name: str,
        owner_id: int,
    ) -> Workspace:
        workspace = await self.create(name=name, owner_id=owner_id)
        member = WorkspaceMember(
            workspace_id=workspace.id,
            user_id=owner_id,
            role=WorkspaceRole.OWNER,
        )
        self.session.add(member)
        await self.session.flush()
        return workspace

    async def get_multi_for_user(
        self,
        user_id: int,
        pagination: PaginationParams,
        *,
        q: str | None = None,
    ) -> tuple[list[Workspace], int]:
        conditions: list[Any] = [WorkspaceMember.user_id == user_id]
        if q:
            conditions.append(Workspace.name.ilike(f"%{q}%"))

        count_stmt = (
            select(func.count())
            .select_from(Workspace)
            .join(WorkspaceMember, WorkspaceMember.workspace_id == Workspace.id)
            .where(*conditions)
        )
        total = await self.session.scalar(count_stmt)
        stmt = (
            select(Workspace)
            .join(WorkspaceMember, WorkspaceMember.workspace_id == Workspace.id)
            .where(*conditions)
            .order_by(Workspace.created_at.asc(), Workspace.id.asc())
            .offset(pagination.offset)
            .limit(pagination.limit)
        )
        result = await self.session.scalars(stmt)
        return list(result.all()), total or 0

    async def get_member(
        self,
        workspace_id: int,
        user_id: int,
    ) -> WorkspaceMember | None:
        stmt = select(WorkspaceMember).where(
            WorkspaceMember.workspace_id == workspace_id,
            WorkspaceMember.user_id == user_id,
        )
        return await self.session.scalar(stmt)

    async def list_members(
        self,
        workspace_id: int,
        pagination: PaginationParams,
    ) -> tuple[list[WorkspaceMember], int]:
        count_stmt = (
            select(func.count())
            .select_from(WorkspaceMember)
            .where(WorkspaceMember.workspace_id == workspace_id)
        )
        total = await self.session.scalar(count_stmt)
        stmt = (
            select(WorkspaceMember)
            .where(WorkspaceMember.workspace_id == workspace_id)
            .order_by(WorkspaceMember.user_id.asc())
            .offset(pagination.offset)
            .limit(pagination.limit)
        )
        result = await self.session.scalars(stmt)
        return list(result.all()), total or 0

    async def add_member(
        self,
        *,
        workspace_id: int,
        user_id: int,
        role: WorkspaceRole,
    ) -> WorkspaceMember:
        member = WorkspaceMember(
            workspace_id=workspace_id,
            user_id=user_id,
            role=role,
        )
        self.session.add(member)
        try:
            await self.session.flush()
            return member
        except IntegrityError:
            await self.session.rollback()
            raise ConflictException(WORKSPACE_MEMBER_ALREADY_EXISTS)

    async def update_member_role(
        self,
        member: WorkspaceMember,
        role: WorkspaceRole,
    ) -> WorkspaceMember:
        member.role = role
        await self.session.flush()
        return member

    async def remove_member(self, member: WorkspaceMember) -> None:
        await self.session.delete(member)
        await self.session.flush()

    async def create_project(
        self,
        *,
        workspace_id: int,
        name: str,
        description: str | None = None,
    ) -> Project:
        project = Project(
            workspace_id=workspace_id,
            name=name,
            description=description,
            status=ProjectStatus.ACTIVE,
        )
        self.session.add(project)
        await self.session.flush()
        await self.session.refresh(project)
        return project

    async def list_projects(
        self,
        workspace_id: int,
        pagination: PaginationParams,
        *,
        q: str | None = None,
        status: ProjectStatus | None = None,
    ) -> tuple[list[Project], int]:
        conditions: list[Any] = [Project.workspace_id == workspace_id]
        if q:
            pattern = f"%{q}%"
            conditions.append(
                or_(
                    Project.name.ilike(pattern),
                    Project.description.ilike(pattern),
                )
            )
        if status is not None:
            conditions.append(Project.status == status)

        count_stmt = select(func.count()).select_from(Project).where(*conditions)
        total = await self.session.scalar(count_stmt)
        stmt = (
            select(Project)
            .where(*conditions)
            .order_by(Project.created_at.asc(), Project.id.asc())
            .offset(pagination.offset)
            .limit(pagination.limit)
        )
        result = await self.session.scalars(stmt)
        return list(result.all()), total or 0

    async def update_project(
        self,
        project: Project,
        data: dict[str, object],
    ) -> Project:
        for field, value in data.items():
            setattr(project, field, value)
        await self.session.flush()
        await self.session.refresh(project)
        return project

    async def delete_project(self, project: Project) -> None:
        await self.session.delete(project)
        await self.session.flush()


def get_workspace_repository(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> WorkspaceRepository:
    return WorkspaceRepository(session=session)
