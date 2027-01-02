"""Authentication and account recovery API endpoints."""

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.core.config import settings
from app.database.session import get_db
from app.permissions.dependencies import AuthenticatedUser, get_current_user
from app.schemas.auth import (
    ChangePasswordRequest,
    ForgotPasswordRequest,
    ForgotPasswordResponse,
    LoginRequest,
    RefreshTokenRequest,
    ResetPasswordRequest,
    TokenResponse,
    UserProfileOut,
)
from app.schemas.common import MessageResponse
from app.services.auth_service import (
    authenticate_user,
    change_user_password,
    complete_password_reset,
    extract_user_roles_and_permissions,
    initiate_password_reset,
    logout_user,
    refresh_user_tokens,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _to_user_profile(user) -> UserProfileOut:
    roles, perms = extract_user_roles_and_permissions(user)
    return UserProfileOut(
        id=user.id,
        username=user.username,
        email=user.email,
        full_name=user.full_name,
        employee_id=user.employee_id,
        phone=user.phone,
        branch_id=user.branch_id,
        branch_name=user.branch.name if getattr(user, "branch", None) else None,
        is_active=user.is_active,
        is_superuser=user.is_superuser,
        roles=roles,
        permissions=perms,
        last_login_at=user.last_login_at,
    )


@router.post("/login", response_model=TokenResponse)
def login(
    payload: LoginRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> TokenResponse:
    ip = request.client.host if request.client else None
    user, access_token, refresh_token = authenticate_user(
        db, username=payload.username, password=payload.password, ip_address=ip
    )
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=_to_user_profile(user),
    )


@router.post("/refresh", response_model=TokenResponse)
def refresh_token(
    payload: RefreshTokenRequest,
    db: Session = Depends(get_db),
) -> TokenResponse:
    user, access_token, new_refresh = refresh_user_tokens(
        db, refresh_token=payload.refresh_token
    )
    return TokenResponse(
        access_token=access_token,
        refresh_token=new_refresh,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=_to_user_profile(user),
    )


@router.post("/logout", response_model=MessageResponse)
def logout(
    request: Request,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    ip = request.client.host if request.client else None
    logout_user(
        db,
        jti=current_user.jti,
        user_id=current_user.id,
        username=current_user.username,
        ip_address=ip,
    )
    return MessageResponse(message="Logged out successfully")


@router.get("/me", response_model=UserProfileOut)
def get_me(
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> UserProfileOut:
    return _to_user_profile(current_user.user)


@router.post("/forgot-password", response_model=ForgotPasswordResponse)
def forgot_password(
    payload: ForgotPasswordRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> ForgotPasswordResponse:
    ip = request.client.host if request.client else None
    token = initiate_password_reset(db, email=payload.email, ip_address=ip)
    preview = token if settings.APP_ENV != "production" else None
    return ForgotPasswordResponse(
        message="If an account with that email exists, password reset instructions have been issued.",
        reset_token_preview=preview,
    )


@router.post("/reset-password", response_model=MessageResponse)
def reset_password(
    payload: ResetPasswordRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> MessageResponse:
    ip = request.client.host if request.client else None
    complete_password_reset(
        db, token=payload.token, new_password=payload.new_password, ip_address=ip
    )
    return MessageResponse(message="Password has been reset successfully")


@router.post("/change-password", response_model=MessageResponse)
def change_password(
    payload: ChangePasswordRequest,
    request: Request,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    ip = request.client.host if request.client else None
    change_user_password(
        db,
        user=current_user.user,
        current_password=payload.current_password,
        new_password=payload.new_password,
        ip_address=ip,
    )
    return MessageResponse(message="Password updated successfully")
# PR 016: Implement login and logout workflows
