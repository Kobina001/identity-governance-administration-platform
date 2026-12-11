# Access Certification

## 1. Overview

The Access Certification module supports periodic reviews of employee access to determine whether assigned entitlements are still appropriate.

It helps managers and IGA reviewers identify access that should be retained or revoked.

## 2. Certification Campaigns

The platform allows authorized reviewers to create access certification campaigns.

When a campaign is created, the system captures a snapshot of existing employee-entitlement assignments for review.

This provides a record of the access included in the campaign, even when assignment statuses change later.

## 3. Review Workflow

The certification process supports two reviewer types:

- **Managers:** Review access assigned to their direct reports.
- **IGA Reviewers:** Review access across the organization.

Reviewers can access their assigned review items and examine the employee's entitlements before making a decision.

## 4. Certification Decisions

Each review item supports two decisions:

- **Certify:** Confirms that the access is still appropriate. Certification requires an active employee and an active access assignment.
- **Revoke:** Revokes the access assignment while preserving its historical record.

Review decisions include reviewer information, comments and timestamps.

## 5. Campaign Tracking and Reporting

The platform tracks campaign progress and maintains review outcomes.

A campaign remains in progress while review items are pending. It is marked completed once all review items have received decisions.

Certification reports provide an overview of review activity and outcomes.

## 6. Implementation

The module uses:

- `Certification` model
- `CertificationDecision` model
- FastAPI endpoints for campaign creation, review retrieval, decisions, and reporting.
- React-based Certification Center.

## 7. Evidence

Screenshots documenting this module are available in:

`evidence/04-access-certification/`

The evidence includes the certification dashboard, campaign creation, review queue, certified access, revoked access and certification report.
