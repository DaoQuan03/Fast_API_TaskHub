from typing import Annotated
from fastapi import APIRouter, BackgroundTasks, Depends, status

from app.api.v1.responses import AUTH_RESPONSES, VALIDATION_RESPONSES
from app.dependencies import CurrentUserDep
from app.schemas.auth import (
    ChangePasswordRequest,
    LoginRequest,
    RefreshRequest,
    RegisterRequest,
    TokenResponse,
    UserResponse,
)
from app.services.auth import AuthService, get_auth_service
from app.services.background import send_welcome_email

router = APIRouter()

AuthServiceDep = Annotated[AuthService, Depends(get_auth_service)]


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user account",
    responses={
        status.HTTP_201_CREATED: {"description": "User registered successfully"},
        status.HTTP_409_CONFLICT: {"description": "Email already exists"},
        **VALIDATION_RESPONSES,
    },
)
async def register(
    data: RegisterRequest,
    background_tasks: BackgroundTasks,
    service: AuthServiceDep,
) -> UserResponse:
    user = await service.register(data)
    background_tasks.add_task(send_welcome_email, str(user.email), user.full_name)
    return user


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Authenticate user and issue access & refresh tokens",
    responses={
        status.HTTP_200_OK: {"description": "Authenticated successfully"},
        **AUTH_RESPONSES,
        **VALIDATION_RESPONSES,
    },
)
async def login(
    data: LoginRequest,
    service: AuthServiceDep,
) -> TokenResponse:
    return await service.login(data)


@router.post(
    "/refresh",
    response_model=TokenResponse,
    summary="Rotate refresh token and issue new token pair",
    responses={
        status.HTTP_200_OK: {"description": "Tokens refreshed successfully"},
        **AUTH_RESPONSES,
        **VALIDATION_RESPONSES,
    },
)
async def refresh_tokens(
    data: RefreshRequest,
    service: AuthServiceDep,
) -> TokenResponse:
    return await service.refresh_tokens(data.refresh_token)


@router.post(
    "/logout",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Revoke refresh token and log out",
    responses={
        status.HTTP_204_NO_CONTENT: {"description": "Logged out successfully"},
        **AUTH_RESPONSES,
        **VALIDATION_RESPONSES,
    },
)
async def logout(
    data: RefreshRequest,
    service: AuthServiceDep,
) -> None:
    await service.logout(data.refresh_token)


@router.post(
    "/change-password",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Change current user password and revoke old tokens",
    responses={
        status.HTTP_204_NO_CONTENT: {"description": "Password changed successfully"},
        status.HTTP_400_BAD_REQUEST: {"description": "Incorrect current password"},
        **AUTH_RESPONSES,
        **VALIDATION_RESPONSES,
    },
)
async def change_password(
    data: ChangePasswordRequest,
    current_user: CurrentUserDep,
    service: AuthServiceDep,
) -> None:
    await service.change_password(current_user, data)
