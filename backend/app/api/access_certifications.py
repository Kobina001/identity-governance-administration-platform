
from datetime import datetime
import json

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import (
    Employee,
    Entitlement,
    EmployeeEntitlement,
    Certification,
    CertificationDecision,
    AuditLog,
)
from ..schemas import CertificationCreate, CertificationDecisionCreate


router = APIRouter(prefix="/api/v1", tags=["Access Certification"])


def write_audit_log(db, actor, action, entity_type, entity_id, details):
    db.add(
        AuditLog(
            actor=actor,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            details=json.dumps(details, default=str),
        )
    )


def is_iga_reviewer(db, reviewer):
    approval_entitlement = db.query(Entitlement).filter(
        Entitlement.code == "USER_ACCESS_APPROVE"
    ).first()

    if not approval_entitlement:
        return False

    assignment = db.query(EmployeeEntitlement).filter(
        EmployeeEntitlement.employee_id == reviewer.id,
        EmployeeEntitlement.entitlement_id == approval_entitlement.id,
        EmployeeEntitlement.status == "active",
    ).first()

    return assignment is not None


def can_review_employee(db, reviewer, employee):
    if employee.manager_id == reviewer.id:
        return True

    return is_iga_reviewer(db, reviewer)


def get_campaign_or_404(db, certification_id):
    campaign = db.query(Certification).filter(
        Certification.id == certification_id
    ).first()

    if not campaign:
        raise HTTPException(
            status_code=404,
            detail="Certification campaign not found.",
        )

    return campaign


def get_review_details(db, item):
    employee = db.query(Employee).filter(
        Employee.id == item.employee_id
    ).first()

    entitlement = db.query(Entitlement).filter(
        Entitlement.id == item.entitlement_id
    ).first()

    assignment = db.query(EmployeeEntitlement).filter(
        EmployeeEntitlement.employee_id == item.employee_id,
        EmployeeEntitlement.entitlement_id == item.entitlement_id,
    ).first()

    return {
        "id": item.id,
        "certification_id": item.certification_id,
        "employee_id": item.employee_id,
        "employee_code": employee.employee_id if employee else None,
        "employee_name": (
            f"{employee.first_name} {employee.last_name}"
            if employee else None
        ),
        "employee_email": employee.email if employee else None,
        "employee_status": employee.status if employee else "missing",
        "department_id": employee.department_id if employee else None,
        "manager_id": employee.manager_id if employee else None,
        "entitlement_id": item.entitlement_id,
        "entitlement_code": entitlement.code if entitlement else None,
        "entitlement_name": entitlement.name if entitlement else None,
        "application": entitlement.application if entitlement else None,
        "risk_level": entitlement.risk_level if entitlement else None,
        "assignment_status": assignment.status if assignment else "missing",
        "assignment_source": assignment.source if assignment else None,
        "decision": item.decision,
        "reviewer_name": item.reviewer_name,
        "comments": item.comments,
        "reviewed_at": item.reviewed_at,
    }


def campaign_summary(db, campaign):
    items = db.query(CertificationDecision).filter(
        CertificationDecision.certification_id == campaign.id
    ).all()

    total = len(items)
    pending = sum(1 for item in items if item.decision == "pending")
    certified = sum(1 for item in items if item.decision == "certified")
    revoked = sum(1 for item in items if item.decision == "revoked")

    return {
        "id": campaign.id,
        "name": campaign.name,
        "status": campaign.status,
        "created_at": campaign.created_at,
        "due_date": campaign.due_date,
        "total_items": total,
        "pending_items": pending,
        "certified_items": certified,
        "revoked_items": revoked,
        "completion_percentage": (
            round(((total - pending) / total) * 100, 1)
            if total else 100.0
        ),
        "overdue": (
            campaign.due_date is not None
            and campaign.due_date < datetime.utcnow().date()
            and pending > 0
        ),
    }


