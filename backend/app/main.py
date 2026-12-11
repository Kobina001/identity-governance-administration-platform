
from contextlib import asynccontextmanager

from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import text

from .database import engine, Base, get_db
from . import models
from .api.employees import router as employee_router
from .api.access_requests import router as access_request_router
from .api.entitlements import router as entitlement_router
from .api.access_certifications import router as certification_router
from .api.sod import router as sod_router
from .api.identity_risk import router as identity_risk_router
from .api.reporting import router as reporting_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="Enterprise IGA Platform",
    description="Identity Governance and Administration API",
    version="1.0.0",
    lifespan=lifespan
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(employee_router)
app.include_router(access_request_router)
app.include_router(entitlement_router)
app.include_router(certification_router)
app.include_router(sod_router)
app.include_router(identity_risk_router)
app.include_router(reporting_router)


@app.get("/")
def root():
    return {
        "application": "Enterprise IGA Platform",
        "version": "1.0.0",
        "status": "running"
    }


@app.get("/health")
def health(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
        return {
            "api": "healthy",
            "database": "connected"
        }
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail="Database connection failed"
        ) from exc


@app.get("/api/v1/summary")
def get_summary(db: Session = Depends(get_db)):
    return {
        "employees": db.query(models.Employee).count(),
        "active_employees": db.query(models.Employee).filter(
            models.Employee.status == "active"
        ).count(),
        "inactive_employees": db.query(models.Employee).filter(
            models.Employee.status == "inactive"
        ).count(),
        "terminated_employees": db.query(models.Employee).filter(
            models.Employee.status == "terminated"
        ).count(),
        "departments": db.query(models.Department).count(),
        "entitlements": db.query(models.Entitlement).count(),
        "assigned_access": db.query(models.EmployeeEntitlement).filter(
            models.EmployeeEntitlement.status == "active"
        ).count(),
        "pending_requests": db.query(models.AccessRequest).filter(
            models.AccessRequest.status == "pending"
        ).count(),
        "certifications": db.query(models.Certification).count(),
        "sod_rules": db.query(models.SodRule).count()
    }


@app.get("/api/v1/departments")
def get_departments(db: Session = Depends(get_db)):
    return db.query(models.Department).order_by(
        models.Department.name
    ).all()


@app.get("/api/v1/database-check")
def database_check(db: Session = Depends(get_db)):
    result = db.execute(
        text("SELECT current_database(), current_user")
    ).one()

    return {
        "database": result[0],
        "connected_user": result[1],
        "status": "connected"
    }
