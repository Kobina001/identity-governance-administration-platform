# Segregation of Duties (SoD)

## 1. Overview

The Segregation of Duties (SoD) module identifies conflicting access combinations that could create opportunities for fraud, unauthorized activities or misuse of privileges.

It helps the organization detect and review situations where an employee holds permissions that should be separated.

## 2. SoD Rules

The platform supports rules that define incompatible entitlement combinations.

Three sample rules are implemented:

| Rule ID | Conflicting Entitlements | Risk Level |
|---|---|---|
| SOD-001 | PAYMENT_CREATE + PAYMENT_APPROVE | Critical |
| SOD-002 | USER_ADMIN + USER_ACCESS_APPROVE | High |
| SOD-003 | VENDOR_CREATE + VENDOR_APPROVE | High |

These rules demonstrate conflicts involving financial transactions, user administration and vendor management.

## 3. Conflict Detection

The SoD scanning process evaluates active employee access assignments against the configured rules.

When an employee holds both entitlements defined by a rule, the platform identifies the combination as a potential segregation of duties conflict.

Detected conflicts are stored as findings for further review.

## 4. Finding Management

The platform provides a workflow for managing detected SoD findings.

Findings support the following statuses:

- **Open:** A conflict has been identified and is awaiting review.
- **Under Review:** A reviewer is investigating the conflict.
- **Resolved:** The conflict has been addressed.
- **Accepted Risk:** The organization has formally accepted the identified risk.

Review notes are required when updating finding statuses.

## 5. Reporting and Monitoring

The SoD module provides summary information about detected conflicts, their risk classifications and their review status.

It also supports reporting to help reviewers monitor outstanding and resolved conflicts.

## 6. Implementation

The module was implemented using:

- `SodRule` model for segregation of duties rules.
- `SodFinding` model for detected conflicts.
- FastAPI endpoints for rule initialization, scanning, finding retrieval, status updates, summaries, and reports.
- React-based SoD Center for monitoring and managing findings.

## 7. Evidence

Screenshots documenting this module are available in:

`evidence/05-segregation-of-duties/`

The evidence includes the SoD dashboard, critical conflict, configured rules, and high-risk conflicts.
