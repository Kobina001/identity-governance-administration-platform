
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from .database import engine, Base
from .models import (
    Department,
    Employee,
    Entitlement,
    EmployeeEntitlement
)


DEPARTMENTS = [
    "Finance",
    "Human Resources",
    "Information Technology",
    "Operations",
    "Procurement"
]


ENTITLEMENTS = [
    ("PAYMENT_CREATE", "Create Payments", "Create financial payments", "Payment System", "high"),
    ("PAYMENT_APPROVE", "Approve Payments", "Approve financial payments", "Payment System", "critical"),
    ("PAYMENT_VIEW", "View Payments", "View payment records", "Payment System", "medium"),
    ("INVOICE_VIEW", "View Invoices", "View invoice records", "Finance Portal", "low"),
    ("INVOICE_EDIT", "Edit Invoices", "Modify invoice records", "Finance Portal", "medium"),
    ("EMPLOYEE_RECORDS", "Employee Records", "Access employee records", "HR System", "high"),
    ("PAYROLL_VIEW", "View Payroll", "View payroll records", "HR System", "high"),
    ("PAYROLL_PROCESS", "Process Payroll", "Process employee payroll", "HR System", "critical"),
    ("USER_ADMIN", "User Administration", "Manage user accounts", "Identity Platform", "critical"),
    ("USER_ACCESS_APPROVE", "Approve User Access", "Approve identity access requests", "Identity Platform", "high"),
    ("REPORT_VIEW", "View Reports", "View organizational reports", "Reporting Portal", "low"),
    ("REPORT_EXPORT", "Export Reports", "Export organizational reports", "Reporting Portal", "medium"),
    ("VENDOR_CREATE", "Create Vendors", "Create vendor records", "Procurement System", "high"),
    ("VENDOR_APPROVE", "Approve Vendors", "Approve vendor records", "Procurement System", "high"),
    ("SYSTEM_CONFIG", "System Configuration", "Modify infrastructure configuration", "Infrastructure Platform", "critical")
]


# employee_id, first, last, job, department, status, days_since_activity, manager_code
EMPLOYEES = [
    ("EMP-1001", "Ama", "Mensah", "Finance Analyst", "Finance", "active", 2, "EMP-1002"),
    ("EMP-1002", "Kofi", "Boateng", "Finance Manager", "Finance", "active", 1, None),
    ("EMP-1003", "Abena", "Owusu", "Accountant", "Finance", "active", 5, "EMP-1002"),
    ("EMP-1004", "Yaw", "Asare", "Accounts Officer", "Finance", "active", 8, "EMP-1002"),
    ("EMP-1005", "Esi", "Appiah", "Finance Officer", "Finance", "terminated", 150, "EMP-1002"),

    ("EMP-1006", "Akosua", "Tetteh", "HR Manager", "Human Resources", "active", 1, None),
    ("EMP-1007", "Kojo", "Addo", "HR Officer", "Human Resources", "active", 3, "EMP-1006"),
    ("EMP-1008", "Efua", "Osei", "HR Specialist", "Human Resources", "active", 4, "EMP-1006"),
    ("EMP-1009", "Nana", "Quaye", "HR Analyst", "Human Resources", "inactive", 120, "EMP-1006"),
    ("EMP-1010", "Kwame", "Adu", "Payroll Officer", "Human Resources", "active", 7, "EMP-1006"),

    ("EMP-1011", "Daniel", "Arthur", "IT Manager", "Information Technology", "active", 1, None),
    ("EMP-1012", "Michael", "Ofori", "Systems Administrator", "Information Technology", "active", 2, "EMP-1011"),
    ("EMP-1013", "Priscilla", "Kumi", "IAM Analyst", "Information Technology", "active", 3, "EMP-1011"),
    ("EMP-1014", "Samuel", "Nartey", "IT Support Engineer", "Information Technology", "active", 5, "EMP-1011"),
    ("EMP-1015", "Linda", "Agyeman", "Network Engineer", "Information Technology", "active", 10, "EMP-1011"),

    ("EMP-1016", "Joseph", "Frimpong", "Operations Manager", "Operations", "active", 1, None),
    ("EMP-1017", "Mabel", "Sarpong", "Operations Analyst", "Operations", "active", 4, "EMP-1016"),
    ("EMP-1018", "Emmanuel", "Darko", "Operations Officer", "Operations", "active", 6, "EMP-1016"),
    ("EMP-1019", "Grace", "Asante", "Quality Analyst", "Operations", "active", 9, "EMP-1016"),
    ("EMP-1020", "Peter", "Owusu", "Operations Associate", "Operations", "active", 12, "EMP-1016"),

    ("EMP-1021", "Michael", "Badu", "Procurement Manager", "Procurement", "active", 1, None),
    ("EMP-1022", "Janet", "Amoah", "Procurement Officer", "Procurement", "active", 3, "EMP-1021"),
    ("EMP-1023", "Isaac", "Mensimah", "Vendor Analyst", "Procurement", "active", 5, "EMP-1021"),
    ("EMP-1024", "Ruth", "Asiedu", "Procurement Analyst", "Procurement", "active", 8, "EMP-1021"),
    ("EMP-1025", "Francis", "Tandoh", "Procurement Associate", "Procurement", "active", 11, "EMP-1021")
]


