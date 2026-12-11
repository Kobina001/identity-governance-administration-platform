
from datetime import datetime
import json

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session, joinedload

from ..database import get_db
from ..models import (
    Employee,
    Entitlement,
    EmployeeEntitlement,
    SodRule,
    SodFinding,
    AuditLog,
)


router = APIRouter(
    prefix="/api/v1/sod",
    tags=["Segregation of Duties"],
)


DEFAULT_RULES = [
    {
        "code": "SOD-001",
        "name": "Payment Creation and Approval Conflict",
        "description": (
            "An employee must not both create and approve payments. "
            "This combination could allow unauthorized payments "
            "to be initiated and approved by the same person."
        ),
        "entitlement_a": "PAYMENT_CREATE",
        "entitlement_b": "PAYMENT_APPROVE",
        "severity": "critical",
    },
    {
        "code": "SOD-002",
        "name": "User Administration and Access Approval Conflict",
        "description": (
            "An employee who administers user accounts should not "
            "also approve access requests. This could allow the "
            "employee to create access and approve that access."
        ),
        "entitlement_a": "USER_ADMIN",
        "entitlement_b": "USER_ACCESS_APPROVE",
        "severity": "high",
    },
    {
        "code": "SOD-003",
        "name": "Vendor Creation and Approval Conflict",
        "description": (
            "An employee must not both create and approve vendors. "
            "Separating these responsibilities reduces the risk "
            "of fraudulent vendor records."
        ),
        "entitlement_a": "VENDOR_CREATE",
        "entitlement_b": "VENDOR_APPROVE",
        "severity": "high",
    },
]


class FindingStatusUpdate(BaseModel):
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
            detail="The employee is not authorized to manage SoD findings.",
        )

    return reviewer


def finding_details(db: Session, finding: SodFinding):
    rule = db.query(SodRule).filter(
        SodRule.id == finding.rule_id
    ).first()

    employee = db.query(Employee).filter(
        Employee.id == finding.employee_id
    ).first()

    if not rule or not employee:
        return None

    entitlement_a = db.query(Entitlement).filter(
        Entitlement.id == rule.entitlement_a_id
    ).first()

    entitlement_b = db.query(Entitlement).filter(
        Entitlement.id == rule.entitlement_b_id
    ).first()

    return {
        "id": finding.id,
        "rule": {
            "id": rule.id,
            "code": rule.code,
            "name": rule.name,
            "severity": rule.severity,
            "description": rule.description,
        },
        "employee": {
            "id": employee.id,
            "employee_id": employee.employee_id,
            "name": f"{employee.first_name} {employee.last_name}",
            "email": employee.email,
            "job_title": employee.job_title,
            "department_id": employee.department_id,
            "employment_status": employee.status,
        },
        "conflicting_entitlements": [
            {
                "code": entitlement_a.code,
                "name": entitlement_a.name,
                "application": entitlement_a.application,
            } if entitlement_a else None,
            {
                "code": entitlement_b.code,
                "name": entitlement_b.name,
                "application": entitlement_b.application,
            } if entitlement_b else None,
        ],
        "status": finding.status,
        "first_detected_at": finding.first_detected_at,
        "last_detected_at": finding.last_detected_at,
        "resolved_at": finding.resolved_at,
        "resolution_notes": finding.resolution_notes,
    }


@router.post("/rules/initialize")
def initialize_default_rules(
    actor_employee_id: int,
    db: Session = Depends(get_db),
):
    actor = require_iga_reviewer(db, actor_employee_id)

    created = []
    existing = []

    for item in DEFAULT_RULES:
        current = db.query(SodRule).filter(
            SodRule.code == item["code"]
        ).first()

        if current:
            existing.append(item["code"])
            continue

        entitlement_a = db.query(Entitlement).filter(
            Entitlement.code == item["entitlement_a"]
        ).first()

        entitlement_b = db.query(Entitlement).filter(
            Entitlement.code == item["entitlement_b"]
        ).first()

        if not entitlement_a or not entitlement_b:
            raise HTTPException(
                status_code=400,
                detail=(
                    f"Cannot initialize {item['code']}. "
                    "One or both required entitlements are missing."
                ),
            )

        rule = SodRule(
            code=item["code"],
            name=item["name"],
            description=item["description"],
            entitlement_a_id=entitlement_a.id,
            entitlement_b_id=entitlement_b.id,
            severity=item["severity"],
            active=True,
        )

        db.add(rule)
        created.append(item["code"])

    write_audit_log(
        db,
        f"{actor.first_name} {actor.last_name}",
        "SOD_RULES_INITIALIZED",
        "SodRule",
        0,
        {
            "created_rules": created,
            "existing_rules": existing,
        },
    )

    db.commit()

    return {
        "message": "Default SoD rules initialized.",
        "created": created,
        "already_existing": existing,
    }


