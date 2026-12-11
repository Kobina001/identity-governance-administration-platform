

\# Stage 3 — Access Request and Approval Workflow



\## 1. Objective



Implement a controlled access request and approval workflow within the Enterprise Identity Governance and Administration platform.



The workflow ensures that access to enterprise application entitlements is requested for a legitimate business purpose, reviewed by an authorized individual, and provisioned only after approval.



\## 2. Business Requirements



\- Employees must provide a business justification.

\- Only active employees may submit access requests.

\- Duplicate pending requests are prevented.

\- Employees cannot request access they already possess.

\- Direct managers can review requests from their employees.

\- Authorized IGA approvers can review eligible requests.

\- Employees cannot approve their own requests.

\- Approval automatically provisions the requested entitlement.

\- Rejection does not grant access.

\- Every request and decision is auditable.



\## 3. Technical Implementation



Backend:

\- Python

\- FastAPI

\- SQLAlchemy

\- PostgreSQL



Frontend:

\- React

\- Vite

\- JavaScript

\- CSS



Existing database models:

\- AccessRequest

\- Approval

\- EmployeeEntitlement

\- AuditLog

\- Employee

\- Entitlement



\## 4. Request Lifecycle



1\. Employee submits an entitlement request.

2\. System validates employee and entitlement.

3\. System checks for existing active access.

4\. System checks for an existing pending request.

5\. Request is recorded with pending status.

6\. Authorized reviewer retrieves the request.

7\. Reviewer approves or rejects the request.

8\. Approved access is provisioned automatically.

9\. Decision and reviewer comments are recorded.

10\. Audit event is created.



\## 5. Security and Governance Controls



\- Active employee validation

\- Duplicate request prevention

\- Existing access validation

\- Manager-based approval authorization

\- IGA approver authorization

\- Self-approval prevention

\- Decision comment validation

\- Approval history preservation

\- Audit logging



\## 6. API Endpoints



| Method | Endpoint | Purpose |

|---|---|---|

| POST | /api/v1/access-requests | Submit request |

| GET | /api/v1/access-requests | List requests |

| GET | /api/v1/access-requests/{id} | Retrieve request |

| GET | /api/v1/approvals/pending | Retrieve approval queue |

| POST | /api/v1/access-requests/{id}/decision | Approve or reject |

| GET | /api/v1/employees/{id}/access-requests | Employee request history |

| GET | /api/v1/audit-logs | Retrieve audit events |



\## 7. Test Scenarios



\- Successful request submission

\- Successful manager approval

\- Automatic entitlement provisioning

\- Successful request rejection

\- Prevention of self-approval

\- Prevention of duplicate pending requests

\- Prevention of requesting existing access

\- Prevention of access provisioning following rejection

\- Audit event creation



\## 8. Governance Outcome



The platform introduces a traceable access request process with approval controls and automated entitlement provisioning.



Access is no longer assigned solely through manual administrative action. The system records the business justification, approval decision, reviewer, and provisioning event.



\## 9. Evidence



Screenshots are stored in:



evidence/03-access-request-workflow/

