

\# Stage 5 — Segregation of Duties and Conflict Detection



\## 1. Objective



Implement an automated Segregation of Duties (SoD) control within the Enterprise Identity Governance and Administration platform.



The control identifies employees who hold combinations of permissions that should be separated to reduce fraud, unauthorized activity, and conflicts of responsibility.



\## 2. Business Problem



An employee may legitimately require access to multiple enterprise applications. However, some combinations of permissions create unacceptable business risks.



Examples include:

\- Creating and approving the same payment.

\- Administering user accounts and approving access requests.

\- Creating vendors and approving vendor records.



Without automated monitoring, these conflicts may remain undetected.



\## 3. Technology



\- Python

\- FastAPI

\- PostgreSQL

\- SQLAlchemy

\- React

\- REST APIs



\## 4. Detection Rules



| Rule | Conflict | Severity |

|---|---|---|

| SOD-001 | PAYMENT\_CREATE + PAYMENT\_APPROVE | Critical |

| SOD-002 | USER\_ADMIN + USER\_ACCESS\_APPROVE | High |

| SOD-003 | VENDOR\_CREATE + VENDOR\_APPROVE | High |



Rules are stored in the SodRule database table and reference the entitlement catalogue.



\## 5. Detection Process



1\. An authorized IGA reviewer initializes the default rules.

2\. The reviewer executes a SoD scan.

3\. The engine retrieves active employee-entitlement assignments.

4\. Each active rule is evaluated against employee access.

5\. Employees holding both conflicting entitlements are identified.

6\. Findings are saved in the database.

7\. Existing findings are refreshed rather than duplicated.

8\. Previously resolved conflicts are reopened if detected again.



\## 6. Finding Lifecycle



\- Open: A conflict has been detected.

\- Under Review: An authorized reviewer is investigating the finding.

\- Resolved: The conflict has been remediated and documented.

\- Accepted Risk: The organization has formally accepted the residual risk.



\## 7. Governance Controls



\- Only active employees with USER\_ACCESS\_APPROVE can administer SoD findings.

\- Reviewers must provide explanatory notes.

\- Invalid status transitions are rejected.

\- Findings retain their detection history.

\- Scan and review actions are recorded in the audit log.



\## 8. API Endpoints



| Method | Endpoint | Purpose |

|---|---|---|

| POST | /api/v1/sod/rules/initialize | Initialize default rules |

| GET | /api/v1/sod/rules | List configured rules |

| POST | /api/v1/sod/scan | Execute conflict detection |

| GET | /api/v1/sod/findings | Retrieve findings |

| GET | /api/v1/sod/findings/{id} | Retrieve one finding |

| PATCH | /api/v1/sod/findings/{id}/status | Update finding status |

| GET | /api/v1/sod/summary | Dashboard metrics |

| GET | /api/v1/sod/report | Actionable SoD report |



\## 9. Reporting



The report includes:

\- Finding identifier

\- Rule and severity

\- Affected employee

\- Department and employment status

\- Detection timestamps

\- Review status

\- Recommended remediation



\## 10. Evidence



Evidence is stored in:



evidence/05-segregation-of-duties/



\## 11. Limitations and Future Improvements



This is a portfolio implementation, not a production-ready IGA platform.



Future improvements include:

\- Authenticated reviewer identity instead of trusting submitted employee IDs.

\- More configurable rule creation and editing.

\- Compensating-control management.

\- Automated remediation workflows.

\- Scheduled scans.

\- Exportable PDF and CSV reports.

\- Stronger audit-log integrity and concurrency testing.