@router.get("/rules")
def list_sod_rules(
    db: Session = Depends(get_db),
):
    rules = db.query(SodRule).order_by(SodRule.code).all()

    results = []

    for rule in rules:
        entitlement_a = db.query(Entitlement).filter(
            Entitlement.id == rule.entitlement_a_id
        ).first()

        entitlement_b = db.query(Entitlement).filter(
            Entitlement.id == rule.entitlement_b_id
        ).first()

        results.append({
            "id": rule.id,
            "code": rule.code,
            "name": rule.name,
            "description": rule.description,
            "severity": rule.severity,
            "active": rule.active,
            "entitlement_a": (
                entitlement_a.code if entitlement_a else None
            ),
            "entitlement_b": (
                entitlement_b.code if entitlement_b else None
            ),
        })

    return results


@router.post("/scan")
def run_sod_scan(
    actor_employee_id: int,
    db: Session = Depends(get_db),
):
    actor = require_iga_reviewer(db, actor_employee_id)

    rules = db.query(SodRule).filter(
        SodRule.active.is_(True)
    ).all()

    if not rules:
        raise HTTPException(
            status_code=400,
            detail="No active SoD rules exist. Initialize the rules first.",
        )

    new_findings = 0
    refreshed_findings = 0
    detected_this_scan = []

    for rule in rules:
        assignments_a = (
            db.query(EmployeeEntitlement.employee_id)
            .filter(
                EmployeeEntitlement.entitlement_id == rule.entitlement_a_id,
                EmployeeEntitlement.status == "active",
            )
            .all()
        )

        assignments_b = (
            db.query(EmployeeEntitlement.employee_id)
            .filter(
                EmployeeEntitlement.entitlement_id == rule.entitlement_b_id,
                EmployeeEntitlement.status == "active",
            )
            .all()
        )

        employees_a = {row[0] for row in assignments_a}
        employees_b = {row[0] for row in assignments_b}

        conflicting_employee_ids = employees_a.intersection(employees_b)

        for employee_id in conflicting_employee_ids:
            existing = db.query(SodFinding).filter(
                SodFinding.rule_id == rule.id,
                SodFinding.employee_id == employee_id,
            ).first()

            now = datetime.utcnow()

            if existing:
                existing.last_detected_at = now

                # A conflict that reappears after resolution
                # must become an open finding again.
                if existing.status in ("resolved", "accepted_risk"):
                    existing.status = "open"
                    existing.resolved_at = None
                    existing.resolution_notes = None

                refreshed_findings += 1
                finding = existing
            else:
                finding = SodFinding(
                    rule_id=rule.id,
                    employee_id=employee_id,
                    status="open",
                    first_detected_at=now,
                    last_detected_at=now,
                )
                db.add(finding)
                db.flush()
                new_findings += 1

            detected_this_scan.append(finding.id)

    write_audit_log(
        db,
        f"{actor.first_name} {actor.last_name}",
        "SOD_SCAN_COMPLETED",
        "SodFinding",
        0,
        {
            "active_rules_evaluated": len(rules),
            "new_findings": new_findings,
            "refreshed_findings": refreshed_findings,
            "findings_detected": len(detected_this_scan),
        },
    )

    db.commit()

    return {
        "message": "SoD scan completed.",
        "rules_evaluated": len(rules),
        "new_findings": new_findings,
        "refreshed_findings": refreshed_findings,
        "findings_detected": len(detected_this_scan),
    }


@router.get("/findings")
def list_sod_findings(
    severity: str | None = Query(default=None),
    status: str | None = Query(default=None),
    employee_id: int | None = Query(default=None),
    db: Session = Depends(get_db),
):
    query = (
        db.query(SodFinding)
        .join(SodRule, SodFinding.rule_id == SodRule.id)
    )

    if severity:
        query = query.filter(SodRule.severity == severity.lower())

    if status:
        query = query.filter(SodFinding.status == status.lower())

    if employee_id:
        query = query.filter(SodFinding.employee_id == employee_id)

    findings = query.order_by(
        SodFinding.first_detected_at.desc()
    ).all()

    results = []

    for finding in findings:
        details = finding_details(db, finding)
        if details is not None:
            results.append(details)

    return results


