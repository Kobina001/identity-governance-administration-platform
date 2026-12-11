

\# Stage 4 — Access Certification and Periodic Access Reviews



\## 1. Objective



Implement an enterprise access certification process that enables authorized reviewers to periodically evaluate existing employee entitlements.



The objective is to ensure that access remains appropriate, justified, and consistent with employee responsibilities.



\## 2. Business Problem



Employees can accumulate excessive permissions over time.



Access may remain assigned when:

\- Employees change roles or departments.

\- Employees become inactive.

\- Employees leave the organization.

\- Business responsibilities change.

\- Temporary access is no longer required.



Without periodic certification, inappropriate access can remain active indefinitely.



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

\- Certification

\- CertificationDecision

\- EmployeeEntitlement

\- Employee

\- Entitlement

\- AuditLog



\## 4. Certification Campaign Lifecycle



1\. An authorized IGA reviewer creates a campaign.

2\. The platform snapshots currently active entitlement assignments.

3\. Review items are generated for the campaign.

4\. Managers review access belonging to their direct reports.

5\. Authorized IGA reviewers can review organization-wide access.

6\. Reviewers certify legitimate access or revoke unnecessary access.

7\. Revocation updates the entitlement assignment status.

8\. The platform records reviewer decisions and comments.

9\. Audit events are generated.

10\. The campaign automatically completes when all review items have decisions.



\## 5. Governance Controls



\- IGA-authorized campaign creation.

\- Manager-based review authorization.

\- Organization-wide review restricted to IGA reviewers.

\- Self-certification prevention.

\- Inactive employee access cannot be certified.

\- Duplicate review decisions are prevented.

\- Previously revoked assignments cannot be certified as active.

\- Decision comments are required.

\- Reviewer and decision timestamps are recorded.

\- Historical access assignments are preserved.



\## 6. Review Decisions



\### Certified



The reviewer confirms that:

\- The employee is active.

\- The entitlement is still required.

\- The business justification remains valid.



The assignment remains active.



\### Revoked



The reviewer determines that:

\- Access is no longer needed.

\- The employee no longer requires the entitlement.

\- The employee is inactive or terminated.



The assignment is marked as revoked rather than deleted.



\## 7. API Endpoints



| Method | Endpoint | Purpose |

|---|---|---|

| POST | /api/v1/certifications | Create certification campaign |

| GET | /api/v1/certifications | List campaigns |

| GET | /api/v1/certifications/{id} | Campaign summary |

| GET | /api/v1/certifications/{id}/reviews | Full review inventory for IGA |

| GET | /api/v1/certifications/{id}/my-reviews | Reviewer-specific queue |

| POST | /api/v1/certifications/{id}/reviews/{review\_id}/decision | Certify or revoke |

| GET | /api/v1/certifications/{id}/report | IGA campaign report |

| GET | /api/v1/certifications/{id}/my-review-summary | Reviewer progress |



\## 8. Risk Scenarios Tested



\- Terminated employee retaining payment system access.

\- Inactive employee retaining payroll access.

\- Employees with high-risk entitlements.

\- Privileged identity administration access.

\- Conflicting business permissions requiring further review.



\## 9. Reporting



The certification report provides:

\- Total review items.

\- Pending reviews.

\- Certified permissions.

\- Revoked permissions.

\- Completion percentage.

\- Inactive and terminated employees with pending access.

\- High and critical permissions awaiting review.

\- Reviewer details and decision comments.



\## 10. Auditability



Certification decisions generate audit events.



Examples:

\- CERTIFICATION\_CAMPAIGN\_CREATED

\- ACCESS\_CERTIFIED

\- ACCESS\_REVOKED\_DURING\_CERTIFICATION

\- CERTIFICATION\_CAMPAIGN\_COMPLETED



The audit records preserve the actor, action, entity, entity identifier, details, and timestamp.



\## 11. Governance Outcome



The platform now supports periodic access reviews and evidence-based access decisions.



This reduces the risk of excessive privileges, stale entitlements, and access retained by employees who no longer require it.



\## 12. Evidence



Screenshots are stored in:



evidence/04-access-certification/