@router.post("/certifications", status_code=201)
def create_certification_campaign(
    payload: CertificationCreate,
    db: Session = Depends(get_db),
):
    creator = db.query(Employee).filter(
        Employee.id == payload.created_by_employee_id
    ).first()

    if not creator or creator.status != "active":
        raise HTTPException(
            status_code=404,
            detail="Active campaign creator not found.",
        )

    if not is_iga_reviewer(db, creator):
        raise HTTPException(
            status_code=403,
            detail="Only an authorized IGA reviewer can create a certification campaign.",
        )

    if payload.due_date and payload.due_date < datetime.utcnow().date():
        raise HTTPException(
            status_code=400,
            detail="Campaign due date cannot be in the past.",
        )

    campaign = Certification(
        name=payload.name.strip(),
        status="in_progress",
        due_date=payload.due_date,
        created_at=datetime.utcnow(),
    )

    db.add(campaign)
    db.flush()

    # Snapshot every currently active assignment, including access held
    # by inactive and terminated employees.
    assignments = db.query(EmployeeEntitlement).filter(
        EmployeeEntitlement.status == "active"
    ).all()

    for assignment in assignments:
        db.add(
            CertificationDecision(
                certification_id=campaign.id,
                employee_id=assignment.employee_id,
                entitlement_id=assignment.entitlement_id,
                reviewer_name="PENDING",
                decision="pending",
            )
        )

    if not assignments:
    	campaign.status = "completed"

    write_audit_log(
        db,
        actor=creator.employee_id,
        action="CERTIFICATION_CAMPAIGN_CREATED",
        entity_type="Certification",
        entity_id=campaign.id,
        details={
            "campaign_name": campaign.name,
            "due_date": payload.due_date,
            "review_items_created": len(assignments),
            "created_by": creator.employee_id,
        },
    )

    db.commit()
    db.refresh(campaign)

    return {
        "message": "Certification campaign created successfully.",
        "campaign": campaign_summary(db, campaign),
    }


@router.get("/certifications")
def list_certification_campaigns(
    status: str = Query(default=None),
    db: Session = Depends(get_db),
):
    query = db.query(Certification)

    if status:
        if status not in ["in_progress", "completed"]:
            raise HTTPException(
                status_code=400,
                detail="Status must be in_progress or completed.",
            )
        query = query.filter(Certification.status == status)

    campaigns = query.order_by(
        Certification.created_at.desc()
    ).all()

    return [campaign_summary(db, campaign) for campaign in campaigns]


@router.get("/certifications/{certification_id}")
def get_certification_campaign(
    certification_id: int,
    db: Session = Depends(get_db),
):
    campaign = get_campaign_or_404(db, certification_id)

    return campaign_summary(db, campaign)


@router.get("/certifications/{certification_id}/reviews")
def get_certification_reviews(
    certification_id: int,
    reviewer_employee_id: int,
    decision: str = Query(default=None),
    db: Session = Depends(get_db),
):
    campaign = get_campaign_or_404(db, certification_id)

    reviewer = db.query(Employee).filter(
        Employee.id == reviewer_employee_id
    ).first()

    if not reviewer or reviewer.status != "active":
        raise HTTPException(
            status_code=404,
            detail="Active reviewer not found.",
        )

    if not is_iga_reviewer(db, reviewer):
        raise HTTPException(
            status_code=403,
            detail="Only authorized IGA reviewers can access the full certification review queue.",
        )

    if decision and decision not in ["pending", "certified", "revoked"]:
        raise HTTPException(
            status_code=400,
            detail="Invalid decision filter.",
        )

    query = db.query(CertificationDecision).filter(
        CertificationDecision.certification_id == campaign.id
    )

    if decision:
        query = query.filter(CertificationDecision.decision == decision)

    items = query.order_by(
        CertificationDecision.id.asc()
    ).all()

    return [get_review_details(db, item) for item in items]


