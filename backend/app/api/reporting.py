
from collections import Counter
from datetime import datetime
from io import StringIO
import csv

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import (
    Department,
    Employee,
    Entitlement,
    EmployeeEntitlement,
    AccessRequest,
    Approval,
    SodRule,
    Certification,
    CertificationDecision,
    AuditLog,
    IdentityRiskFinding,
)

router = APIRouter(
    prefix="/api/v1/reports",
    tags=["Enterprise Reporting and Analytics"],
)


def count_by(items, key):
    return dict(Counter(str(key(item) or "unknown") for item in items))


def department_name(db, department_id):
    if not department_id:
        return "Unassigned"
    department = db.query(Department).filter(
        Department.id == department_id
    ).first()
    return department.name if department else "Unknown"


def get_active_assignments(db):
    return db.query(EmployeeEntitlement).filter(
        EmployeeEntitlement.status == "active"
    ).all()


def get_sod_conflicts(db, assignments=None):
    """
    Calculate current SoD conflicts from active assignments and
    active SoD rules. This is a live calculation, not a stored finding.
    """
    assignments = assignments if assignments is not None else get_active_assignments(db)

    rules = db.query(SodRule).filter(SodRule.active == True).all()

    employee_entitlements = {}
    for assignment in assignments:
        employee_entitlements.setdefault(
            assignment.employee_id, set()
        ).add(assignment.entitlement_id)

    conflicts = []

    for rule in rules:
        for employee_id, entitlement_ids in employee_entitlements.items():
            if (
                rule.entitlement_a_id in entitlement_ids
                and rule.entitlement_b_id in entitlement_ids
            ):
                employee = db.query(Employee).filter(
                    Employee.id == employee_id
                ).first()

                conflicts.append({
                    "employee_id": employee_id,
                    "employee_number": employee.employee_id if employee else None,
                    "employee_name": (
                        f"{employee.first_name} {employee.last_name}"
                        if employee else "Unknown"
                    ),
                    "rule_code": rule.code,
                    "rule_name": rule.name,
                    "severity": rule.severity,
                })

    return conflicts


@router.get("/dashboard")
def dashboard_report(db: Session = Depends(get_db)):
    employees = db.query(Employee).all()
    entitlements = db.query(Entitlement).all()
    assignments = get_active_assignments(db)
    requests = db.query(AccessRequest).all()
    campaigns = db.query(Certification).all()
    risks = db.query(IdentityRiskFinding).all()
    audit_events = db.query(AuditLog).all()

    active_employees = [
        employee for employee in employees
        if employee.status == "active"
    ]

    pending_requests = [
        request for request in requests
        if request.status == "pending"
    ]

    open_risks = [
        finding for finding in risks
        if finding.status in ("open", "under_review")
    ]

    conflicts = get_sod_conflicts(db, assignments)

    return {
        "generated_at": datetime.utcnow().isoformat(),
        "identities": {
            "total": len(employees),
            "active": len(active_employees),
            "inactive": sum(e.status == "inactive" for e in employees),
            "terminated": sum(e.status == "terminated" for e in employees),
        },
        "access": {
            "total_entitlements": len(entitlements),
            "active_assignments": len(assignments),
            "high_or_critical_entitlements": sum(
                e.risk_level in ("high", "critical")
                for e in entitlements
            ),
        },
        "requests": {
            "total": len(requests),
            "pending": len(pending_requests),
            "approved": sum(r.status == "approved" for r in requests),
            "rejected": sum(r.status == "rejected" for r in requests),
        },
        "certifications": {
            "total_campaigns": len(campaigns),
            "in_progress": sum(c.status == "in_progress" for c in campaigns),
            "completed": sum(c.status == "completed" for c in campaigns),
        },
        "segregation_of_duties": {
            "active_rules": db.query(SodRule).filter(
                SodRule.active == True
            ).count(),
            "current_conflicts": len(conflicts),
            "critical_conflicts": sum(
                str(c["severity"]).lower() == "critical"
                for c in conflicts
            ),
        },
        "identity_risk": {
            "total_findings": len(risks),
            "open_findings": sum(r.status == "open" for r in risks),
            "under_review": sum(
                r.status == "under_review" for r in risks
            ),
            "resolved": sum(r.status == "resolved" for r in risks),
            "accepted_risk": sum(
                r.status == "accepted_risk" for r in risks
            ),
            "critical": sum(
                r.severity.lower() == "critical"
                and r.status in ("open", "under_review")
                for r in risks
            ),
            "high": sum(
                r.severity.lower() == "high"
                and r.status in ("open", "under_review")
                for r in risks
            ),
        },
        "audit": {
            "total_events": len(audit_events),
        },
    }


