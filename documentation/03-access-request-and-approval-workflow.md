# Access Request and Approval Workflow

## 1. Overview

The Access Request and Approval module manages employee requests for additional access to organizational resources.

It provides a structured approval process to ensure access requests are reviewed before permissions are granted.

## 2. Access Request Submission

Employees can submit access requests by selecting an entitlement and providing a business justification.

The platform validates requests to prevent:

- Requests from inactive employees.
- Duplicate pending requests for the same entitlement.
- Requests for entitlements already assigned to the employee.
- Requests without a valid justification.

## 3. Approval Workflow

Submitted requests are made available to authorized reviewers.

The workflow supports approval and rejection decisions.

The platform includes controls to:

- Restrict decisions to authorized reviewers.
- Prevent employees from approving their own requests.
- Record reviewer decisions and comments.
- Maintain the history of access request activities.

## 4. Access Provisioning

When a request is approved, the platform creates an employee-entitlement assignment.

The assignment records its source as `approved_request`, providing traceability between the approval decision and the resulting access.

Rejected requests do not result in access being granted.

## 5. Audit Logging

Access request activities are recorded through audit logging.

Recorded activities support traceability of request submissions, approval decisions, rejections and access provisioning.

## 6. Implementation

The module was implemented using:

- FastAPI endpoints for request submission, retrieval, and decisions.
- PostgreSQL and SQLAlchemy for persistent request and approval records.
- React interfaces for access requests, request history, approval queues, and reviewer decisions.

Core API operations include:

- Creating access requests.
- Retrieving access request records.
- Viewing pending approvals.
- Approving or rejecting requests.
- Viewing an employee's access request history.
- Retrieving audit logs.

## 7. Evidence

Screenshots documenting this module are available in:

`evidence/03-access-request-workflow/`

The evidence includes the access request dashboard, request history, request submission, approval review, approval queue and rejected access request.
