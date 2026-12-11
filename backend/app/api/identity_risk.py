
from datetime import datetime, timedelta
import json

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import (
    Employee,
    Department,
    Entitlement,
    EmployeeEntitlement,
    IdentityRiskFinding,
    AuditLog,
)


router = APIRouter(
    prefix="/api/v1/identity-risk",
    tags=["Identity Risk Management"],
)


PRIVILEGED_ENTITLEMENTS = {
    "USER_ADMIN",
    "SYSTEM_CONFIG",
}


class RiskDecision(BaseModel):
    actor_employee_id: int
    status: str
    resolution_notes: str = Field(min_length=5, max_length=1000)


def write_audit_log(
    db: Session,
    actor: str,
    action: str,
    entity_type: str,
    entity_id: int,
    details: dict,
):
    db.add(
        AuditLog(
            actor=actor,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            details=json.dumps(details, default=str),
        )
    )


def require_iga_reviewer(db: Session, employee_id: int):
    reviewer = db.query(Employee).filter(
        Employee.id == employee_id
    ).first()

    if not reviewer or reviewer.status != "active":
        raise HTTPException(
            status_code=403,
            detail="An active reviewer account is required.",
        )

    permission = (
        db.query(EmployeeEntitlement)
        .join(Entitlement)
        .filter(
            EmployeeEntitlement.employee_id == reviewer.id,
            EmployeeEntitlement.status == "active",
            Entitlement.code == "USER_ACCESS_APPROVE",
        )
        .first()
    )

    if not permission:
        raise HTTPException(
            status_code=403,
            detail="You are not authorized to manage identity risks.",
        )

    return reviewer


def active_assignments(db: Session, employee_id: int):
    return (
        db.query(EmployeeEntitlement, Entitlement)
        .join(
            Entitlement,
            EmployeeEntitlement.entitlement_id == Entitlement.id,
        )
        .filter(
            EmployeeEntitlement.employee_id == employee_id,
            EmployeeEntitlement.status == "active",
        )
        .all()
    )


def employee_identity_details(db: Session, employee: Employee):
    department = None

    if employee.department_id:
        department = db.query(Department).filter(
            Department.id == employee.department_id
        ).first()

    return {
        "id": employee.id,
        "employee_id": employee.employee_id,
        "name": f"{employee.first_name} {employee.last_name}",
        "email": employee.email,
        "job_title": employee.job_title,
        "employment_status": employee.status,
        "department": department.name if department else None,
        "last_activity_at": employee.last_activity_at,
        "created_at": employee.created_at,
    }


def finding_details(db: Session, finding: IdentityRiskFinding):
    employee = db.query(Employee).filter(
        Employee.id == finding.employee_id
    ).first()

    if not employee:
        return None

    try:
        evidence = json.loads(finding.evidence or "{}")
    except (TypeError, json.JSONDecodeError):
        evidence = {}

    return {
        "id": finding.id,
        "rule_code": finding.rule_code,
        "rule_name": finding.rule_name,
        "category": finding.category,
        "severity": finding.severity,
        "description": finding.description,
        "evidence": evidence,
        "employee": employee_identity_details(db, employee),
        "status": finding.status,
        "detected_at": finding.detected_at,
        "last_detected_at": finding.last_detected_at,
        "resolved_at": finding.resolved_at,
        "resolution_notes": finding.resolution_notes,
    }


def add_risk(
    detected,
    employee,
    rule_code,
    rule_name,
    category,
    severity,
    description,
    evidence,
):
    detected.append({
        "employee_id": employee.id,
        "rule_code": rule_code,
        "rule_name": rule_name,
        "category": category,
        "severity": severity,
        "description": description,
        "evidence": evidence,
    })