@router.get("/identities")
def identity_report(db: Session = Depends(get_db)):
    employees = db.query(Employee).all()

    departments = {}
    for employee in employees:
        name = department_name(db, employee.department_id)
        departments.setdefault(name, {
            "department": name,
            "total": 0,
            "active": 0,
            "inactive": 0,
            "terminated": 0,
        })
        departments[name]["total"] += 1

        if employee.status in ("active", "inactive", "terminated"):
            departments[name][employee.status] += 1

    return {
        "total_identities": len(employees),
        "status_breakdown": count_by(employees, lambda e: e.status),
        "department_breakdown": list(departments.values()),
        "identities": [
            {
                "id": e.id,
                "employee_number": e.employee_id,
                "name": f"{e.first_name} {e.last_name}",
                "email": e.email,
                "job_title": e.job_title,
                "status": e.status,
                "department": department_name(db, e.department_id),
                "manager_id": e.manager_id,
                "created_at": (
                    e.created_at.isoformat() if e.created_at else None
                ),
                "last_activity_at": (
                    e.last_activity_at.isoformat()
                    if e.last_activity_at else None
                ),
            }
            for e in employees
        ],
    }


@router.get("/access")
def access_report(db: Session = Depends(get_db)):
    entitlements = db.query(Entitlement).all()
    assignments = db.query(EmployeeEntitlement).all()

    active = [a for a in assignments if a.status == "active"]
    revoked = [a for a in assignments if a.status == "revoked"]

    entitlement_usage = []
    for entitlement in entitlements:
        matching = [
            a for a in active
            if a.entitlement_id == entitlement.id
        ]
        entitlement_usage.append({
            "entitlement_id": entitlement.id,
            "code": entitlement.code,
            "name": entitlement.name,
            "application": entitlement.application,
            "risk_level": entitlement.risk_level,
            "active_assignments": len(matching),
        })

    return {
        "total_entitlements": len(entitlements),
        "total_assignments": len(assignments),
        "active_assignments": len(active),
        "revoked_assignments": len(revoked),
        "assignments_by_source": count_by(active, lambda a: a.source),
        "assignments_by_status": count_by(
            assignments, lambda a: a.status
        ),
        "entitlements": entitlement_usage,
    }


@router.get("/certifications")
def certification_report(db: Session = Depends(get_db)):
    campaigns = db.query(Certification).all()
    decisions = db.query(CertificationDecision).all()

    decision_counts = count_by(decisions, lambda d: d.decision)

    campaign_details = []
    for campaign in campaigns:
        campaign_decisions = [
            d for d in decisions
            if d.certification_id == campaign.id
        ]

        campaign_details.append({
            "id": campaign.id,
            "name": campaign.name,
            "status": campaign.status,
            "created_at": (
                campaign.created_at.isoformat()
                if campaign.created_at else None
            ),
            "due_date": (
                campaign.due_date.isoformat()
                if campaign.due_date else None
            ),
            "total_review_decisions": len(campaign_decisions),
            "certified": sum(
                d.decision == "certified" for d in campaign_decisions
            ),
            "revoked": sum(
                d.decision == "revoked" for d in campaign_decisions
            ),
            "pending": sum(
                d.decision == "pending" for d in campaign_decisions
            ),
        })

    return {
        "total_campaigns": len(campaigns),
        "in_progress": sum(
            c.status == "in_progress" for c in campaigns
        ),
        "completed": sum(
            c.status == "completed" for c in campaigns
        ),
        "decision_breakdown": decision_counts,
        "campaigns": campaign_details,
    }


