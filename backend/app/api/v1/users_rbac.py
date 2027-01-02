"""User management, roles, granular permissions, and branch organization APIs."""

from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.exceptions import (
    AuthorizationError,
    BusinessRuleViolationError,
    ConflictError,
    ResourceNotFoundError,
)
from app.core.security import hash_password
from app.database.session import get_db
from app.models.auth import Branch, Permission, Role, RolePermission, User, UserRole
from app.permissions.dependencies import AuthenticatedUser, require_permissions
from app.schemas.auth import (
    BranchCreate,
    BranchOut,
    PermissionOut,
    RoleCreate,
    RoleOut,
    RolePermissionsUpdate,
    UserCreate,
    UserProfileOut,
    UserUpdate,
)
from app.schemas.common import PaginatedResponse
from app.services.audit_service import log_audit_event
from app.services.auth_service import extract_user_roles_and_permissions

users_router = APIRouter(prefix="/users", tags=["Users"])
roles_router = APIRouter(prefix="/roles", tags=["Roles"])
permissions_router = APIRouter(prefix="/permissions", tags=["Permissions"])
branches_router = APIRouter(prefix="/branches", tags=["Branches"])


def _serialize_user(u: User) -> UserProfileOut:
    roles, perms = extract_user_roles_and_permissions(u)
    return UserProfileOut(
        id=u.id,
        username=u.username,
        email=u.email,
        full_name=u.full_name,
        employee_id=u.employee_id,
        phone=u.phone,
        branch_id=u.branch_id,
        branch_name=u.branch.name if u.branch else None,
        is_active=u.is_active,
        is_superuser=u.is_superuser,
        roles=roles,
        permissions=perms,
        last_login_at=u.last_login_at,
    )


