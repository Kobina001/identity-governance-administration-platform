
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from ..database import get_db
from ..models import Entitlement, Employee, EmployeeEntitlement
from ..schemas import EntitlementCreate, EntitlementUpdate, EntitlementOut, AccessAssignmentCreate

router = APIRouter(prefix="/api/v1", tags=["Entitlements"])


@router.get("/entitlements", response_model=list[EntitlementOut])
def list_entitlements(
    application: str | None = None,
    risk_level: str | None = None,
    search: str | None = Query(default=None, max_length=100),
    db: Session = Depends(get_db)
):
    query = db.query(Entitlement)

    if application:
        query = query.filter(Entitlement.application.ilike(application))

    if risk_level:
        query = query.filter(Entitlement.risk_level == risk_level.lower())

    if search:
        term = f"%{search.strip()}%"
        query = query.filter(
            (Entitlement.code.ilike(term)) |
            (Entitlement.name.ilike(term))
        )

    return query.order_by(Entitlement.code).all()


@router.get("/entitlements/{entitlement_id}", response_model=EntitlementOut)
def get_entitlement(entitlement_id: int, db: Session = Depends(get_db)):
    entitlement = db.query(Entitlement).filter(
        Entitlement.id == entitlement_id
    ).first()

    if not entitlement:
        raise HTTPException(status_code=404, detail="Entitlement not found")

    return entitlement


@router.post("/entitlements", response_model=EntitlementOut, status_code=201)
def create_entitlement(data: EntitlementCreate, db: Session = Depends(get_db)):
    if data.risk_level not in {"low", "medium", "high", "critical"}:
        raise HTTPException(status_code=422, detail="Invalid risk level")

    entitlement = Entitlement(**data.model_dump())

    try:
        db.add(entitlement)
        db.commit()
        db.refresh(entitlement)
        return entitlement
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Entitlement code already exists")


@router.patch("/entitlements/{entitlement_id}", response_model=EntitlementOut)
def update_entitlement(
    entitlement_id: int,
    data: EntitlementUpdate,
    db: Session = Depends(get_db)
):
    entitlement = db.query(Entitlement).filter(
        Entitlement.id == entitlement_id
    ).first()

    if not entitlement:
        raise HTTPException(status_code=404, detail="Entitlement not found")

    changes = data.model_dump(exclude_unset=True)

    if changes.get("risk_level") is not None and changes["risk_level"] not in {
        "low", "medium", "high", "critical"
    }:
        raise HTTPException(status_code=422, detail="Invalid risk level")

    for key, value in changes.items():
        setattr(entitlement, key, value)

    db.commit()
    db.refresh(entitlement)

    return entitlement


@router.post("/access-assignments", status_code=201)
def assign_access(data: AccessAssignmentCreate, db: Session = Depends(get_db)):
    employee = db.query(Employee).filter(
        Employee.id == data.employee_id
    ).first()

    entitlement = db.query(Entitlement).filter(
        Entitlement.id == data.entitlement_id
    ).first()

    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found")

    if not entitlement:
        raise HTTPException(status_code=404, detail="Entitlement not found")

    if employee.status != "active":
        raise HTTPException(
            status_code=409,
            detail="Access cannot be assigned to an inactive or terminated employee"
        )

    existing = db.query(EmployeeEntitlement).filter(
        EmployeeEntitlement.employee_id == data.employee_id,
        EmployeeEntitlement.entitlement_id == data.entitlement_id
    ).first()

    if existing and existing.status == "active":
        raise HTTPException(status_code=409, detail="Access already assigned")

    if existing:
        existing.status = "active"
        existing.source = data.source
    else:
        existing = EmployeeEntitlement(**data.model_dump())
        db.add(existing)

    db.commit()
    db.refresh(existing)

    return {
        "message": "Access assigned successfully",
        "assignment_id": existing.id,
        "employee_id": existing.employee_id,
        "entitlement_id": existing.entitlement_id,
        "status": existing.status
    }


@router.delete("/access-assignments/{assignment_id}")
def revoke_access(assignment_id: int, db: Session = Depends(get_db)):
    assignment = db.query(EmployeeEntitlement).filter(
        EmployeeEntitlement.id == assignment_id
    ).first()

    if not assignment:
        raise HTTPException(status_code=404, detail="Access assignment not found")

    if assignment.status == "revoked":
        raise HTTPException(status_code=409, detail="Access already revoked")

    assignment.status = "revoked"
    db.commit()

    return {
        "message": "Access revoked successfully",
        "assignment_id": assignment.id,
        "status": assignment.status
    }

@router.get("/access-assignments")
def list_access_assignments(
    employee_id: int | None = None,
    status: str | None = "active",
    db: Session = Depends(get_db)
):
    query = (
        db.query(EmployeeEntitlement, Employee, Entitlement)
        .join(Employee, EmployeeEntitlement.employee_id == Employee.id)
        .join(Entitlement, EmployeeEntitlement.entitlement_id == Entitlement.id)
    )

    if employee_id is not None:
        query = query.filter(EmployeeEntitlement.employee_id == employee_id)

    if status:
        query = query.filter(EmployeeEntitlement.status == status.lower())

    records = query.order_by(Employee.employee_id, Entitlement.code).all()

    return [
        {
            "assignment_id": assignment.id,
            "employee_id": employee.employee_id,
            "employee_name": f"{employee.first_name} {employee.last_name}",
            "department_id": employee.department_id,
            "entitlement_code": entitlement.code,
            "entitlement_name": entitlement.name,
            "application": entitlement.application,
            "risk_level": entitlement.risk_level,
            "assignment_status": assignment.status,
            "source": assignment.source,
            "assigned_at": assignment.assigned_at
        }
        for assignment, employee, entitlement in records
    ]