def evaluate_employee(db: Session, employee: Employee):
    detected = []
    assignments = active_assignments(db, employee.id)

    entitlement_codes = sorted({
        entitlement.code
        for _, entitlement in assignments
    })

    active_count = len(assignments)

    # RISK-001: Terminated employee with active access.
    if employee.status.lower() == "terminated" and active_count > 0:
        add_risk(
            detected,
            employee,
            "RISK-001",
            "Terminated Employee Retains Active Access",
            "employment_status",
            "critical",
            "A terminated employee still has active entitlement assignments.",
            {
                "active_entitlement_count": active_count,
                "entitlements": entitlement_codes,
            },
        )

    # RISK-002: Inactive employee with active access.
    if employee.status.lower() == "inactive" and active_count > 0:
        add_risk(
            detected,
            employee,
            "RISK-002",
            "Inactive Employee Retains Active Access",
            "employment_status",
            "high",
            "An inactive employee still has active entitlement assignments.",
            {
                "active_entitlement_count": active_count,
                "entitlements": entitlement_codes,
            },
        )

    # RISK-003: Dormant active identity.
    if employee.status.lower() == "active" and active_count > 0:
        now = datetime.utcnow()
        activity = employee.last_activity_at
        created = employee.created_at

        dormant = False
        dormancy_reason = None

        if activity is not None:
            # Remove timezone information for comparison if present.
            if activity.tzinfo is not None:
                activity = activity.replace(tzinfo=None)

            if activity <= now - timedelta(days=90):
                dormant = True
                dormancy_reason = "No recorded activity for 90 or more days."
        elif created is not None:
            if created.tzinfo is not None:
                created = created.replace(tzinfo=None)

            if created <= now - timedelta(days=30):
                dormant = True
                dormancy_reason = (
                    "No activity has been recorded, and the account "
                    "was created at least 30 days ago."
                )

        if dormant:
            add_risk(
                detected,
                employee,
                "RISK-003",
                "Dormant Identity With Active Access",
                "account_activity",
                "medium",
                "An active identity has not recorded recent activity "
                "but still holds active access.",
                {
                    "last_activity_at": employee.last_activity_at,
                    "created_at": employee.created_at,
                    "active_entitlement_count": active_count,
                    "reason": dormancy_reason,
                },
            )

    # RISK-004: Sensitive administration outside IT.
    department = None

    if employee.department_id:
        department = db.query(Department).filter(
            Department.id == employee.department_id
        ).first()

    department_name = department.name if department else None

    sensitive_codes = sorted(
        set(entitlement_codes).intersection(PRIVILEGED_ENTITLEMENTS)
    )

    if (
        sensitive_codes
        and department_name
        and department_name.strip().lower() != "information technology"
        and department_name.strip().lower() != "it"
    ):
        add_risk(
            detected,
            employee,
            "RISK-004",
            "Sensitive Administrative Access Outside IT",
            "privileged_access",
            "high",
            "An employee outside the IT department holds sensitive "
            "administrative entitlements.",
            {
                "department": department_name,
                "sensitive_entitlements": sensitive_codes,
            },
        )

    # RISK-005: Excessive number of active entitlements.
    if active_count >= 8:
        add_risk(
            detected,
            employee,
            "RISK-005",
            "Excessive Active Entitlements",
            "excessive_access",
            "medium",
            "The employee holds eight or more active entitlements. "
            "Review whether all permissions remain necessary.",
            {
                "active_entitlement_count": active_count,
                "threshold": 8,
                "entitlements": entitlement_codes,
            },
        )

    # RISK-006: Access without an assigned department.
    if employee.department_id is None and active_count > 0:
        add_risk(
            detected,
            employee,
            "RISK-006",
            "Identity Has Access Without Department Assignment",
            "identity_data_quality",
            "high",
            "The employee has active access but no department is "
            "recorded in the identity repository.",
            {
                "active_entitlement_count": active_count,
                "entitlements": entitlement_codes,
            },
        )

    return detected


@router.post("/scan")
def run_identity_risk_scan(
    actor_employee_id: int,
    db: Session = Depends(get_db),
):
    actor = require_iga_reviewer(db, actor_employee_id)

    employees = db.query(Employee).all()

    new_findings = 0
    refreshed_findings = 0
    reopened_findings = 0
    total_detected = 0

    for employee in employees:
        employee_risks = evaluate_employee(db, employee)

        for risk in employee_risks:
            total_detected += 1

            finding = db.query(IdentityRiskFinding).filter(
                IdentityRiskFinding.rule_code == risk["rule_code"],
                IdentityRiskFinding.employee_id == risk["employee_id"],
            ).first()

            now = datetime.utcnow()

            if finding:
                finding.rule_name = risk["rule_name"]
                finding.category = risk["category"]
                finding.severity = risk["severity"]
                finding.description = risk["description"]
                finding.evidence = json.dumps(
                    risk["evidence"],
                    default=str,
                )
                finding.last_detected_at = now

                if finding.status == "resolved":
                    finding.status = "open"
                    finding.resolved_at = None
                    finding.resolution_notes = None
                    reopened_findings += 1
                else:
                    refreshed_findings += 1
            else:
                finding = IdentityRiskFinding(
                    rule_code=risk["rule_code"],
                    rule_name=risk["rule_name"],
                    category=risk["category"],
                    severity=risk["severity"],
                    employee_id=risk["employee_id"],
                    description=risk["description"],
                    evidence=json.dumps(
                        risk["evidence"],
                        default=str,
                    ),
                    status="open",
                    detected_at=now,
                    last_detected_at=now,
                )

                db.add(finding)
                new_findings += 1

    write_audit_log(
        db,
        f"{actor.first_name} {actor.last_name}",
        "IDENTITY_RISK_SCAN_COMPLETED",
        "IdentityRiskFinding",
        0,
        {
            "employees_evaluated": len(employees),
            "findings_detected": total_detected,
            "new_findings": new_findings,
            "refreshed_findings": refreshed_findings,
            "reopened_findings": reopened_findings,
        },
    )

    db.commit()

    return {
        "message": "Identity risk scan completed.",
        "employees_evaluated": len(employees),
        "findings_detected": total_detected,
        "new_findings": new_findings,
        "refreshed_findings": refreshed_findings,
        "reopened_findings": reopened_findings,
    }


