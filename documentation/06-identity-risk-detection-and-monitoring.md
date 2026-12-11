# Identity Risk Detection and Monitoring

## 1. Overview

The Identity Risk Detection and Monitoring module identifies identity-related risks arising from employee account status, access assignments, inactivity and excessive privileges.

It provides visibility into potentially risky identities and allows findings to be reviewed and tracked.

## 2. Risk Detection Rules

The platform implements six identity risk detection rules:

| Rule ID | Detection Condition | Risk Level |
|---|---|---|
| RISK-001 | Terminated employees with active access | Critical |
| RISK-002 | Inactive employees with active access | High |
| RISK-003 | Dormant identities with no recent activity | Medium |
| RISK-004 | Sensitive administrative access assigned outside IT | High |
| RISK-005 | Employees with eight or more active entitlements | Medium |
| RISK-006 | Active employees with active access assignments but no department | High |

These rules help identify access conditions that may require investigation or corrective action.

## 3. Risk Scanning

The platform provides a scanning process that evaluates employee identities and their access assignments against the configured risk rules.

Detected risks are stored as identity risk findings.

Repeated scans update existing findings rather than unnecessarily creating duplicate records for the same employee and rule.

Resolved findings can reopen when the associated risk condition reappears.

## 4. Finding Management

Identity risk findings support a review workflow with the following statuses:

- **Open:** A risk has been detected and requires review.
- **Under Review:** The finding is being investigated.
- **Resolved:** The identified risk has been addressed.
- **Accepted Risk:** The organization has accepted the identified risk.

Review decisions are recorded to support tracking and accountability.

## 5. Monitoring and Reporting

The module provides:

- Identity risk dashboard.
- Configured risk policies.
- Risk findings inventory.
- Risk summaries.
- Detailed identity risk reports.

These features help reviewers monitor identity risks and track their resolution status.

## 6. Implementation

The module was implemented using:

- `IdentityRiskFinding` model for persistent risk records.
- FastAPI endpoints for risk scanning, finding retrieval, decision updates, summaries, and reporting.
- PostgreSQL for storing findings.
- React-based Identity Risk Center for monitoring and review.

## 7. Evidence

Screenshots documenting this module are available in:

`evidence/06-identity-risk/`

The evidence includes the identity risk dashboard, risk policies and risk findings inventory.
