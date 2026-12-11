# Enterprise Reporting and Analytics

## 1. Overview

The Enterprise Reporting and Analytics module provides centralized visibility into identity records, access assignments, certification activities, segregation of duties conflicts and identity-related risks.

It brings together governance information to support access oversight, monitoring and reporting.

## 2. Reporting Capabilities

The platform provides five main report categories:

### Identity Report
Provides information about employee identities and their organizational details.

### Access Report
Provides visibility into employee access assignments and entitlement distribution.

### Certification Report
Summarizes access certification activities and review outcomes.

### SoD Report
Provides information about segregation of duties conflicts and their risk classifications.

### Identity Risk Report
Summarizes detected identity risks and their review statuses.

## 3. Dashboard and Analytics

The reporting dashboard presents key governance metrics to provide an overview of the platform's identity and access governance activities.

The reporting interface organizes information into dedicated report views, allowing users to examine different areas of the platform.

## 4. CSV Export

The module supports exporting report data into CSV files for further analysis and recordkeeping.

The exported reports are:

- `iga-identities-report.csv`
- `iga-access-report.csv`
- `iga-certifications-report.csv`
- `iga-sod-report.csv`
- `iga-identity-risk-report.csv`

These files are available in the project's `reports/` directory.

## 5. Implementation

The module was implemented using:

- FastAPI endpoints for dashboard metrics and report retrieval.
- SQLAlchemy queries for retrieving and aggregating governance data.
- CSV export functionality.
- React-based Reporting Center for displaying reports and analytics.

## 6. Evidence

Screenshots documenting this module are available in:

`evidence/07-enterprise-reporting/`

The exported CSV reports are available in:

`reports/`

## 7. Purpose

The reporting module demonstrates how identity governance data can be consolidated into useful reports to support access reviews, risk monitoring, audit activities and organizational oversight.
