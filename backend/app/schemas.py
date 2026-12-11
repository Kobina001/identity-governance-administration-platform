
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class DepartmentOut(BaseModel):
    id: int
    name: str

    model_config = ConfigDict(from_attributes=True)


class EmployeeCreate(BaseModel):
    employee_id: str = Field(min_length=3, max_length=50)
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    job_title: Optional[str] = None
    department_id: int
    manager_id: Optional[int] = None
    status: str = "active"


class EmployeeUpdate(BaseModel):
    first_name: Optional[str] = Field(default=None, max_length=100)
    last_name: Optional[str] = Field(default=None, max_length=100)
    email: Optional[EmailStr] = None
    job_title: Optional[str] = None
    department_id: Optional[int] = None
    manager_id: Optional[int] = None
    status: Optional[str] = None


class EmployeeOut(BaseModel):
    id: int
    employee_id: str
    first_name: str
    last_name: str
    email: str
    job_title: Optional[str]
    status: str
    department_id: Optional[int]
    manager_id: Optional[int]
    last_activity_at: Optional[datetime]
    created_at: Optional[datetime]

    model_config = ConfigDict(from_attributes=True)


class EntitlementCreate(BaseModel):
    code: str = Field(min_length=2, max_length=100)
    name: str = Field(min_length=2, max_length=150)
    description: Optional[str] = None
    application: Optional[str] = None
    risk_level: str = "low"


class EntitlementUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    application: Optional[str] = None
    risk_level: Optional[str] = None


class EntitlementOut(BaseModel):
    id: int
    code: str
    name: str
    description: Optional[str]
    application: Optional[str]
    risk_level: Optional[str]

    model_config = ConfigDict(from_attributes=True)


class AccessAssignmentCreate(BaseModel):
    employee_id: int
    entitlement_id: int
    source: str = "manual"


class AccessAssignmentOut(BaseModel):
    id: int
    employee_id: int
    entitlement_id: int
    status: str
    source: Optional[str]
    assigned_at: Optional[datetime]

    model_config = ConfigDict(from_attributes=True)


from pydantic import BaseModel, Field, ConfigDict
from typing import Optional


class AccessRequestCreate(BaseModel):
    employee_id: int
    entitlement_id: int
    justification: str = Field(min_length=15, max_length=1000)


class AccessDecisionCreate(BaseModel):
    reviewer_employee_id: int
    decision: str
    comments: str = Field(min_length=5, max_length=1000)


class AccessRequestOut(BaseModel):
    id: int
    employee_id: int
    entitlement_id: int
    justification: str
    status: str
    requested_at: Optional[object] = None

    model_config = ConfigDict(from_attributes=True)


class ApprovalOut(BaseModel):
    id: int
    request_id: int
    reviewer_name: str
    decision: str
    comments: Optional[str] = None
    decided_at: Optional[object] = None

    model_config = ConfigDict(from_attributes=True)


from datetime import date
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field


class CertificationCreate(BaseModel):
    name: str = Field(min_length=5, max_length=150)
    created_by_employee_id: int
    due_date: Optional[date] = None

class CertificationDecisionCreate(BaseModel):
    reviewer_employee_id: int
    decision: str
    comments: str = Field(min_length=5, max_length=1000)


class CertificationOut(BaseModel):
    id: int
    name: str
    status: str
    created_at: Optional[object] = None
    due_date: Optional[date] = None

    model_config = ConfigDict(from_attributes=True)

