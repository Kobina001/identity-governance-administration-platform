
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from ..database import get_db
from ..models import Employee, Department, EmployeeEntitlement, Entitlement
from ..schemas import EmployeeCreate, EmployeeUpdate, EmployeeOut

router = APIRouter(prefix="/api/v1/employees", tags=["Employees"])


@router.get("/", response_model=list[EmployeeOut])
def list_employees(
    department_id: int | None = None,
    status: str | None = None,
    search: str | None = Query(default=None, max_length=100),
    skip: int = 0,
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db)
):
    query = db.query(Employee)

    if department_id is not None:
        query = query.filter(Employee.department_id == department_id)

    if status:
        query = query.filter(Employee.status == status.lower())

    if search:
        term = f"%{search.strip()}%"
        query = query.filter(
            (Employee.first_name.ilike(term)) |
            (Employee.last_name.ilike(term)) |
            (Employee.email.ilike(term)) |
            (Employee.employee_id.ilike(term))
        )

    return query.order_by(Employee.employee_id).offset(skip).limit(limit).all()


@router.get("/{employee_id}", response_model=EmployeeOut)
def get_employee(employee_id: int, db: Session = Depends(get_db)):
    employee = db.query(Employee).filter(Employee.id == employee_id).first()

    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found")

    return employee


@router.post("/", response_model=EmployeeOut, status_code=201)
def create_employee(data: EmployeeCreate, db: Session = Depends(get_db)):
    if data.status not in {"active", "inactive", "terminated"}:
        raise HTTPException(status_code=422, detail="Invalid employment status")

    department = db.query(Department).filter(
        Department.id == data.department_id
    ).first()

    if not department:
        raise HTTPException(status_code=404, detail="Department not found")

    if data.manager_id is not None:
        manager = db.query(Employee).filter(
            Employee.id == data.manager_id
        ).first()

        if not manager:
            raise HTTPException(status_code=404, detail="Manager not found")

    employee = Employee(**data.model_dump())

    try:
        db.add(employee)
        db.commit()
        db.refresh(employee)
        return employee
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Employee ID or email already exists"
        )


@router.patch("/{employee_id}", response_model=EmployeeOut)
def update_employee(
    employee_id: int,
    data: EmployeeUpdate,
    db: Session = Depends(get_db)
):
    employee = db.query(Employee).filter(Employee.id == employee_id).first()

    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found")

    changes = data.model_dump(exclude_unset=True)

    if "status" in changes and changes["status"] not in {
        "active", "inactive", "terminated"
    }:
        raise HTTPException(status_code=422, detail="Invalid employment status")

    if changes.get("department_id") is not None:
        department = db.query(Department).filter(
            Department.id == changes["department_id"]
        ).first()

        if not department:
            raise HTTPException(status_code=404, detail="Department not found")

    if changes.get("manager_id") is not None:
        if changes["manager_id"] == employee.id:
            raise HTTPException(status_code=422, detail="Employee cannot manage themselves")

        manager = db.query(Employee).filter(
            Employee.id == changes["manager_id"]
        ).first()

        if not manager:
            raise HTTPException(status_code=404, detail="Manager not found")

    for key, value in changes.items():
        setattr(employee, key, value)

    try:
        db.commit()
        db.refresh(employee)
        return employee
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Duplicate employee data")


@router.get("/{employee_id}/access")
def get_employee_access(employee_id: int, db: Session = Depends(get_db)):
    employee = db.query(Employee).filter(Employee.id == employee_id).first()

    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found")

    records = (
        db.query(EmployeeEntitlement, Entitlement)
        .join(
            Entitlement,
            EmployeeEntitlement.entitlement_id == Entitlement.id
        )
        .filter(EmployeeEntitlement.employee_id == employee_id)
        .order_by(Entitlement.code)
        .all()
    )

    return [
        {
            "assignment_id": assignment.id,
            "entitlement_id": entitlement.id,
            "code": entitlement.code,
            "name": entitlement.name,
            "application": entitlement.application,
            "risk_level": entitlement.risk_level,
            "status": assignment.status,
            "source": assignment.source,
            "assigned_at": assignment.assigned_at
        }
        for assignment, entitlement in records
    ]