@router.get("/certifications/{certification_id}/my-reviews")
def get_my_certification_reviews(
    certification_id: int,
    reviewer_employee_id: int,
    decision: str = Query(default="pending"),
    db: Session = Depends(get_db),
):
    campaign = get_campaign_or_404(db, certification_id)

    reviewer = db.query(Employee).filter(
        Employee.id == reviewer_employee_id
    ).first()

    if not reviewer or reviewer.status != "active":
        raise HTTPException(
            status_code=404,
            detail="Active reviewer not found.",
        )

    if decision not in ["pending", "certified", "revoked"]:
        raise HTTPException(
            status_code=400,
            detail="Invalid decision filter.",
        )

    items = db.query(CertificationDecision).filter(
        CertificationDecision.certification_id == campaign.id,
        CertificationDecision.decision == decision,
    ).order_by(CertificationDecision.id.asc()).all()

    result = []

    for item in items:
        employee = db.query(Employee).filter(
            Employee.id == item.employee_id
        ).first()

        if employee and can_review_employee(db, reviewer, employee):
            result.append(get_review_details(db, item))

    return result


@router.post("/certifications/{certification_id}/reviews/{review_id}/decision")
def decide_certification_review(
    certification_id: int,
    review_id: int,
    payload: CertificationDecisionCreate,
    db: Session = Depends(get_db),
):
    decision = payload.decision.strip().lower()

    if decision not in ["certified", "revoked"]:
        raise HTTPException(
            status_code=400,
            detail="Decision must be certified or revoked.",
        )

    campaign = get_campaign_or_404(db, certification_id)

    if campaign.status == "completed":
        raise HTTPException(
            status_code=409,
            detail="This certification campaign has already been completed.",
        )

    item = db.query(CertificationDecision).filter(
        CertificationDecision.id == review_id,
        CertificationDecision.certification_id == campaign.id,
    ).with_for_update().first()

    if not item:
        raise HTTPException(
            status_code=404,
            detail="Certification review item not found.",
        )

    if item.decision != "pending":
        raise HTTPException(
            status_code=409,
            detail="This access item has already been reviewed.",
        )

    reviewer = db.query(Employee).filter(
        Employee.id == payload.reviewer_employee_id
    ).first()

    employee = db.query(Employee).filter(
        Employee.id == item.employee_id
    ).first()

    entitlement = db.query(Entitlement).filter(
        Entitlement.id == item.entitlement_id
    ).first()

    if not reviewer or reviewer.status != "active":
        raise HTTPException(
            status_code=403,
            detail="An active reviewer is required.",
        )

    if not employee:
        raise HTTPException(
            status_code=404,
            detail="The employee associated with this access item no longer exists.",
        )

    if reviewer.id == employee.id:
        raise HTTPException(
            status_code=403,
            detail="Employees cannot certify their own access.",
        )

    if not can_review_employee(db, reviewer, employee):
        raise HTTPException(
            status_code=403,
            detail="Reviewer is not authorized to review this employee's access.",
        )

    assignment = db.query(EmployeeEntitlement).filter(
        EmployeeEntitlement.employee_id == employee.id,
        EmployeeEntitlement.entitlement_id == item.entitlement_id,
    ).first()

    if decision == "certified":
        if employee.status != "active":
            raise HTTPException(
                status_code=400,
                detail="Access belonging to an inactive or terminated employee cannot be certified. Revoke it instead.",
            )

        if not assignment or assignment.status != "active":
            raise HTTPException(
                status_code=409,
                detail="This assignment is no longer active. Refresh the campaign before certifying it.",
            )

    elif decision == "revoked":
        if assignment and assignment.status == "active":
            assignment.status = "revoked"

    item.decision = decision
    item.reviewer_name = (
        f"{reviewer.first_name} {reviewer.last_name} "
        f"({reviewer.employee_id})"
    )
    item.comments = payload.comments.strip()
    item.reviewed_at = datetime.utcnow()

    write_audit_log(
        db,
        actor=reviewer.employee_id,
        action=(
            "ACCESS_CERTIFIED"
            if decision == "certified"
            else "ACCESS_REVOKED_DURING_CERTIFICATION"
        ),
        entity_type="CertificationDecision",
        entity_id=item.id,
        details={
            "campaign_id": campaign.id,
            "employee": employee.employee_id,
            "entitlement": entitlement.code if entitlement else item.entitlement_id,
            "decision": decision,
            "comments": payload.comments,
        },
    )

    db.flush()

    remaining = db.query(CertificationDecision).filter(
        CertificationDecision.certification_id == campaign.id,
        CertificationDecision.decision == "pending",
    ).count()

    if remaining == 0:
        campaign.status = "completed"

        write_audit_log(
            db,
            actor=reviewer.employee_id,
            action="CERTIFICATION_CAMPAIGN_COMPLETED",
            entity_type="Certification",
            entity_id=campaign.id,
            details={"campaign_name": campaign.name},
        )

    db.commit()
    db.refresh(item)
    db.refresh(campaign)

    return {
        "message": f"Access {decision} successfully.",
        "review": get_review_details(db, item),
        "campaign": campaign_summary(db, campaign),
    }



