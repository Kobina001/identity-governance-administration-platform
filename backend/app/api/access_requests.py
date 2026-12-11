
from datetime import datetime
import json

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import (
    Employee,
    Department,
    Entitlement,
    EmployeeEntitlement,
    AccessRequest,
    Approval,
    AuditLog,
)
from ..schemas import AccessRequestCreate, AccessDecisionCreate


router = APIRouter(prefix="/api/v1", tags=["Access Requests"])


def write_audit_log(db, actor, action, entity_type, entity_id, details):
    """Record an auditable event without deleting previous history."""
    log = AuditLog(
        actor=actor,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        details=json.dumps(details, default=str),
    )
    db.add(log)


def request_details(db, request):
    employee = db.query(Employee).filter(
        Employee.id == request.employee_id
    ).first()

    entitlement = db.query(Entitlement).filter(
        Entitlement.id == request.entitlement_id
    ).first()

    approvals = db.query(Approval).filter(
        Approval.request_id == request.id
    ).order_by(Approval.decided_at.desc()).all()

    manager = None
    if employee and employee.manager_id:
        manager = db.query(Employee).filter(
            Employee.id == employee.manager_id
        ).first()

    return {
        "id": request.id,
        "employee_id": request.employee_id,
        "employee_code": employee.employee_id if employee else None,
        "employee_name": (
            f"{employee.first_name} {employee.last_name}"
            if employee else None
        ),
        "employee_email": employee.email if employee else None,
        "department": (
    	    db.query(Department.name)
            .filter(Department.id == employee.department_id)
            .scalar()
            if employee and employee.department_id else None
        ),
        "manager_id": employee.manager_id if employee else None,
        "manager_name": (
            f"{manager.first_name} {manager.last_name}"
            if manager else None
        ),
        "entitlement_id": request.entitlement_id,
        "entitlement_code": entitlement.code if entitlement else None,
        "entitlement_name": entitlement.name if entitlement else None,
        "application": entitlement.application if entitlement else None,
        "risk_level": entitlement.risk_level if entitlement else None,
        "justification": request.justification,
        "status": request.status,
        "requested_at": request.requested_at,
        "approvals": [
            {
                "id": approval.id,
                "reviewer_name": approval.reviewer_name,
                "decision": approval.decision,
                "comments": approval.comments,
                "decided_at": approval.decided_at,
            }
            for approval in approvals
        ],
    }


def reviewer_is_authorized(db, reviewer, employee):
    """A direct manager or an authorized IGA access approver may decide."""
    if employee.manager_id == reviewer.id:
        return True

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


@router.post("/access-requests", status_code=201)
def submit_access_request(
    payload: AccessRequestCreate,
    db: Session = Depends(get_db),
):
    employee = db.query(Employee).filter(
        Employee.id == payload.employee_id
    ).first()

    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found.")

    if employee.status != "active":
        raise HTTPException(
            status_code=400,
            detail="Only active employees can request access.",
        )

    entitlement = db.query(Entitlement).filter(
        Entitlement.id == payload.entitlement_id
    ).first()

    if not entitlement:
        raise HTTPException(status_code=404, detail="Entitlement not found.")

    existing_access = db.query(EmployeeEntitlement).filter(
        EmployeeEntitlement.employee_id == employee.id,
        EmployeeEntitlement.entitlement_id == entitlement.id,
        EmployeeEntitlement.status == "active",
    ).first()

    if existing_access:
        raise HTTPException(
            status_code=409,
            detail="Employee already has this active entitlement.",
        )

    existing_pending = db.query(AccessRequest).filter(
        AccessRequest.employee_id == employee.id,
        AccessRequest.entitlement_id == entitlement.id,
        AccessRequest.status == "pending",
    ).first()

    if existing_pending:
        raise HTTPException(
            status_code=409,
            detail="A pending request already exists for this entitlement.",
        )

    request = AccessRequest(
        employee_id=employee.id,
        entitlement_id=entitlement.id,
        justification=payload.justification.strip(),
        status="pending",
        requested_at=datetime.utcnow(),
    )

    db.add(request)
    db.flush()

    write_audit_log(
        db,
        actor=employee.employee_id,
        action="ACCESS_REQUEST_SUBMITTED",
        entity_type="AccessRequest",
        entity_id=request.id,
        details={
            "employee_id": employee.id,
            "entitlement_code": entitlement.code,
            "justification": payload.justification,
            "routed_to_manager_id": employee.manager_id,
        },
    )

    db.commit()
    db.refresh(request)

    return {
        "message": "Access request submitted successfully.",
        "request": request_details(db, request),
    }


@router.get("/access-requests")
def list_access_requests(
    status: str = Query(default=None),
    employee_id: int = Query(default=None),
    entitlement_id: int = Query(default=None),
    db: Session = Depends(get_db),
):
    query = db.query(AccessRequest)

    if status:
        if status not in ["pending", "approved", "rejected"]:
            raise HTTPException(
                status_code=400,
                detail="Invalid status filter.",
            )
        query = query.filter(AccessRequest.status == status)

    if employee_id is not None:
        query = query.filter(AccessRequest.employee_id == employee_id)

    if entitlement_id is not None:
        query = query.filter(
            AccessRequest.entitlement_id == entitlement_id
        )

    requests = query.order_by(
        AccessRequest.requested_at.desc()
    ).all()

    return [request_details(db, item) for item in requests]


