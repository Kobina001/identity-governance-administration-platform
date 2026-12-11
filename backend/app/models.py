
from datetime import datetime

from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    DateTime,
    Date,
    Boolean,
    ForeignKey,
    UniqueConstraint
)

from .database import Base


class Department(Base):
    __tablename__ = "departments"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, nullable=False)


class Employee(Base):
    __tablename__ = "employees"

    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(String(50), unique=True, nullable=False)
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    email = Column(String(255), unique=True, nullable=False)
    job_title = Column(String(150))
    status = Column(String(30), default="active", nullable=False)
    department_id = Column(Integer, ForeignKey("departments.id"))
    manager_id = Column(Integer, ForeignKey("employees.id"), nullable=True)
    last_activity_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class Entitlement(Base):
    __tablename__ = "entitlements"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(100), unique=True, nullable=False)
    name = Column(String(150), nullable=False)
    description = Column(Text)
    application = Column(String(150))
    risk_level = Column(String(30), default="low")
    created_at = Column(DateTime, default=datetime.utcnow)


class EmployeeEntitlement(Base):
    __tablename__ = "employee_entitlements"

    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(Integer, ForeignKey("employees.id"), nullable=False)
    entitlement_id = Column(Integer, ForeignKey("entitlements.id"), nullable=False)
    status = Column(String(30), default="active")
    source = Column(String(100), default="manual")
    assigned_at = Column(DateTime, default=datetime.utcnow)

    __table_args__ = (
        UniqueConstraint(
            "employee_id",
            "entitlement_id",
            name="uq_employee_entitlement"
        ),
    )


class AccessRequest(Base):
    __tablename__ = "access_requests"

    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(Integer, ForeignKey("employees.id"), nullable=False)
    entitlement_id = Column(Integer, ForeignKey("entitlements.id"), nullable=False)
    justification = Column(Text, nullable=False)
    status = Column(String(30), default="pending")
    requested_at = Column(DateTime, default=datetime.utcnow)


class Approval(Base):
    __tablename__ = "approvals"

    id = Column(Integer, primary_key=True, index=True)
    request_id = Column(Integer, ForeignKey("access_requests.id"), nullable=False)
    reviewer_name = Column(String(150), nullable=False)
    decision = Column(String(30), nullable=False)
    comments = Column(Text)
    decided_at = Column(DateTime, default=datetime.utcnow)


class SodRule(Base):
    __tablename__ = "sod_rules"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(50), unique=True, nullable=False)
    name = Column(String(150), nullable=False)
    description = Column(Text)
    entitlement_a_id = Column(Integer, ForeignKey("entitlements.id"), nullable=False)
    entitlement_b_id = Column(Integer, ForeignKey("entitlements.id"), nullable=False)
    severity = Column(String(30), default="high")
    active = Column(Boolean, default=True)


class Certification(Base):
    __tablename__ = "certifications"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(150), nullable=False)
    status = Column(String(30), default="draft")
    created_at = Column(DateTime, default=datetime.utcnow)
    due_date = Column(Date, nullable=True)


class CertificationDecision(Base):
    __tablename__ = "certification_decisions"

    id = Column(Integer, primary_key=True, index=True)
    certification_id = Column(
        Integer,
        ForeignKey("certifications.id"),
        nullable=False
    )
    employee_id = Column(Integer, ForeignKey("employees.id"), nullable=False)
    entitlement_id = Column(Integer, ForeignKey("entitlements.id"), nullable=False)
    reviewer_name = Column(String(150))
    decision = Column(String(30), default="pending")
    comments = Column(Text)
    reviewed_at = Column(DateTime, nullable=True)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    actor = Column(String(150), nullable=False)
    action = Column(String(100), nullable=False)
    entity_type = Column(String(100), nullable=False)
    entity_id = Column(String(100))
    details = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)


class SodFinding(Base):
    __tablename__ = "sod_findings"

    __table_args__ = (
        UniqueConstraint(
            "rule_id",
            "employee_id",
            name="uq_sod_finding_rule_employee"
        ),
    )

    id = Column(Integer, primary_key=True, index=True)

    rule_id = Column(
        Integer,
        ForeignKey("sod_rules.id"),
        nullable=False
    )

    employee_id = Column(
        Integer,
        ForeignKey("employees.id"),
        nullable=False
    )

    status = Column(
        String,
        nullable=False,
        default="open"
    )

    first_detected_at = Column(
        DateTime,
        nullable=False,
        default=datetime.utcnow
    )

    last_detected_at = Column(
        DateTime,
        nullable=False,
        default=datetime.utcnow
    )

    resolved_at = Column(DateTime, nullable=True)

    resolution_notes = Column(Text, nullable=True)


class IdentityRiskFinding(Base):
    __tablename__ = "identity_risk_findings"

    __table_args__ = (
        UniqueConstraint(
            "rule_code",
            "employee_id",
            name="uq_identity_risk_rule_employee"
        ),
    )

    id = Column(Integer, primary_key=True, index=True)

    rule_code = Column(String, nullable=False, index=True)
    rule_name = Column(String, nullable=False)
    category = Column(String, nullable=False)
    severity = Column(String, nullable=False)

    employee_id = Column(
        Integer,
        ForeignKey("employees.id"),
        nullable=False,
        index=True
    )

    description = Column(Text, nullable=False)
    evidence = Column(Text, nullable=True)

    status = Column(
        String,
        nullable=False,
        default="open",
        index=True
    )

    detected_at = Column(
        DateTime,
        nullable=False,
        default=datetime.utcnow
    )

    last_detected_at = Column(
        DateTime,
        nullable=False,
        default=datetime.utcnow
    )

    resolved_at = Column(DateTime, nullable=True)

    resolution_notes = Column(Text, nullable=True)
