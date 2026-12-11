# Identity Repository and Entitlement Management

## 1. Overview

This module provides a centralized repository for managing employee identities, organizational departments and access entitlements.

It gives administrators visibility into employee information and the permissions assigned to each identity.

## 2. Employee and Department Management

The platform maintains employee records containing organizational and identity information.

The repository includes:

- Employee identification and details.
- Department associations.
- Employment status tracking.
- Employee directory and individual employee details.
- Department-based identity organization.

The application uses sample organizational data across five departments:

- Finance
- Human Resources
- Information Technology
- Operations
- Procurement

## 3. Entitlement Catalogue

The entitlement catalogue maintains the access permissions available within the organization.

Each entitlement includes information such as its name, description, and risk classification.

The catalogue supports visibility into available permissions and their associated risk levels.

## 4. Access Inventory

The access inventory provides visibility into the relationship between employees and their assigned entitlements.

It supports:

- Viewing employee access assignments.
- Identifying which entitlements are assigned to employees.
- Monitoring assignment status.
- Revoking access assignments while preserving their records.

## 5. Implementation

The module was implemented using:

- **Backend:** FastAPI endpoints for employee, entitlement, and access assignment management.
- **Database:** PostgreSQL with SQLAlchemy models.
- **Frontend:** React pages for the employee directory, employee details, entitlement catalogue, and access inventory.

The database includes the following core models:

- `Department`
- `Employee`
- `Entitlement`
- `EmployeeEntitlement`

## 6. Evidence

Screenshots documenting this module are available in:

`evidence/02-identity-repository/`

The evidence includes the employee directory, employee details, entitlement catalogue and access inventory.