@router.get("/sod")
def sod_report(db: Session = Depends(get_db)):
    rules = db.query(SodRule).all()
    conflicts = get_sod_conflicts(db)

    return {
        "total_rules": len(rules),
        "active_rules": sum(r.active for r in rules),
        "inactive_rules": sum(not r.active for r in rules),
        "current_conflicts": len(conflicts),
        "severity_breakdown": count_by(
            conflicts, lambda c: c["severity"]
        ),
        "rules": [
            {
                "code": r.code,
                "name": r.name,
                "description": r.description,
                "severity": r.severity,
                "active": r.active,
            }
            for r in rules
        ],
        "conflicts": conflicts,
    }


@router.get("/identity-risk")
def identity_risk_report(db: Session = Depends(get_db)):
    findings = db.query(IdentityRiskFinding).all()

    return {
        "total_findings": len(findings),
        "status_breakdown": count_by(
            findings, lambda f: f.status
        ),
        "severity_breakdown": count_by(
            findings, lambda f: f.severity
        ),
        "rule_breakdown": count_by(
            findings, lambda f: f.rule_code
        ),
        "findings": [
            {
                "id": f.id,
                "rule_code": f.rule_code,
                "rule_name": f.rule_name,
                "category": f.category,
                "severity": f.severity,
                "employee_id": f.employee_id,
                "description": f.description,
                "status": f.status,
                "detected_at": (
                    f.detected_at.isoformat()
                    if f.detected_at else None
                ),
                "last_detected_at": (
                    f.last_detected_at.isoformat()
                    if f.last_detected_at else None
                ),
                "resolved_at": (
                    f.resolved_at.isoformat()
                    if f.resolved_at else None
                ),
            }
            for f in findings
        ],
    }


@router.get("/audit")
def audit_report(
    limit: int = Query(100, ge=1, le=1000),
    action: str | None = None,
    entity_type: str | None = None,
    db: Session = Depends(get_db),
):
    query = db.query(AuditLog)

    if action:
        query = query.filter(AuditLog.action == action)

    if entity_type:
        query = query.filter(AuditLog.entity_type == entity_type)

    events = query.order_by(
        AuditLog.created_at.desc()
    ).limit(limit).all()

    all_events = db.query(AuditLog).all()

    return {
        "total_events": len(all_events),
        "returned_events": len(events),
        "action_breakdown": count_by(
            all_events, lambda e: e.action
        ),
        "entity_type_breakdown": count_by(
            all_events, lambda e: e.entity_type
        ),
        "events": [
            {
                "id": e.id,
                "actor": e.actor,
                "action": e.action,
                "entity_type": e.entity_type,
                "entity_id": e.entity_id,
                "details": e.details,
                "created_at": (
                    e.created_at.isoformat()
                    if e.created_at else None
                ),
            }
            for e in events
        ],
    }


@router.get("/export/{report_type}")
def export_report(
    report_type: str,
    db: Session = Depends(get_db),
):
    """
    Export supported reports as CSV.
    """
    supported = {
        "identities",
        "access",
        "certifications",
        "sod",
        "identity-risk",
        "audit",
    }

    if report_type not in supported:
        raise HTTPException(
            status_code=404,
            detail=(
                "Unsupported report type. Choose: "
                + ", ".join(sorted(supported))
            ),
        )

    report_functions = {
    	"identities": lambda: identity_report(db),
    	"access": lambda: access_report(db),
    	"certifications": lambda: certification_report(db),
    	"sod": lambda: sod_report(db),
    	"identity-risk": lambda: identity_risk_report(db),
    	"audit": lambda: audit_report(db=db),
    }

    data = report_functions[report_type]()

    # Export the main row collection for each report.
    rows = (
        data.get("identities")
        or data.get("entitlements")
        or data.get("campaigns")
        or data.get("conflicts")
        or data.get("findings")
        or data.get("events")
        or []
    )

    if not rows:
        rows = [{
            key: value
            for key, value in data.items()
            if not isinstance(value, (list, dict))
        }]

    output = StringIO()
    fieldnames = list(rows[0].keys())

    writer = csv.DictWriter(
        output,
        fieldnames=fieldnames,
        extrasaction="ignore",
    )
    writer.writeheader()
    writer.writerows(rows)

    output.seek(0)

    filename = f"iga-{report_type}-report.csv"

    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"'
        },
    )
