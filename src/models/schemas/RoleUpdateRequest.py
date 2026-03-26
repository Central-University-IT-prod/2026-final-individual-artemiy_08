from pydantic import BaseModel, EmailStr, Field
from enum import Enum


class UserRole(str, Enum):
    admin = "ADMIN"
    experimenter = "EXPERIMENTER"
    approver = "APPROVER"
    viewer = "VIEWER"


class RoleUpdateRequest(BaseModel):
    role: UserRole = Field(...)
