"""Authentication, user management, RBAC role, and branch Pydantic schemas."""

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, EmailStr, Field


class LoginRequest(BaseModel):
    username: str = Field(..., min_length=2, max_length=64)
    password: str = Field(..., min_length=1, max_length=128)


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user: "UserProfileOut"


class RefreshTokenRequest(BaseModel):
    refresh_token: str


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ForgotPasswordResponse(BaseModel):
    message: str
    reset_token_preview: Optional[str] = None  # Only populated in non-production dev/test


class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str = Field(..., min_length=8, max_length=128)


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str = Field(..., min_length=8, max_length=128)


class BranchCreate(BaseModel):
    code: str = Field(..., min_length=2, max_length=20)
    name: str = Field(..., min_length=2, max_length=150)
    city: str = Field(..., min_length=2, max_length=100)
    state: str = Field(..., min_length=2, max_length=100)
    region: str = Field(default="West", max_length=80)
    ifsc_code: str = Field(..., min_length=4, max_length=20)
    address: Optional[str] = None
    phone: Optional[str] = None


class BranchOut(BaseModel):
    id: int
    code: str
    name: str
    city: str
    state: str
    region: str
    ifsc_code: str
    address: Optional[str] = None
    phone: Optional[str] = None
    is_active: bool

    model_config = {"from_attributes": True}


class PermissionOut(BaseModel):
    id: int
    code: str
    module: str
    action: str
    description: Optional[str] = None

    model_config = {"from_attributes": True}


class RoleOut(BaseModel):
    id: int
    name: str
    slug: str
    description: Optional[str] = None
    is_system: bool
    permissions: List[str] = []

    model_config = {"from_attributes": True}


class RoleCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=80)
    slug: str = Field(..., min_length=2, max_length=80)
    description: Optional[str] = None
    permission_codes: List[str] = []


class RolePermissionsUpdate(BaseModel):
    permission_codes: List[str]


class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=64)
    email: EmailStr
    full_name: str = Field(..., min_length=2, max_length=150)
    password: str = Field(..., min_length=8, max_length=128)
    employee_id: Optional[str] = None
    phone: Optional[str] = None
    branch_id: Optional[int] = None
    role_names: List[str] = Field(..., min_length=1)


class UserUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=150)
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    branch_id: Optional[int] = None
    is_active: Optional[bool] = None
    role_names: Optional[List[str]] = None


class UserProfileOut(BaseModel):
    id: int
    username: str
    email: str
    full_name: str
    employee_id: Optional[str] = None
    phone: Optional[str] = None
    branch_id: Optional[int] = None
    branch_name: Optional[str] = None
    is_active: bool
    is_superuser: bool
    roles: List[str] = []
    permissions: List[str] = []
    last_login_at: Optional[datetime] = None

    model_config = {"from_attributes": True}
# PR 013: Add user registration API