@router.get("/findings")
def list_identity_risk_findings(
    severity: str | None = Query(default=None),
    status: str | None = Query(default=None),
    category: str | None = Query(default=None),
    employee_id: int | None = Query(default=None),
    db: Session = Depends(get_db),
):
    query = db.query(IdentityRiskFinding)

    if severity:
        query = query.filter(
            IdentityRiskFinding.severity == severity.lower()
        )

    if status:
        query = query.filter(
            IdentityRiskFinding.status == status.lower()
        )

    if category:
        query = query.filter(
            IdentityRiskFinding.category == category.lower()
        )

    if employee_id:
        query = query.filter(
            IdentityRiskFinding.employee_id == employee_id
        )

    findings = query.order_by(
        IdentityRiskFinding.last_detected_at.desc()
    ).all()

    results = []

    for finding in findings:
        details = finding_details(db, finding)
        if details:
            results.append(details)

    return results


@router.get("/findings/{finding_id}")
def get_identity_risk_finding(
    finding_id: int,
    db: Session = Depends(get_db),
):
    finding = db.query(IdentityRiskFinding).filter(
        IdentityRiskFinding.id == finding_id
    ).first()

    if not finding:
        raise HTTPException(
            status_code=404,
            detail="Identity risk finding not found.",
        )

    return finding_details(db, finding)


@router.patch("/findings/{finding_id}/decision")
def update_identity_risk_decision(
    finding_id: int,
    payload: RiskDecision,
    db: Session = Depends(get_db),
):
    actor = require_iga_reviewer(db, payload.actor_employee_id)

    allowed_statuses = {
        "under_review",
        "resolved",
        "accepted_risk",
    }

    new_status = payload.status.lower()

    if new_status not in allowed_statuses:
        raise HTTPException(
            status_code=400,
            detail=(
                "Status must be under_review, resolved, "
                "or accepted_risk."
            ),
        )

    finding = db.query(IdentityRiskFinding).filter(
        IdentityRiskFinding.id == finding_id
    ).with_for_update().first()

    if not finding:
        raise HTTPException(
            status_code=404,
            detail="Identity risk finding not found.",
        )

    if finding.status == "open" and new_status == "under_review":
        pass
    elif finding.status == "under_review" and new_status in (
        "resolved",
        "accepted_risk",
    ):
        pass
    elif finding.status == new_status:
        raise HTTPException(
            status_code=409,
            detail="The finding already has this status.",
        )
    else:
        raise HTTPException(
            status_code=400,
            detail=(
                f"Cannot change finding from {finding.status} "
                f"to {new_status}."
            ),
        )

    previous_status = finding.status
    finding.status = new_status
    finding.resolution_notes = payload.resolution_notes

    if new_status in ("resolved", "accepted_risk"):
        finding.resolved_at = datetime.utcnow()
    else:
        finding.resolved_at = None

    write_audit_log(
        db,
        f"{actor.first_name} {actor.last_name}",
        "IDENTITY_RISK_DECISION_UPDATED",
        "IdentityRiskFinding",
        finding.id,
        {
            "rule_code": finding.rule_code,
            "employee_id": finding.employee_id,
            "previous_status": previous_status,
            "new_status": new_status,
            "resolution_notes": payload.resolution_notes,
        },
    )

    db.commit()
    db.refresh(finding)

    return finding_details(db, finding)


@router.get("/summary")
def identity_risk_summary(
    db: Session = Depends(get_db),
):
    findings = db.query(IdentityRiskFinding).all()

    active_findings = [
        finding for finding in findings
        if finding.status in ("open", "under_review")
    ]

    return {
        "total_findings": len(findings),
        "open_findings": sum(
            1 for item in findings if item.status == "open"
        ),
        "under_review": sum(
            1 for item in findings if item.status == "under_review"
        ),
        "resolved": sum(
            1 for item in findings if item.status == "resolved"
        ),
        "accepted_risk": sum(
            1 for item in findings if item.status == "accepted_risk"
        ),
        "critical": sum(
            1 for item in active_findings if item.severity == "critical"
        ),
        "high": sum(
            1 for item in active_findings if item.severity == "high"
        ),
        "medium": sum(
            1 for item in active_findings if item.severity == "medium"
        ),
        "low": sum(
            1 for item in active_findings if item.severity == "low"
        ),
        "affected_employees": len({
            item.employee_id for item in active_findings
        }),
    }


@router.get("/report")
def identity_risk_report(
    db: Session = Depends(get_db),
):
    findings = db.query(IdentityRiskFinding).order_by(
        IdentityRiskFinding.severity,
        IdentityRiskFinding.last_detected_at.desc(),
    ).all()

    results = []

    for finding in findings:
        details = finding_details(db, finding)
        if details:
            results.append(details)

    return {
        "report_title": "Enterprise Identity Risk Assessment",
        "generated_at": datetime.utcnow(),
        "total_findings": len(results),
        "open_findings": sum(
            1 for item in results if item["status"] == "open"
        ),
        "under_review": sum(
            1 for item in results if item["status"] == "under_review"
        ),
        "resolved": sum(
            1 for item in results if item["status"] == "resolved"
        ),
        "accepted_risk": sum(
            1 for item in results if item["status"] == "accepted_risk"
        ),
        "findings": results,
    }
