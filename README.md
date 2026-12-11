# Identity Governance and Administration (IGA) Platform

A full-stack Identity Governance and Administration platform designed to demonstrate enterprise identity lifecycle management, access governance, approval workflows, access certification, segregation of duties, identity risk monitoring and compliance reporting.

## Project Overview

The Identity Governance and Administration (IGA) Platform is a web-based application designed to centralize identity and access governance within an organization.

The platform provides visibility into employee identities, organizational departments, entitlements, access assignments, access requests, approval decisions, certification campaigns, segregation of duties (SoD) conflicts, and identity-related risks.

It demonstrates how organizations can manage access throughout the identity lifecycle while maintaining accountability, identifying excessive permissions, and supporting periodic access reviews.

## Key Capabilities

### 1. Identity Repository and Entitlement Management
- Centralized employee identity directory.
- Department and employee information management.
- Entitlement catalogue with different risk classifications.
- Employee-to-entitlement assignment inventory.
- Access assignment status tracking and revocation.

### 2. Access Request and Approval Workflow
- Employee access request submission.
- Business justification requirements.
- Duplicate pending request prevention.
- Approval and rejection workflows.
- Reviewer authorization controls.
- Access provisioning following approval.
- Audit logging of access request activities.

### 3. Access Certification
- Creation of access certification campaigns.
- Snapshot of employee access assignments for review.
- Manager review of direct reports.
- IGA reviewer access review capabilities.
- Certification and revocation decisions.
- Review comments and decision history.
- Campaign completion tracking and reporting.

### 4. Segregation of Duties (SoD)
- Definition of segregation of duties rules.
- Detection of conflicting entitlement combinations.
- Risk classification of identified conflicts.
- SoD findings management and review.
- Resolution and accepted-risk decisions.
- SoD reporting.

### 5. Identity Risk Detection and Monitoring
The platform implements identity risk detection rules covering:

- Terminated employees retaining active access.
- Inactive employees retaining active access.
- Dormant identities.
- Sensitive administrative access outside the IT department.
- Employees with excessive active entitlements.
- Active employees with access but no assigned department.

Risk findings are persisted, tracked, and managed through a review workflow.

### 6. Enterprise Reporting and Analytics
- Identity reporting.
- Access reporting.
- Access certification reporting.
- SoD reporting.
- Identity risk reporting.
- Dashboard metrics and governance visibility.
- CSV report exports.

## Architecture

The platform follows a full-stack architecture consisting of a React frontend, FastAPI backend, and PostgreSQL database.

![Access Request and Approval Workflow Architecture](documentation/diagrams/access-request-approval-workflow.png)

The application uses REST APIs to connect the frontend with backend services. The backend handles business logic, identity governance workflows, risk detection, reporting and database operations.

## Technology Stack

| Component | Technology |
|---|---|
| Frontend | React |
| Frontend tooling | Vite |
| Backend | Python, FastAPI |
| Database | PostgreSQL |
| ORM | SQLAlchemy |
| Database driver | Psycopg |
| Data validation | Pydantic |
| API documentation | Swagger UI / OpenAPI |
| Backend configuration | Python dotenv |

## Project Structure

```text
identity-governance-administration-platform/
│
├── backend/
│   └── app/
│       ├── api/
│       ├── models.py
│       ├── schemas.py
│       ├── database.py
│       ├── main.py
│       └── seed_data.py
│
├── frontend/
│   └── src/
│
├── database/
│
├── documentation/
│   ├── diagrams/
│   ├── 01-project-overview.md
│   ├── 02-identity-repository-and-entitlement-management.md
│   ├── 03-access-request-and-approval-workflow.md
│   ├── 04-access-certification.md
│   ├── 05-segregation-of-duties.md
│   ├── 06-identity-risk-detection-and-monitoring.md
│   └── 07-enterprise-reporting-and-analytics.md
│
├── evidence/
│   ├── 01-dashboard/
│   ├── 02-identity-repository/
│   ├── 03-access-request-workflow/
│   ├── 04-access-certification/
│   ├── 05-segregation-of-duties/
│   ├── 06-identity-risk/
│   └── 07-enterprise-reporting/
│
├── reports/
│
├── .env.example
├── .gitignore
└── README.md
```

## Running the Application Locally

### Prerequisites

- Python 3.10 or later.
- Node.js and npm.
- PostgreSQL.
- Git.

### 1. Clone the Repository

```bash
git clone https://github.com/kobina001/identity-governance-administration-platform.git
cd identity-governance-administration-platform
```

### 2. Configure PostgreSQL

Create a PostgreSQL database and a dedicated application database user.

Configure the database connection in your backend `.env` file using the variables documented in `.env`.


### 3. Set Up the Backend

From the project root:

```powershell
python -m venv backend/venv
```

Activate the virtual environment:

```powershell
.\backend\venv\Scripts\Activate.ps1
```

Install dependencies:

```powershell
pip install -r backend/requirements.txt
```

Start the backend:

```powershell
uvicorn backend.app.main:app --reload
```

Backend API:

`http://127.0.0.1:8000`

Interactive API documentation:

`http://127.0.0.1:8000/docs`

### 4. Set Up the Frontend

Open another terminal:

```powershell
cd frontend
npm install
```

Configure the frontend environment variable:

```env
VITE_API_URL=http://127.0.0.1:8000
```

Start the frontend:

```powershell
npm run dev
```

Frontend:

`http://localhost:5173`

## Sample Data

The project includes a seed-data module for initializing the identity repository with synthetic organizational data, employees, departments, and entitlements.

The seed script can be executed from the project root:

```powershell
python -m backend.app.seed_data
```

The seed script checks for existing records. 

## Evidence and Reports

The `evidence/` directory contains screenshots documenting the application's interfaces and implemented governance workflows.

The `reports/` directory contains exported CSV reports:

- `iga-access-report.csv`
- `iga-certifications-report.csv`
- `iga-identities-report.csv`
- `iga-identity-risk-report.csv`
- `iga-sod-report.csv`

These artifacts provide supporting evidence of the platform's reporting capabilities.

## Security and Design Considerations

The platform demonstrates important identity governance controls, including access approval, reviewer separation, access certification, risk detection, and audit logging.

It is a portfolio and learning implementation, not a production-ready enterprise IAM deployment.

Production deployment would require additional controls, including authenticated user sessions, server-side authorization derived from verified identities, stronger secrets management, deployment security, and operational monitoring.

## Project Objectives

This project was developed to demonstrate practical understanding of:

- Identity Governance and Administration (IGA).
- Identity lifecycle management.
- Role-based access control concepts.
- Access request and approval processes.
- Joiner-Mover-Leaver governance concepts.
- Access certification and recertification.
- Segregation of duties.
- Identity risk detection.
- Audit logging and compliance reporting.
- Full-stack application development.

## Author

Nana Kobina Ansah Mensah

Cybersecurity | Identity and Access Management (IAM) | Active Directory | PowerShell | Identity Governance

Developed as a practical Identity Governance and Administration portfolio project.