@router.get("/certifications/{certification_id}/report")
def get_certification_report(
    certification_id: int,
    reviewer_employee_id: int,
    db: Session = Depends(get_db),
):
    campaign = get_campaign_or_404(db, certification_id)

    reviewer = db.query(Employee).filter(
        Employee.id == reviewer_employee_id
    ).first()

    if not reviewer or reviewer.status != "active":
        raise HTTPException(
            status_code=404,
            detail="Active reviewer not found.",
        )

    if not is_iga_reviewer(db, reviewer):
        raise HTTPException(
            status_code=403,
            detail="Only an authorized IGA reviewer can access the full campaign report.",
        )

    items = db.query(CertificationDecision).filter(
        CertificationDecision.certification_id == campaign.id
    ).order_by(CertificationDecision.id.asc()).all()

    details = [get_review_details(db, item) for item in items]
    summary = campaign_summary(db, campaign)

    return {
        "report_title": "Access Certification Report",
        "generated_at": datetime.utcnow(),
        "campaign": summary,
        "items": details,
        "risk_observations": {
            "inactive_or_terminated_with_pending_access": sum(
                1 for item in details
                if item["employee_status"] != "active"
                and item["decision"] == "pending"
            ),
            "high_or_critical_pending": sum(
                1 for item in details
                if item["risk_level"] in ["high", "critical"]
                and item["decision"] == "pending"
            ),
            "revoked_during_campaign": sum(
                1 for item in details
                if item["decision"] == "revoked"
            ),
        },
    }


@router.get("/certifications/{certification_id}/my-review-summary")
def get_my_review_summary(
    certification_id: int,
    reviewer_employee_id: int,
    db: Session = Depends(get_db),
):
    campaign = get_campaign_or_404(db, certification_id)

    reviewer = db.query(Employee).filter(
        Employee.id == reviewer_employee_id
    ).first()

    if not reviewer or reviewer.status != "active":
        raise HTTPException(
            status_code=404,
            detail="Active reviewer not found.",
        )

    items = db.query(CertificationDecision).filter(
        CertificationDecision.certification_id == campaign.id
    ).all()

    assigned = [
        item for item in items
        if (
            (employee := db.query(Employee).filter(
                Employee.id == item.employee_id
            ).first())
            and can_review_employee(db, reviewer, employee)
        )
    ]

    return {
        "reviewer": reviewer.employee_id,
        "campaign_id": campaign.id,
        "total_reviews": len(assigned),
        "pending": sum(1 for item in assigned if item.decision == "pending"),
        "certified": sum(1 for item in assigned if item.decision == "certified"),
        "revoked": sum(1 for item in assigned if item.decision == "revoked"),
    }
