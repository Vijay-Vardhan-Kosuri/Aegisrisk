"""FastAPI authentication, RBAC permission, and resource-level access dependencies."""

from dataclasses import dataclass
from typing import Callable, Optional, Set

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.exceptions import (
    AuthenticationError,
    AuthorizationError,
    BusinessRuleViolationError,
)
from app.core.security import decode_token
from app.database.session import get_db
from app.models.auth import RevokedToken, Role, RolePermission, User, UserRole
from app.models.loan import LoanApplication
from app.permissions.catalog import GLOBAL_SCOPE_ROLES
from app.services.audit_service import log_audit_event

bearer_scheme = HTTPBearer(auto_error=False)


@dataclass
class AuthenticatedUser:
    """Resolved authenticated user with roles, permissions, and branch scope."""

    user: User
    roles: Set[str]
    permissions: Set[str]
    branch_id: Optional[int]
    jti: str

    @property
    def id(self) -> int:
        return self.user.id

    @property
    def username(self) -> str:
        return self.user.username

    @property
    def is_super_admin(self) -> bool:
        return self.user.is_superuser or "Super Admin" in self.roles

    @property
    def has_global_branch_scope(self) -> bool:
        return self.is_super_admin or bool(self.roles & GLOBAL_SCOPE_ROLES)

    def has_permission(self, permission_code: str) -> bool:
        return self.is_super_admin or permission_code in self.permissions


def get_current_user(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> AuthenticatedUser:
    """Authenticate the bearer JWT and hydrate the user's RBAC permissions."""
    if not credentials or not credentials.credentials:
        raise AuthenticationError("Authentication credentials were not provided")

    payload = decode_token(credentials.credentials, expected_type="access")
    jti = payload.get("jti", "")
    user_id_str = payload.get("sub")

    if jti:
        revoked = db.scalar(select(RevokedToken).where(RevokedToken.jti == jti))
        if revoked is not None:
            raise AuthenticationError("Token has been revoked")

    try:
        user_id = int(user_id_str)
    except (TypeError, ValueError) as exc:
        raise AuthenticationError("Invalid user identifier in token") from exc

    stmt = (
        select(User)
        .options(
            joinedload(User.user_roles)
            .joinedload(UserRole.role)
            .joinedload(Role.role_permissions)
            .joinedload(RolePermission.permission)
        )
        .where(User.id == user_id)
    )
    user = db.scalars(stmt).unique().first()

    if user is None:
        raise AuthenticationError("User account not found")
    if not user.is_active:
        raise AuthenticationError("User account is deactivated")

    roles: Set[str] = set()
    permissions: Set[str] = set()
    for ur in user.user_roles:
        if ur.role:
            roles.add(ur.role.name)
            for rp in ur.role.role_permissions:
                if rp.permission:
                    permissions.add(rp.permission.code)

    return AuthenticatedUser(
        user=user,
        roles=roles,
        permissions=permissions,
        branch_id=user.branch_id,
        jti=jti,
    )


def require_permissions(*required_permissions: str) -> Callable[..., AuthenticatedUser]:
    """Dependency factory enforcing one or more granular RBAC permissions."""

    def _checker(
        request: Request,
        current_user: AuthenticatedUser = Depends(get_current_user),
        db: Session = Depends(get_db),
    ) -> AuthenticatedUser:
        if current_user.is_super_admin:
            return current_user

        missing = [
            perm for perm in required_permissions if not current_user.has_permission(perm)
        ]
        if missing:
            log_audit_event(
                db,
                action="PERMISSION_DENIED",
                resource_type="endpoint",
                resource_id=str(request.url.path),
                user_id=current_user.id,
                username=current_user.username,
                status="DENIED",
                ip_address=request.client.host if request.client else None,
                metadata={"missing_permissions": missing},
                commit=True,
            )
            raise AuthorizationError(
                f"Insufficient permissions. Missing: {', '.join(missing)}"
            )
        return current_user

    return _checker


def require_roles(*allowed_roles: str) -> Callable[..., AuthenticatedUser]:
    """Dependency factory enforcing membership in at least one listed role."""

    def _checker(
        current_user: AuthenticatedUser = Depends(get_current_user),
    ) -> AuthenticatedUser:
        if current_user.is_super_admin:
            return current_user
        if not (current_user.roles & set(allowed_roles)):
            raise AuthorizationError(
                f"Access restricted to roles: {', '.join(allowed_roles)}"
            )
        return current_user

    return _checker


def enforce_branch_access(
    current_user: AuthenticatedUser,
    resource_branch_id: Optional[int],
) -> None:
    """Enforce branch-level isolation for branch-scoped roles."""
    if current_user.has_global_branch_scope:
        return
    if current_user.branch_id is None:
        raise AuthorizationError("User has no assigned branch for branch-scoped access")
    if resource_branch_id is not None and resource_branch_id != current_user.branch_id:
        raise AuthorizationError(
            "Access denied: resource belongs to a different branch"
        )


def resolve_branch_filter(
    current_user: AuthenticatedUser,
    requested_branch_id: Optional[int],
) -> Optional[int]:
    """Return effective branch filter respecting user's branch scope."""
    if current_user.has_global_branch_scope:
        return requested_branch_id
    if requested_branch_id is not None and requested_branch_id != current_user.branch_id:
        raise AuthorizationError("Cannot query records outside your assigned branch")
    return current_user.branch_id


def prevent_self_approval(
    current_user: AuthenticatedUser,
    application: LoanApplication,
) -> None:
    """Prevent Loan Officers or creators from approving their own applications."""
    if current_user.is_super_admin:
        return
    if (
        application.created_by == current_user.id
        or application.assigned_officer_id == current_user.id
    ):
        raise BusinessRuleViolationError(
            "Segregation of duties violation: you cannot approve or reject an application you created or are assigned to."
        )
# PR 022: Implement centralized permission checking
