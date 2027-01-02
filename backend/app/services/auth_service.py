"""Authentication, account lockout, token refresh, and password recovery services."""

from datetime import datetime, timedelta, timezone
from typing import Optional, Tuple

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.config import settings
from app.core.exceptions import AuthenticationError, BusinessRuleViolationError
from app.core.security import (
    create_access_token,
    create_password_reset_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.models.auth import RevokedToken, Role, RolePermission, User, UserRole
from app.services.audit_service import log_audit_event


def _load_user_with_rbac(db: Session, *, username: Optional[str] = None, user_id: Optional[int] = None, email: Optional[str] = None) -> Optional[User]:
    stmt = select(User).options(
        joinedload(User.branch),
        joinedload(User.user_roles)
        .joinedload(UserRole.role)
        .joinedload(Role.role_permissions)
        .joinedload(RolePermission.permission),
    )
    if username is not None:
        stmt = stmt.where(User.username == username)
    elif user_id is not None:
        stmt = stmt.where(User.id == user_id)
    elif email is not None:
        stmt = stmt.where(User.email == email)
    else:
        return None
    return db.scalars(stmt).unique().first()


def extract_user_roles_and_permissions(user: User) -> Tuple[list[str], list[str]]:
    roles: list[str] = []
    perms: set[str] = set()
    for ur in user.user_roles:
        if ur.role:
            roles.append(ur.role.name)
            for rp in ur.role.role_permissions:
                if rp.permission:
                    perms.add(rp.permission.code)
    return sorted(set(roles)), sorted(perms)


def authenticate_user(
    db: Session,
    *,
    username: str,
    password: str,
    ip_address: Optional[str] = None,
) -> Tuple[User, str, str]:
    """Validate credentials, enforce lockout policy, and issue JWT pair."""
    user = _load_user_with_rbac(db, username=username.strip())
    now = datetime.now(timezone.utc)

    if user is None:
        log_audit_event(
            db,
            action="LOGIN_FAILED",
            resource_type="auth",
            resource_id=username,
            username=username,
            status="FAILED",
            ip_address=ip_address,
            metadata={"reason": "user_not_found"},
            commit=True,
        )
        raise AuthenticationError("Invalid username or password")

    if not user.is_active:
        log_audit_event(
            db,
            action="LOGIN_FAILED",
            resource_type="auth",
            resource_id=str(user.id),
            user_id=user.id,
            username=user.username,
            status="FAILED",
            ip_address=ip_address,
            metadata={"reason": "account_inactive"},
            commit=True,
        )
        raise AuthenticationError("Account is deactivated. Contact administrator.")

    if user.locked_until is not None:
        locked_until = user.locked_until
        if locked_until.tzinfo is None:
            locked_until = locked_until.replace(tzinfo=timezone.utc)
        if locked_until > now:
            log_audit_event(
                db,
                action="LOGIN_BLOCKED_LOCKED",
                resource_type="auth",
                resource_id=str(user.id),
                user_id=user.id,
                username=user.username,
                status="FAILED",
                ip_address=ip_address,
                commit=True,
            )
            raise AuthenticationError(
                "Account is temporarily locked due to multiple failed login attempts."
            )
        user.locked_until = None
        user.failed_login_attempts = 0

    if not verify_password(password, user.hashed_password):
        user.failed_login_attempts += 1
        if user.failed_login_attempts >= settings.MAX_FAILED_LOGIN_ATTEMPTS:
            user.locked_until = now + timedelta(
                minutes=settings.ACCOUNT_LOCKOUT_MINUTES
            )
        log_audit_event(
            db,
            action="LOGIN_FAILED",
            resource_type="auth",
            resource_id=str(user.id),
            user_id=user.id,
            username=user.username,
            status="FAILED",
            ip_address=ip_address,
            metadata={"failed_attempts": user.failed_login_attempts},
            commit=True,
        )
        raise AuthenticationError("Invalid username or password")

    user.failed_login_attempts = 0
    user.locked_until = None
    user.last_login_at = now

    roles, _ = extract_user_roles_and_permissions(user)
    access_token = create_access_token(
        subject=str(user.id),
        roles=roles,
        branch_id=user.branch_id,
    )
    refresh_token = create_refresh_token(subject=str(user.id))

    log_audit_event(
        db,
        action="LOGIN_SUCCESS",
        resource_type="auth",
        resource_id=str(user.id),
        user_id=user.id,
        username=user.username,
        status="SUCCESS",
        ip_address=ip_address,
        metadata={"roles": roles},
        commit=True,
    )
    return user, access_token, refresh_token


def refresh_user_tokens(
    db: Session,
    *,
    refresh_token: str,
) -> Tuple[User, str, str]:
    """Validate refresh token and issue a fresh token pair."""
    payload = decode_token(refresh_token, expected_type="refresh")
    jti = payload.get("jti", "")
    if jti and db.scalar(select(RevokedToken).where(RevokedToken.jti == jti)):
        raise AuthenticationError("Refresh token has been revoked")

    user_id = int(payload["sub"])
    user = _load_user_with_rbac(db, user_id=user_id)
    if user is None or not user.is_active:
        raise AuthenticationError("User account is invalid or inactive")

    roles, _ = extract_user_roles_and_permissions(user)
    new_access = create_access_token(
        subject=str(user.id),
        roles=roles,
        branch_id=user.branch_id,
    )
    new_refresh = create_refresh_token(subject=str(user.id))

    if jti:
        exp_ts = payload.get("exp")
        expires_at = (
            datetime.fromtimestamp(exp_ts, tz=timezone.utc)
            if exp_ts
            else datetime.now(timezone.utc) + timedelta(days=7)
        )
        db.add(
            RevokedToken(
                jti=jti,
                user_id=user.id,
                revoked_at=datetime.now(timezone.utc),
                expires_at=expires_at,
            )
        )
        db.commit()

    return user, new_access, new_refresh


def logout_user(
    db: Session,
    *,
    jti: str,
    user_id: int,
    username: str,
    ip_address: Optional[str] = None,
) -> None:
    """Revoke the active access token JTI and record logout audit event."""
    now = datetime.now(timezone.utc)
    if jti and not db.scalar(select(RevokedToken).where(RevokedToken.jti == jti)):
        db.add(
            RevokedToken(
                jti=jti,
                user_id=user_id,
                revoked_at=now,
                expires_at=now + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
            )
        )
    log_audit_event(
        db,
        action="LOGOUT",
        resource_type="auth",
        resource_id=str(user_id),
        user_id=user_id,
        username=username,
        status="SUCCESS",
        ip_address=ip_address,
        commit=True,
    )


def initiate_password_reset(
    db: Session,
    *,
    email: str,
    ip_address: Optional[str] = None,
) -> Optional[str]:
    """Generate a password reset token if the email belongs to an active user."""
    user = _load_user_with_rbac(db, email=email.strip().lower())
    if user is None or not user.is_active:
        log_audit_event(
            db,
            action="PASSWORD_RESET_REQUESTED",
            resource_type="auth",
            resource_id=email,
            status="IGNORED",
            ip_address=ip_address,
            commit=True,
        )
        return None

    token = create_password_reset_token(str(user.id))
    log_audit_event(
        db,
        action="PASSWORD_RESET_REQUESTED",
        resource_type="auth",
        resource_id=str(user.id),
        user_id=user.id,
        username=user.username,
        status="SUCCESS",
        ip_address=ip_address,
        commit=True,
    )
    return token


def complete_password_reset(
    db: Session,
    *,
    token: str,
    new_password: str,
    ip_address: Optional[str] = None,
) -> None:
    """Validate reset token and update the user's password."""
    payload = decode_token(token, expected_type="password_reset")
    jti = payload.get("jti", "")
    if jti and db.scalar(select(RevokedToken).where(RevokedToken.jti == jti)):
        raise AuthenticationError("Password reset token has already been used")

    user_id = int(payload["sub"])
    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise AuthenticationError("User account not found or inactive")

    now = datetime.now(timezone.utc)
    user.hashed_password = hash_password(new_password)
    user.password_changed_at = now
    user.failed_login_attempts = 0
    user.locked_until = None

    if jti:
        db.add(
            RevokedToken(
                jti=jti,
                user_id=user.id,
                revoked_at=now,
                expires_at=now + timedelta(minutes=settings.PASSWORD_RESET_EXPIRE_MINUTES),
            )
        )

    log_audit_event(
        db,
        action="PASSWORD_RESET_COMPLETED",
        resource_type="user",
        resource_id=str(user.id),
        user_id=user.id,
        username=user.username,
        status="SUCCESS",
        ip_address=ip_address,
        commit=True,
    )


def change_user_password(
    db: Session,
    *,
    user: User,
    current_password: str,
    new_password: str,
    ip_address: Optional[str] = None,
) -> None:
    """Allow an authenticated user to rotate their own password."""
    if not verify_password(current_password, user.hashed_password):
        raise BusinessRuleViolationError("Current password is incorrect")
    user.hashed_password = hash_password(new_password)
    user.password_changed_at = datetime.now(timezone.utc)
    log_audit_event(
        db,
        action="PASSWORD_CHANGED",
        resource_type="user",
        resource_id=str(user.id),
        user_id=user.id,
        username=user.username,
        status="SUCCESS",
        ip_address=ip_address,
        commit=True,
    )
# PR 014: Implement JWT authentication