@users_router.get("", response_model=PaginatedResponse[UserProfileOut])
def list_users(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: Optional[str] = None,
    branch_id: Optional[int] = None,
    current_user: AuthenticatedUser = Depends(require_permissions("users:read")),
    db: Session = Depends(get_db),
) -> PaginatedResponse[UserProfileOut]:
    stmt = select(User).options(
        joinedload(User.branch),
        joinedload(User.user_roles)
        .joinedload(UserRole.role)
        .joinedload(Role.role_permissions)
        .joinedload(RolePermission.permission),
    )
    if not current_user.has_global_branch_scope:
        stmt = stmt.where(User.branch_id == current_user.branch_id)
    elif branch_id is not None:
        stmt = stmt.where(User.branch_id == branch_id)

    if search:
        like = f"%{search.strip()}%"
        stmt = stmt.where(
            (User.username.ilike(like))
            | (User.full_name.ilike(like))
            | (User.email.ilike(like))
        )

    all_users = db.scalars(stmt.order_by(User.id.asc())).unique().all()
    total = len(all_users)
    start = (page - 1) * page_size
    page_items = all_users[start : start + page_size]
    total_pages = max(1, (total + page_size - 1) // page_size)

    return PaginatedResponse(
        items=[_serialize_user(u) for u in page_items],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@users_router.post("", response_model=UserProfileOut, status_code=201)
def create_user(
    payload: UserCreate,
    current_user: AuthenticatedUser = Depends(require_permissions("users:create")),
    db: Session = Depends(get_db),
) -> UserProfileOut:
    if not current_user.is_super_admin and "Super Admin" in payload.role_names:
        raise AuthorizationError("Only Super Admin can assign the Super Admin role")

    if not current_user.has_global_branch_scope:
        if payload.branch_id and payload.branch_id != current_user.branch_id:
            raise AuthorizationError("Cannot create users for another branch")
        branch_id = current_user.branch_id
    else:
        branch_id = payload.branch_id

    existing = db.scalar(
        select(User).where(
            (User.username == payload.username.strip())
            | (User.email == payload.email.strip().lower())
        )
    )
    if existing:
        raise ConflictError("Username or email already exists")

    user = User(
        username=payload.username.strip(),
        email=payload.email.strip().lower(),
        full_name=payload.full_name.strip(),
        hashed_password=hash_password(payload.password),
        employee_id=payload.employee_id,
        phone=payload.phone,
        branch_id=branch_id,
        is_active=True,
        is_superuser="Super Admin" in payload.role_names,
    )
    db.add(user)
    db.flush()

    roles = db.scalars(select(Role).where(Role.name.in_(payload.role_names))).all()
    if len(roles) != len(set(payload.role_names)):
        raise ResourceNotFoundError("One or more specified roles do not exist")

    for r in roles:
        db.add(
            UserRole(
                user_id=user.id,
                role_id=r.id,
                branch_id=branch_id,
                assigned_by=current_user.id,
            )
        )

    log_audit_event(
        db,
        action="USER_CREATED",
        resource_type="user",
        resource_id=str(user.id),
        user_id=current_user.id,
        username=current_user.username,
        metadata={"created_username": user.username, "roles": payload.role_names},
    )
    db.commit()
    loaded = db.scalars(
        select(User)
        .options(
            joinedload(User.branch),
            joinedload(User.user_roles)
            .joinedload(UserRole.role)
            .joinedload(Role.role_permissions)
            .joinedload(RolePermission.permission),
        )
        .where(User.id == user.id)
    ).unique().first()
    return _serialize_user(loaded)


@users_router.patch("/{user_id}", response_model=UserProfileOut)
def update_user(
    user_id: int,
    payload: UserUpdate,
    current_user: AuthenticatedUser = Depends(require_permissions("users:update")),
    db: Session = Depends(get_db),
) -> UserProfileOut:
    user = db.get(User, user_id)
    if user is None:
        raise ResourceNotFoundError("User not found")

    if user.is_superuser and not current_user.is_super_admin:
        raise AuthorizationError("Cannot modify a Super Admin account")

    if not current_user.has_global_branch_scope and user.branch_id != current_user.branch_id:
        raise AuthorizationError("Cannot modify user from another branch")

    if payload.full_name is not None:
        user.full_name = payload.full_name.strip()
    if payload.email is not None:
        user.email = payload.email.strip().lower()
    if payload.phone is not None:
        user.phone = payload.phone
    if payload.branch_id is not None and current_user.has_global_branch_scope:
        user.branch_id = payload.branch_id
    if payload.is_active is not None:
        if user.id == current_user.id and not payload.is_active:
            raise BusinessRuleViolationError("Cannot deactivate your own account")
        user.is_active = payload.is_active

    if payload.role_names is not None:
        if not current_user.is_super_admin and "Super Admin" in payload.role_names:
            raise AuthorizationError("Only Super Admin can assign Super Admin role")
        roles = db.scalars(select(Role).where(Role.name.in_(payload.role_names))).all()
        if len(roles) != len(set(payload.role_names)):
            raise ResourceNotFoundError("One or more specified roles not found")
        for existing_ur in list(user.user_roles):
            db.delete(existing_ur)
        db.flush()
        for r in roles:
            db.add(
                UserRole(
                    user_id=user.id,
                    role_id=r.id,
                    branch_id=user.branch_id,
                    assigned_by=current_user.id,
                )
            )
        user.is_superuser = "Super Admin" in payload.role_names

    log_audit_event(
        db,
        action="USER_UPDATED",
        resource_type="user",
        resource_id=str(user.id),
        user_id=current_user.id,
        username=current_user.username,
        metadata={"updated_fields": list(payload.model_dump(exclude_unset=True).keys())},
    )
    db.commit()
    loaded = db.scalars(
        select(User)
        .options(
            joinedload(User.branch),
            joinedload(User.user_roles)
            .joinedload(UserRole.role)
            .joinedload(Role.role_permissions)
            .joinedload(RolePermission.permission),
        )
        .where(User.id == user.id)
    ).unique().first()
    return _serialize_user(loaded)


@roles_router.get("", response_model=List[RoleOut])
def list_roles(
    current_user: AuthenticatedUser = Depends(require_permissions("roles:read")),
    db: Session = Depends(get_db),
) -> List[RoleOut]:
    roles = (
        db.scalars(
            select(Role).options(
                joinedload(Role.role_permissions).joinedload(RolePermission.permission)
            )
        )
        .unique()
        .all()
    )
    return [
        RoleOut(
            id=r.id,
            name=r.name,
            slug=r.slug,
            description=r.description,
            is_system=r.is_system,
            permissions=sorted([rp.permission.code for rp in r.role_permissions if rp.permission]),
        )
        for r in roles
    ]


@roles_router.post("", response_model=RoleOut, status_code=201)
def create_role(
    payload: RoleCreate,
    current_user: AuthenticatedUser = Depends(require_permissions("roles:manage")),
    db: Session = Depends(get_db),
) -> RoleOut:
    if db.scalar(select(Role).where((Role.name == payload.name) | (Role.slug == payload.slug))):
        raise ConflictError("Role name or slug already exists")
    role = Role(
        name=payload.name.strip(),
        slug=payload.slug.strip().lower(),
        description=payload.description,
        is_system=False,
    )
    db.add(role)
    db.flush()

    perms = db.scalars(
        select(Permission).where(Permission.code.in_(payload.permission_codes))
    ).all()
    for p in perms:
        db.add(RolePermission(role_id=role.id, permission_id=p.id))

    log_audit_event(
        db,
        action="ROLE_CREATED",
        resource_type="role",
        resource_id=str(role.id),
        user_id=current_user.id,
        username=current_user.username,
        metadata={"role_name": role.name, "permissions": [p.code for p in perms]},
    )
    db.commit()
    return RoleOut(
        id=role.id,
        name=role.name,
        slug=role.slug,
        description=role.description,
        is_system=role.is_system,
        permissions=sorted([p.code for p in perms]),
    )


@roles_router.put("/{role_id}/permissions", response_model=RoleOut)
def update_role_permissions(
    role_id: int,
    payload: RolePermissionsUpdate,
    current_user: AuthenticatedUser = Depends(require_permissions("roles:manage")),
    db: Session = Depends(get_db),
) -> RoleOut:
    role = db.get(Role, role_id)
    if role is None:
        raise ResourceNotFoundError("Role not found")

    if role.name == "Super Admin":
        raise BusinessRuleViolationError("Super Admin permissions cannot be restricted")

    for existing in list(role.role_permissions):
        db.delete(existing)
    db.flush()

    perms = db.scalars(
        select(Permission).where(Permission.code.in_(payload.permission_codes))
    ).all()
    for p in perms:
        db.add(RolePermission(role_id=role.id, permission_id=p.id))

    log_audit_event(
        db,
        action="ROLE_PERMISSIONS_UPDATED",
        resource_type="role",
        resource_id=str(role.id),
        user_id=current_user.id,
        username=current_user.username,
        metadata={"role_name": role.name, "permissions": [p.code for p in perms]},
    )
    db.commit()
    return RoleOut(
        id=role.id,
        name=role.name,
        slug=role.slug,
        description=role.description,
        is_system=role.is_system,
        permissions=sorted([p.code for p in perms]),
    )


@permissions_router.get("", response_model=List[PermissionOut])
def list_permissions(
    current_user: AuthenticatedUser = Depends(require_permissions("permissions:read")),
    db: Session = Depends(get_db),
) -> List[PermissionOut]:
    return db.scalars(select(Permission).order_by(Permission.module, Permission.code)).all()


@branches_router.get("", response_model=List[BranchOut])
def list_branches(
    current_user: AuthenticatedUser = Depends(require_permissions("branches:read")),
    db: Session = Depends(get_db),
) -> List[BranchOut]:
    stmt = select(Branch).order_by(Branch.id)
    if not current_user.has_global_branch_scope and current_user.branch_id is not None:
        stmt = stmt.where(Branch.id == current_user.branch_id)
    return db.scalars(stmt).all()


@branches_router.post("", response_model=BranchOut, status_code=201)
def create_branch(
    payload: BranchCreate,
    current_user: AuthenticatedUser = Depends(require_permissions("branches:manage")),
    db: Session = Depends(get_db),
) -> BranchOut:
    if db.scalar(
        select(Branch).where(
            (Branch.code == payload.code) | (Branch.ifsc_code == payload.ifsc_code)
        )
    ):
        raise ConflictError("Branch code or IFSC code already exists")
    branch = Branch(**payload.model_dump())
    db.add(branch)
    log_audit_event(
        db,
        action="BRANCH_CREATED",
        resource_type="branch",
        resource_id=payload.code,
        user_id=current_user.id,
        username=current_user.username,
    )
    db.commit()
    db.refresh(branch)
    return branch
# PR 025: Implement role-based API authorization