@router.get("/findings/{finding_id}")
def get_sod_finding(
    finding_id: int,
    db: Session = Depends(get_db),
):
    finding = db.query(SodFinding).filter(
        SodFinding.id == finding_id
    ).first()

    if not finding:
        raise HTTPException(status_code=404, detail="Finding not found.")

    return finding_details(db, finding)


@router.patch("/findings/{finding_id}/status")
def update_sod_finding_status(
    finding_id: int,
    payload: FindingStatusUpdate,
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

    finding = db.query(SodFinding).filter(
        SodFinding.id == finding_id
    ).with_for_update().first()

    if not finding:
        raise HTTPException(status_code=404, detail="Finding not found.")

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
                f"Cannot change a finding from {finding.status} "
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
        "SOD_FINDING_STATUS_UPDATED",
        "SodFinding",
        finding.id,
        {
            "previous_status": previous_status,
            "new_status": new_status,
            "employee_id": finding.employee_id,
            "rule_id": finding.rule_id,
            "resolution_notes": payload.resolution_notes,
        },
    )

    db.commit()
    db.refresh(finding)

    return finding_details(db, finding)


@router.get("/summary")
def sod_summary(
    db: Session = Depends(get_db),
):
    rows = (
        db.query(SodFinding, SodRule.severity)
        .join(SodRule, SodFinding.rule_id == SodRule.id)
        .all()
    )

    open_rows = [
        (finding, severity)
        for finding, severity in rows
        if finding.status in ("open", "under_review")
    ]

    return {
        "total_findings": len(rows),
        "open_findings": sum(
            1 for finding, _ in open_rows
            if finding.status == "open"
        ),
        "under_review": sum(
            1 for finding, _ in open_rows
            if finding.status == "under_review"
        ),
        "resolved": sum(
            1 for finding, _ in rows
            if finding.status == "resolved"
        ),
        "accepted_risk": sum(
            1 for finding, _ in rows
            if finding.status == "accepted_risk"
        ),
        "critical": sum(
            1 for _, severity in open_rows
            if severity == "critical"
        ),
        "high": sum(
            1 for _, severity in open_rows
            if severity == "high"
        ),
        "affected_employees": len({
            finding.employee_id for finding, _ in open_rows
        }),
    }

@router.get("/report")
def sod_report(
    db: Session = Depends(get_db),
):
    rows = (
        db.query(SodFinding, SodRule)
        .join(SodRule, SodFinding.rule_id == SodRule.id)
        .order_by(SodRule.severity, SodFinding.first_detected_at)
        .all()
    )

    recommendations = {
        "SOD-001": (
            "Separate payment initiation and payment approval. "
            "Remove one of the conflicting entitlements or introduce "
            "an independently enforced approval control."
        ),
        "SOD-002": (
            "Separate user administration from access approval. "
            "Ensure account administrators cannot approve their own "
            "or other users' access grants."
        ),
        "SOD-003": (
            "Separate vendor creation from vendor approval. "
            "Require an independent reviewer to approve new vendor records."
        ),
    }

    report_items = []

    for finding, rule in rows:
        employee = db.query(Employee).filter(
            Employee.id == finding.employee_id
        ).first()

        if not employee:
            continue

        report_items.append({
            "finding_id": finding.id,
            "rule_code": rule.code,
            "rule_name": rule.name,
            "severity": rule.severity,
            "employee_id": employee.employee_id,
            "employee_name": (
                f"{employee.first_name} {employee.last_name}"
            ),
            "department_id": employee.department_id,
            "employment_status": employee.status,
            "finding_status": finding.status,
            "first_detected_at": finding.first_detected_at,
            "last_detected_at": finding.last_detected_at,
            "recommendation": recommendations.get(
                rule.code,
                "Review the conflicting entitlements and determine "
                "an appropriate access separation or compensating control."
            ),
            "resolution_notes": finding.resolution_notes,
        })

    return {
        "report_title": "Enterprise Segregation of Duties Report",
        "generated_at": datetime.utcnow(),
        "total_findings": len(report_items),
        "open_findings": sum(
            1 for item in report_items
            if item["finding_status"] == "open"
        ),
        "under_review": sum(
            1 for item in report_items
            if item["finding_status"] == "under_review"
        ),
        "resolved": sum(
            1 for item in report_items
            if item["finding_status"] == "resolved"
        ),
        "accepted_risk": sum(
            1 for item in report_items
            if item["finding_status"] == "accepted_risk"
        ),
        "findings": report_items,
    }