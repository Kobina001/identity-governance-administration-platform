

\# Stage 6 — Identity Risk Detection and Monitoring



\## 1. Objective



Implement an identity risk detection engine that evaluates employee identities and their active access assignments to identify risky identity conditions.



The engine supports identity governance by detecting inappropriate access, dormant accounts, excessive permissions, and incomplete identity records.



\## 2. Business Problem



Enterprise organizations must continuously evaluate identity and access risk.



An employee may retain access after leaving an organization. Inactive accounts may remain enabled. Sensitive administrative privileges may be assigned outside the expected department. Employees may accumulate more permissions than their roles require.



Manual reviews alone may not identify these conditions promptly.



\## 3. Technology



\- Python

\- FastAPI

\- PostgreSQL

\- SQLAlchemy

\- React

\- REST APIs



\## 4. Risk Detection Policies



| Rule | Detection condition | Severity |

|---|---|---|

| RISK-001 | Terminated employee with active access | Critical |

| RISK-002 | Inactive employee with active access | High |

| RISK-003 | Active identity dormant for 90+ days | Medium |

| RISK-004 | Sensitive administrative access outside IT | High |

| RISK-005 | Eight or more active entitlements | Medium |

| RISK-006 | Active access without a department | High |



For identities with no recorded activity, the dormancy policy uses a 30-day account-age threshold.



\## 5. Detection Process



1\. An authorized IGA reviewer initiates an identity risk scan.

2\. The engine evaluates employee records.

3\. Active employee-entitlement assignments are retrieved.

4\. Each identity is checked against the six detection policies.

5\. Evidence is collected for every detected condition.

6\. New findings are saved to PostgreSQL.

7\. Existing findings are refreshed instead of duplicated.

8\. Resolved findings are reopened when the risk is detected again.



\## 6. Risk Finding Lifecycle



\- Open: A risk condition has been detected.

\- Under Review: An authorized reviewer is investigating it.

\- Resolved: The underlying condition has been remediated.

\- Accepted Risk: The organization has formally accepted the residual risk.



\## 7. Governance Controls



\- Only active employees with USER\_ACCESS\_APPROVE can run scans or update findings.

\- Reviewer decisions require explanatory notes.

\- Invalid status transitions are rejected.

\- Findings retain their original detection timestamp and most recent detection timestamp.

\- Scan and decision activities are recorded in the audit log.

\- Repeated scans do not create duplicate employee-rule findings.



\## 8. API Endpoints



| Method | Endpoint | Purpose |

|---|---|---|

| POST | /api/v1/identity-risk/scan | Execute risk assessment |

| GET | /api/v1/identity-risk/findings | Retrieve risk findings |

| GET | /api/v1/identity-risk/findings/{id} | Retrieve one finding |

| PATCH | /api/v1/identity-risk/findings/{id}/decision | Update finding status |

| GET | /api/v1/identity-risk/summary | Dashboard metrics |

| GET | /api/v1/identity-risk/report | Identity risk report |



\## 9. Reporting



The identity risk report includes:

\- Employee identity and department

\- Risk rule and category

\- Severity

\- Detection description

\- Supporting evidence

\- Review status

\- Detection timestamps

\- Resolution notes



\## 10. Evidence



Evidence is stored in:



evidence/06-identity-risk/



\## 11. Limitations and Future Improvements



This is a portfolio implementation, not a production-ready identity risk platform.



Future improvements include:

\- Reviewer identity derived from authenticated sessions.

\- Scheduled and event-driven risk scans.

\- Configurable thresholds and risk policies.

\- Risk scoring and prioritization.

\- Automated remediation integrations.

\- Exportable reports.

\- Risk trend analytics.

\- Stronger audit-log integrity and authorization.



