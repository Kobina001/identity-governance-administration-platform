
import { useEffect, useMemo, useState } from "react";
import "./reporting.css";

const API = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

const REPORTS = [
  { id: "overview", label: "Overview" },
  { id: "identities", label: "Identities" },
  { id: "access", label: "Access" },
  { id: "certifications", label: "Certifications" },
  { id: "sod", label: "Segregation of Duties" },
  { id: "identity-risk", label: "Identity Risk" },
  { id: "audit", label: "Audit Activity" },
];

async function getReport(path) {
  const response = await fetch(`${API}/api/v1/reports/${path}`);
  if (!response.ok) {
    const message = await response.text();
    throw new Error(message || `Request failed: ${response.status}`);
  }
  return response.json();
}

function Metric({ label, value, note, tone = "default" }) {
  return (
    <div className={`report-metric ${tone}`}>
      <span>{label}</span>
      <strong>{value ?? "—"}</strong>
      {note && <small>{note}</small>}
    </div>
  );
}

function SectionHeading({ title, description, action }) {
  return (
    <div className="report-section-heading">
      <div>
        <h2>{title}</h2>
        {description && <p>{description}</p>}
      </div>
      {action}
    </div>
  );
}

function DataTable({ columns, rows, emptyMessage = "No records available." }) {
  if (!rows?.length) {
    return <div className="report-empty">{emptyMessage}</div>;
  }

  return (
    <div className="report-table-wrap">
      <table className="report-table">
        <thead>
          <tr>
            {columns.map((column) => (
              <th key={column.key}>{column.label}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, index) => (
            <tr key={row.id ?? row.employee_id ?? row.code ?? index}>
              {columns.map((column) => {
                const value = row[column.key];
                return (
                  <td key={column.key}>
                    {column.render
                      ? column.render(value, row)
                      : value === null || value === undefined || value === ""
                        ? "—"
                        : String(value)}
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function Pill({ value }) {
  const text = String(value ?? "unknown");
  const normalized = text.toLowerCase().replaceAll(" ", "-");
  return <span className={`report-pill ${normalized}`}>{text.replaceAll("_", " ")}</span>;
}

function Breakdown({ title, data }) {
  const entries = Object.entries(data || {});
  const max = Math.max(1, ...entries.map(([, value]) => Number(value) || 0));

  return (
    <div className="report-panel">
      <h3>{title}</h3>
      {entries.length === 0 ? (
        <p className="report-muted">No breakdown data available.</p>
      ) : (
        <div className="report-breakdown">
          {entries.map(([label, value]) => (
            <div className="breakdown-row" key={label}>
              <div className="breakdown-label">
                <span>{label.replaceAll("_", " ")}</span>
                <strong>{value}</strong>
              </div>
              <div className="breakdown-track">
                <div
                  className="breakdown-fill"
                  style={{ width: `${(Number(value) / max) * 100}%` }}
                />
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

export default function ReportingCenter() {
  const [activeReport, setActiveReport] = useState("overview");
  const [dashboard, setDashboard] = useState(null);
  const [reports, setReports] = useState({});
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState("");

  async function loadReports(isRefresh = false) {
    if (isRefresh) setRefreshing(true);
    else setLoading(true);

    setError("");

    const requests = [
      ["dashboard", "dashboard"],
      ["identities", "identities"],
      ["access", "access"],
      ["certifications", "certifications"],
      ["sod", "sod"],
      ["identity-risk", "identity-risk"],
      ["audit", "audit?limit=100"],
    ];

    const results = await Promise.allSettled(
      requests.map(([, path]) => getReport(path))
    );

    const nextReports = {};
    const failures = [];

    results.forEach((result, index) => {
      const key = requests[index][0];
      if (result.status === "fulfilled") {
        nextReports[key] = result.value;
      } else {
        failures.push(`${key}: ${result.reason?.message || "Could not load"}`);
      }
    });

    setReports(nextReports);
    setDashboard(nextReports.dashboard || null);

    if (failures.length) {
      setError(
        `Some reports could not be loaded. ${failures.join(" | ")}`
      );
    }

    setLoading(false);
    setRefreshing(false);
  }

  useEffect(() => {
    loadReports();
  }, []);

  const current = reports[activeReport];

  const generatedAt = dashboard?.generated_at
    ? new Date(dashboard.generated_at).toLocaleString()
    : "Not available";

  function exportReport(type) {
    window.open(
      `${API}/api/v1/reports/export/${type}`,
      "_blank",
      "noopener,noreferrer"
    );
  }

  const identityColumns = [
    { key: "employee_number", label: "Employee ID" },
    { key: "name", label: "Employee" },
    { key: "email", label: "Email" },
    { key: "job_title", label: "Job title" },
    { key: "department", label: "Department" },
    { key: "status", label: "Status", render: (v) => <Pill value={v} /> },
  ];

  const accessColumns = [
    { key: "code", label: "Entitlement code" },
    { key: "name", label: "Entitlement" },
    { key: "application", label: "Application" },
    { key: "risk_level", label: "Risk", render: (v) => <Pill value={v} /> },
    { key: "active_assignments", label: "Active assignments" },
  ];

  const campaignColumns = [
    { key: "name", label: "Campaign" },
    { key: "status", label: "Status", render: (v) => <Pill value={v} /> },
    { key: "total_review_decisions", label: "Decisions" },
    { key: "certified", label: "Certified" },
    { key: "revoked", label: "Revoked" },
    { key: "pending", label: "Pending" },
    { key: "due_date", label: "Due date" },
  ];

  const conflictColumns = [
    { key: "employee_number", label: "Employee ID" },
    { key: "employee_name", label: "Employee" },
    { key: "rule_code", label: "Rule" },
    { key: "rule_name", label: "Conflict" },
    { key: "severity", label: "Severity", render: (v) => <Pill value={v} /> },
  ];

  const riskColumns = [
    { key: "rule_code", label: "Rule" },
    { key: "rule_name", label: "Finding" },
    { key: "employee_id", label: "Employee record ID" },
    { key: "severity", label: "Severity", render: (v) => <Pill value={v} /> },
    { key: "status", label: "Status", render: (v) => <Pill value={v} /> },
    { key: "last_detected_at", label: "Last detected" },
  ];

  const auditColumns = [
    { key: "created_at", label: "Date and time" },
    { key: "actor", label: "Actor" },
    { key: "action", label: "Action" },
    { key: "entity_type", label: "Entity type" },
    { key: "entity_id", label: "Entity ID" },
    { key: "details", label: "Details" },
  ];

  const identityDepartments = useMemo(
    () => reports.identities?.department_breakdown || [],
    [reports.identities]
  );

  if (loading) {
    return <div className="report-loading">Loading enterprise reports...</div>;
  }

  return (
    <main className="reporting-center">
      <header className="report-page-header">
        <div>
          <div className="report-eyebrow">IDENTITY GOVERNANCE / ANALYTICS</div>
          <h1>Enterprise Reporting</h1>
          <p>
            Centralised visibility into identities, access, governance,
            compliance and identity risk.
          </p>
          <small>Last generated: {generatedAt}</small>
        </div>

        <div className="report-header-actions">
          <button
            className="report-button secondary"
            onClick={() => loadReports(true)}
            disabled={refreshing}
          >
            {refreshing ? "Refreshing..." : "↻ Refresh reports"}
          </button>
        </div>
      </header>

      {error && <div className="report-error">{error}</div>}

      <nav className="report-tabs">
        {REPORTS.map((report) => (
          <button
            key={report.id}
            className={activeReport === report.id ? "active" : ""}
            onClick={() => setActiveReport(report.id)}
          >
            {report.label}
          </button>
        ))}
      </nav>

      {activeReport === "overview" && dashboard && (
        <section className="report-content">
          <SectionHeading
            title="Governance overview"
            description="A consolidated view of your current IGA environment."
          />

          <div className="report-metric-grid">
            <Metric
              label="Total identities"
              value={dashboard.identities?.total}
              note={`${dashboard.identities?.active ?? 0} active`}
            />
            <Metric
              label="Active access assignments"
              value={dashboard.access?.active_assignments}
              note={`${dashboard.access?.total_entitlements ?? 0} entitlements`}
            />
            <Metric
              label="Pending access requests"
              value={dashboard.requests?.pending}
              note={`${dashboard.requests?.total ?? 0} total requests`}
              tone="warning"
            />
            <Metric
              label="Open identity risks"
              value={dashboard.identity_risk?.open_findings}
              note={`${dashboard.identity_risk?.critical ?? 0} critical`}
              tone="danger"
            />
            <Metric
              label="Current SoD conflicts"
              value={dashboard.segregation_of_duties?.current_conflicts}
              note={`${dashboard.segregation_of_duties?.active_rules ?? 0} active rules`}
              tone="warning"
            />
            <Metric
              label="Certification campaigns"
              value={dashboard.certifications?.total_campaigns}
              note={`${dashboard.certifications?.completed ?? 0} completed`}
            />
          </div>

          <div className="report-two-column">
            <Breakdown
              title="Identity status"
              data={{
                active: dashboard.identities?.active || 0,
                inactive: dashboard.identities?.inactive || 0,
                terminated: dashboard.identities?.terminated || 0,
              }}
            />
            <Breakdown
              title="Identity-risk severity"
              data={{
                critical: dashboard.identity_risk?.critical || 0,
                high: dashboard.identity_risk?.high || 0,
                medium: reports["identity-risk"]?.severity_breakdown?.medium || 0,
              }}
            />
          </div>

          <div className="report-two-column">
            <Breakdown
              title="Access request outcomes"
              data={{
                pending: dashboard.requests?.pending || 0,
                approved: dashboard.requests?.approved || 0,
                rejected: dashboard.requests?.rejected || 0,
              }}
            />
            <Breakdown
              title="Certification campaign status"
              data={{
                in_progress: dashboard.certifications?.in_progress || 0,
                completed: dashboard.certifications?.completed || 0,
              }}
            />
          </div>
        </section>
      )}

      {activeReport === "identities" && current && (
        <section className="report-content">
          <SectionHeading
            title="Identity report"
            description="Employee identities and their current organisational status."
            action={<button className="report-button" onClick={() => exportReport("identities")}>↓ Export CSV</button>}
          />
          <div className="report-metric-grid compact">
            <Metric label="Total identities" value={current.total_identities} />
            <Metric label="Active" value={current.status_breakdown?.active || 0} />
            <Metric label="Inactive" value={current.status_breakdown?.inactive || 0} />
            <Metric label="Terminated" value={current.status_breakdown?.terminated || 0} />
          </div>
          <Breakdown
            title="Identity distribution by department"
            data={Object.fromEntries(
              identityDepartments.map((item) => [item.department, item.total])
            )}
          />
          <SectionHeading title="Identity inventory" />
          <DataTable columns={identityColumns} rows={current.identities} />
        </section>
      )}

      {activeReport === "access" && current && (
        <section className="report-content">
          <SectionHeading
            title="Access report"
            description="Entitlement catalogue usage and assignment distribution."
            action={<button className="report-button" onClick={() => exportReport("access")}>↓ Export CSV</button>}
          />
          <div className="report-metric-grid compact">
            <Metric label="Entitlements" value={current.total_entitlements} />
            <Metric label="All assignments" value={current.total_assignments} />
            <Metric label="Active assignments" value={current.active_assignments} />
            <Metric label="Revoked assignments" value={current.revoked_assignments} />
          </div>
          <Breakdown title="Assignment source" data={current.assignments_by_source} />
          <SectionHeading title="Entitlement usage" />
          <DataTable columns={accessColumns} rows={current.entitlements} />
        </section>
      )}

      {activeReport === "certifications" && current && (
        <section className="report-content">
          <SectionHeading
            title="Access certification report"
            description="Campaign progress and access-review decisions."
            action={<button className="report-button" onClick={() => exportReport("certifications")}>↓ Export CSV</button>}
          />
          <div className="report-metric-grid compact">
            <Metric label="Campaigns" value={current.total_campaigns} />
            <Metric label="In progress" value={current.in_progress} />
            <Metric label="Completed" value={current.completed} />
          </div>
          <Breakdown title="Review decisions" data={current.decision_breakdown} />
          <SectionHeading title="Campaign inventory" />
          <DataTable columns={campaignColumns} rows={current.campaigns} />
        </section>
      )}

      {activeReport === "sod" && current && (
        <section className="report-content">
          <SectionHeading
            title="Segregation of duties report"
            description="Current conflicts calculated from active assignments and active SoD rules."
            action={<button className="report-button" onClick={() => exportReport("sod")}>↓ Export CSV</button>}
          />
          <div className="report-metric-grid compact">
            <Metric label="Total rules" value={current.total_rules} />
            <Metric label="Active rules" value={current.active_rules} />
            <Metric label="Inactive rules" value={current.inactive_rules} />
            <Metric label="Current conflicts" value={current.current_conflicts} tone="danger" />
          </div>
          <Breakdown title="Conflict severity" data={current.severity_breakdown} />
          <SectionHeading title="Current conflict inventory" />
          <DataTable columns={conflictColumns} rows={current.conflicts} />
          <SectionHeading title="Configured SoD rules" />
          <DataTable
            columns={[
              { key: "code", label: "Rule code" },
              { key: "name", label: "Rule" },
              { key: "description", label: "Description" },
              { key: "severity", label: "Severity", render: (v) => <Pill value={v} /> },
              { key: "active", label: "Active", render: (v) => <Pill value={v ? "Active" : "Inactive"} /> },
            ]}
            rows={current.rules}
          />
        </section>
      )}

      {activeReport === "identity-risk" && current && (
        <section className="report-content">
          <SectionHeading
            title="Identity-risk report"
            description="Findings detected by the Stage 6 identity-risk engine."
            action={<button className="report-button" onClick={() => exportReport("identity-risk")}>↓ Export CSV</button>}
          />
          <div className="report-metric-grid compact">
            <Metric label="Total findings" value={current.total_findings} />
            <Metric label="Open" value={current.status_breakdown?.open || 0} tone="warning" />
            <Metric label="Under review" value={current.status_breakdown?.under_review || 0} />
            <Metric label="Resolved" value={current.status_breakdown?.resolved || 0} />
          </div>
          <Breakdown title="Findings by severity" data={current.severity_breakdown} />
          <Breakdown title="Findings by rule" data={current.rule_breakdown} />
          <SectionHeading title="Identity-risk findings" />
          <DataTable columns={riskColumns} rows={current.findings} />
        </section>
      )}

      {activeReport === "audit" && current && (
        <section className="report-content">
          <SectionHeading
            title="Audit activity report"
            description="Recent recorded governance and administrative events."
            action={<button className="report-button" onClick={() => exportReport("audit")}>↓ Export CSV</button>}
          />
          <div className="report-metric-grid compact">
            <Metric label="Total audit events" value={current.total_events} />
            <Metric label="Returned events" value={current.returned_events} />
            <Metric label="Action types" value={Object.keys(current.action_breakdown || {}).length} />
            <Metric label="Entity types" value={Object.keys(current.entity_type_breakdown || {}).length} />
          </div>
          <Breakdown title="Activity by action" data={current.action_breakdown} />
          <Breakdown title="Activity by entity type" data={current.entity_type_breakdown} />
          <SectionHeading title="Recent audit events" />
          <DataTable columns={auditColumns} rows={current.events} />
        </section>
      )}

      {!current && activeReport !== "overview" && (
        <div className="report-empty">
          This report could not be loaded. Use Refresh reports to try again.
        </div>
      )}

      <footer className="report-footer">
        Enterprise Identity Governance and Administration Platform
        <span>Reporting module · Stage 7</span>
      </footer>
    </main>
  );
}