@router.get("/access-requests/{request_id}")
def get_access_request(
    request_id: int,
    db: Session = Depends(get_db),
):
    request = db.query(AccessRequest).filter(
        AccessRequest.id == request_id
    ).first()

    if not request:
        raise HTTPException(status_code=404, detail="Request not found.")

    return request_details(db, request)


@router.get("/approvals/pending")
def get_pending_approvals(
    reviewer_employee_id: int,
    db: Session = Depends(get_db),
):
    reviewer = db.query(Employee).filter(
        Employee.id == reviewer_employee_id
    ).first()

    if not reviewer or reviewer.status != "active":
        raise HTTPException(
            status_code=404,
            detail="Active reviewer not found.",
        )

    requests = db.query(AccessRequest).filter(
        AccessRequest.status == "pending"
    ).order_by(AccessRequest.requested_at.asc()).all()

    result = []

    for request in requests:
        employee = db.query(Employee).filter(
            Employee.id == request.employee_id
        ).first()

        if employee and reviewer_is_authorized(db, reviewer, employee):
            result.append(request_details(db, request))

    return result


@router.post("/access-requests/{request_id}/decision")
def decide_access_request(
    request_id: int,
    payload: AccessDecisionCreate,
    db: Session = Depends(get_db),
):
    decision = payload.decision.strip().lower()

    if decision not in ["approved", "rejected"]:
        raise HTTPException(
            status_code=400,
            detail="Decision must be 'approved' or 'rejected'.",
        )

    request = db.query(AccessRequest).filter(
        AccessRequest.id == request_id
    ).with_for_update().first()

    if not request:
        raise HTTPException(status_code=404, detail="Request not found.")

    if request.status != "pending":
        raise HTTPException(
            status_code=409,
            detail="This request has already been decided.",
        )

    employee = db.query(Employee).filter(
        Employee.id == request.employee_id
    ).first()

    reviewer = db.query(Employee).filter(
        Employee.id == payload.reviewer_employee_id
    ).first()

    if not employee or not reviewer:
        raise HTTPException(
            status_code=404,
            detail="Employee or reviewer not found.",
        )

    if reviewer.status != "active":
        raise HTTPException(
            status_code=403,
            detail="Inactive employees cannot approve access.",
        )

    if reviewer.id == employee.id:
        raise HTTPException(
            status_code=403,
            detail="Employees cannot approve their own access requests.",
        )

    if not reviewer_is_authorized(db, reviewer, employee):
        raise HTTPException(
            status_code=403,
            detail="Reviewer is not authorized to decide this request.",
        )

    entitlement = db.query(Entitlement).filter(
        Entitlement.id == request.entitlement_id
    ).first()

    if not entitlement:
        raise HTTPException(
            status_code=404,
            detail="Requested entitlement no longer exists.",
        )

    if decision == "approved":
        if employee.status != "active":
            raise HTTPException(
                status_code=400,
                detail="Access cannot be granted to an inactive employee.",
            )

        assignment = db.query(EmployeeEntitlement).filter(
            EmployeeEntitlement.employee_id == employee.id,
            EmployeeEntitlement.entitlement_id == entitlement.id,
        ).first()

        if assignment:
            assignment.status = "active"
            assignment.source = "approved_request"
            assignment.assigned_at = datetime.utcnow()
        else:
            assignment = EmployeeEntitlement(
                employee_id=employee.id,
                entitlement_id=entitlement.id,
                status="active",
                source="approved_request",
                assigned_at=datetime.utcnow(),
            )
            db.add(assignment)

        request.status = "approved"
        action = "ACCESS_REQUEST_APPROVED"

    else:
        request.status = "rejected"
        action = "ACCESS_REQUEST_REJECTED"

    approval = Approval(
        request_id=request.id,
        reviewer_name=(
            f"{reviewer.first_name} {reviewer.last_name}"
            f" ({reviewer.employee_id})"
        ),
        decision=decision,
        comments=payload.comments.strip(),
        decided_at=datetime.utcnow(),
    )

    db.add(approval)

    write_audit_log(
        db,
        actor=reviewer.employee_id,
        action=action,
        entity_type="AccessRequest",
        entity_id=request.id,
        details={
            "employee": employee.employee_id,
            "entitlement": entitlement.code,
            "decision": decision,
            "comments": payload.comments,
        },
    )

    db.commit()
    db.refresh(request)

    return {
        "message": f"Access request {decision}.",
        "request": request_details(db, request),
    }


@router.get("/employees/{employee_id}/access-requests")
def get_employee_requests(
    employee_id: int,
    db: Session = Depends(get_db),
):
    employee = db.query(Employee).filter(
        Employee.id == employee_id
    ).first()

    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found.")

    requests = db.query(AccessRequest).filter(
        AccessRequest.employee_id == employee_id
    ).order_by(AccessRequest.requested_at.desc()).all()

    return [request_details(db, item) for item in requests]


@router.get("/audit-logs")
def get_audit_logs(
    action: str = Query(default=None),
    entity_type: str = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    query = db.query(AuditLog)

    if action:
        query = query.filter(AuditLog.action == action)

    if entity_type:
        query = query.filter(AuditLog.entity_type == entity_type)

    logs = query.order_by(
        AuditLog.created_at.desc()
    ).limit(limit).all()

    return [
        {
            "id": log.id,
            "actor": log.actor,
            "action": log.action,
            "entity_type": log.entity_type,
            "entity_id": log.entity_id,
            "details": log.details,
            "created_at": log.created_at,
        }
        for log in logs
    ]