# Employee code -> entitlement codes
ACCESS_ASSIGNMENTS = {
    "EMP-1001": ["PAYMENT_CREATE", "PAYMENT_APPROVE", "PAYMENT_VIEW"],
    "EMP-1002": ["PAYMENT_APPROVE", "INVOICE_VIEW", "INVOICE_EDIT"],
    "EMP-1003": ["PAYMENT_VIEW", "INVOICE_VIEW"],
    "EMP-1004": ["PAYMENT_CREATE", "INVOICE_VIEW"],
    "EMP-1005": ["PAYMENT_CREATE"],

    "EMP-1006": ["EMPLOYEE_RECORDS", "PAYROLL_VIEW", "PAYROLL_PROCESS"],
    "EMP-1007": ["EMPLOYEE_RECORDS", "SYSTEM_CONFIG"],
    "EMP-1008": ["EMPLOYEE_RECORDS", "PAYROLL_VIEW"],
    "EMP-1009": ["PAYROLL_VIEW"],
    "EMP-1010": ["PAYROLL_VIEW", "PAYROLL_PROCESS"],

    "EMP-1011": ["USER_ADMIN", "USER_ACCESS_APPROVE", "SYSTEM_CONFIG"],
    "EMP-1012": ["USER_ADMIN", "SYSTEM_CONFIG"],
    "EMP-1013": ["USER_ACCESS_APPROVE", "REPORT_VIEW"],
    "EMP-1014": ["REPORT_VIEW"],
    "EMP-1015": ["REPORT_VIEW", "REPORT_EXPORT"],

    "EMP-1016": ["REPORT_VIEW", "REPORT_EXPORT"],
    "EMP-1017": ["REPORT_VIEW"],
    "EMP-1018": ["REPORT_VIEW"],
    "EMP-1019": ["REPORT_VIEW"],
    "EMP-1020": ["REPORT_VIEW"],

    "EMP-1021": ["VENDOR_CREATE", "VENDOR_APPROVE"],
    "EMP-1022": ["VENDOR_CREATE"],
    "EMP-1023": ["VENDOR_APPROVE"],
    "EMP-1024": ["VENDOR_CREATE"],
    "EMP-1025": ["VENDOR_APPROVE"]
}


def seed_database():
    Base.metadata.create_all(bind=engine)

    with Session(engine) as db:
        existing = (
            db.query(Department).count()
            + db.query(Employee).count()
            + db.query(Entitlement).count()
        )

        if existing:
            print("Seed cancelled: database already contains core records.")
            print("No existing records were changed.")
            return

        department_objects = {
            name: Department(name=name)
            for name in DEPARTMENTS
        }

        db.add_all(department_objects.values())
        db.flush()

        entitlement_objects = {}

        for code, name, description, application, risk in ENTITLEMENTS:
            entitlement = Entitlement(
                code=code,
                name=name,
                description=description,
                application=application,
                risk_level=risk
            )
            entitlement_objects[code] = entitlement

        db.add_all(entitlement_objects.values())
        db.flush()

        employee_objects = {}

        for code, first, last, job, department, status, days, manager_code in EMPLOYEES:
            employee = Employee(
                employee_id=code,
                first_name=first,
                last_name=last,
                email=f"{first.lower()}.{last.lower()}@apexfinancial.test",
                job_title=job,
                department_id=department_objects[department].id,
                status=status,
                last_activity_at=datetime.utcnow() - timedelta(days=days)
            )

            employee_objects[code] = employee
            db.add(employee)

        db.flush()

        # Assign manager references after all employee IDs exist.
        for row in EMPLOYEES:
            code = row[0]
            manager_code = row[7]

            if manager_code:
                employee_objects[code].manager_id = employee_objects[manager_code].id

        # Populate the existing access inventory.
        for employee_code, entitlement_codes in ACCESS_ASSIGNMENTS.items():
            employee = employee_objects[employee_code]

            for entitlement_code in entitlement_codes:
                assignment = EmployeeEntitlement(
                    employee_id=employee.id,
                    entitlement_id=entitlement_objects[entitlement_code].id,
                    status="active",
                    source="initial_import"
                )
                db.add(assignment)

        db.commit()

        print("IGA database successfully populated.")
        print(f"Departments: {len(DEPARTMENTS)}")
        print(f"Employees: {len(EMPLOYEES)}")
        print(f"Entitlements: {len(ENTITLEMENTS)}")
        print(f"Employee access assignments: {sum(len(v) for v in ACCESS_ASSIGNMENTS.values())}")


if __name__ == "__main__":
    seed_database()
