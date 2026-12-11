
import { useCallback, useEffect, useState } from "react";
import "./identity-risk.css";

const API = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

async function api(path, options = {}) {
  const response = await fetch(`${API}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });

  const data = await response.json().catch(() => ({}));

  if (!response.ok) {
    throw new Error(data.detail || `Request failed: ${response.status}`);
  }

  return data;
}

function Severity({ value }) {
  return (
    <span className={`risk-pill risk-${value || "unknown"}`}>
      {value || "Unknown"}
    </span>
  );
}

function Status({ value }) {
  return (
    <span className={`risk-pill risk-status-${value || "unknown"}`}>
      {(value || "unknown").replaceAll("_", " ")}
    </span>
  );
}

const ruleDescriptions = [
  ["RISK-001", "Terminated employee with active access", "Critical"],
  ["RISK-002", "Inactive employee with active access", "High"],
  ["RISK-003", "Dormant identity with active access", "Medium"],
  ["RISK-004", "Sensitive administrative access outside IT", "High"],
  ["RISK-005", "Excessive active entitlements", "Medium"],
  ["RISK-006", "Identity with access but no department", "High"],
];

export default function IdentityRiskCenter() {
  const [reviewer, setReviewer] = useState("11");
  const [summary, setSummary] = useState(null);
  const [findings, setFindings] = useState([]);
  const [severityFilter, setSeverityFilter] = useState("all");
  const [statusFilter, setStatusFilter] = useState("all");
  const [categoryFilter, setCategoryFilter] = useState("all");
  const [selected, setSelected] = useState(null);
  const [nextStatus, setNextStatus] = useState("under_review");
  const [notes, setNotes] = useState("");
  const [loading, setLoading] = useState(false);
  const [scanning, setScanning] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  const loadData = useCallback(async () => {
    setLoading(true);
    setError("");

    try {
      const [summaryData, findingsData] = await Promise.all([
        api("/api/v1/identity-risk/summary"),
        api("/api/v1/identity-risk/findings"),
      ]);

      setSummary(summaryData);
      setFindings(findingsData);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadData();
  }, [loadData]);

  async function runScan() {
    setScanning(true);
    setError("");
    setMessage("");

    try {
      const result = await api(
        `/api/v1/identity-risk/scan?actor_employee_id=${reviewer}`,
        { method: "POST" }
      );

      setMessage(
        `Scan completed. ${result.employees_evaluated} identities evaluated; ` +
        `${result.findings_detected} risks detected; ` +
        `${result.new_findings} new findings; ` +
        `${result.reopened_findings} reopened.`
      );

      setSelected(null);
      await loadData();
    } catch (err) {
      setError(err.message);
    } finally {
      setScanning(false);
    }
  }

  async function saveDecision() {
    if (!selected) return;

    setError("");
    setMessage("");

    try {
      await api(
        `/api/v1/identity-risk/findings/${selected.id}/decision`,
        {
          method: "PATCH",
          body: JSON.stringify({
            actor_employee_id: Number(reviewer),
            status: nextStatus,
            resolution_notes: notes,
          }),
        }
      );

      setMessage(`Risk finding #${selected.id} updated successfully.`);
      setSelected(null);
      setNotes("");
      await loadData();
    } catch (err) {
      setError(err.message);
    }
  }

  const visibleFindings = findings.filter((item) => {
    return (
      (severityFilter === "all" || item.severity === severityFilter) &&
      (statusFilter === "all" || item.status === statusFilter) &&
      (categoryFilter === "all" || item.category === categoryFilter)
    );
  });

  return (
    <main className="identity-risk-page">
      <header className="risk-heading">
        <div>
          <div className="risk-eyebrow">IDENTITY GOVERNANCE / RISK INTELLIGENCE</div>
          <h1>Identity Risk Centre</h1>
          <p>
            Identify risky identities, excessive permissions and
            inappropriate access conditions across the enterprise.
          </p>
        </div>

        <div className="risk-actions">
          <button className="risk-button secondary" onClick={loadData}>
            Refresh
          </button>
          <button
            className="risk-button primary"
            onClick={runScan}
            disabled={scanning}
          >
            {scanning ? "Scanning..." : "Run risk assessment"}
          </button>
        </div>
      </header>

      {error && <div className="risk-alert error">{error}</div>}
      {message && <div className="risk-alert success">{message}</div>}

      <section className="risk-reviewer">
        <div>
          <strong>Authorized reviewer</strong>
          <p>Use an active employee with USER_ACCESS_APPROVE.</p>
        </div>
        <input
          type="number"
          min="1"
          value={reviewer}
          onChange={(event) => setReviewer(event.target.value)}
          aria-label="Reviewer employee database ID"
        />
      </section>

      <section className="risk-metrics">
        <article>
          <span>Total findings</span>
          <strong>{summary?.total_findings ?? "—"}</strong>
        </article>
        <article>
          <span>Critical risks</span>
          <strong className="critical">{summary?.critical ?? "—"}</strong>
        </article>
        <article>
          <span>High risks</span>
          <strong className="high">{summary?.high ?? "—"}</strong>
        </article>
        <article>
          <span>Medium risks</span>
          <strong className="medium">{summary?.medium ?? "—"}</strong>
        </article>
        <article>
          <span>Affected identities</span>
          <strong>{summary?.affected_employees ?? "—"}</strong>
        </article>
        <article>
          <span>Open findings</span>
          <strong>{summary?.open_findings ?? "—"}</strong>
        </article>
      </section>

      <section className="risk-section">
        <div className="risk-section-heading">
          <div>
            <h2>Detection policies</h2>
            <p>Risk conditions evaluated by the assessment engine.</p>
          </div>
          <span>6 monitoring rules</span>
        </div>

        <div className="risk-rule-grid">
          {ruleDescriptions.map(([code, description, severity]) => (
            <article className="risk-rule" key={code}>
              <div className="risk-rule-top">
                <span>{code}</span>
                <Severity value={severity.toLowerCase()} />
              </div>
              <h3>{description}</h3>
              <p>Evaluated during each identity risk assessment.</p>
            </article>
          ))}
        </div>
      </section>

      <section className="risk-section">
        <div className="risk-section-heading">
          <div>
            <h2>Risk findings</h2>
            <p>
              Review detected identity risks and document the governance outcome.
            </p>
          </div>
          <span>{visibleFindings.length} displayed</span>
        </div>

        <div className="risk-filters">
          <label>
            Severity
            <select
              value={severityFilter}
              onChange={(event) => setSeverityFilter(event.target.value)}
            >
              <option value="all">All severities</option>
              <option value="critical">Critical</option>
              <option value="high">High</option>
              <option value="medium">Medium</option>
              <option value="low">Low</option>
            </select>
          </label>

          <label>
            Status
            <select
              value={statusFilter}
              onChange={(event) => setStatusFilter(event.target.value)}
            >
              <option value="all">All statuses</option>
              <option value="open">Open</option>
              <option value="under_review">Under review</option>
              <option value="resolved">Resolved</option>
              <option value="accepted_risk">Accepted risk</option>
            </select>
          </label>

          <label>
            Category
            <select
              value={categoryFilter}
              onChange={(event) => setCategoryFilter(event.target.value)}
            >
              <option value="all">All categories</option>
              <option value="employment_status">Employment status</option>
              <option value="account_activity">Account activity</option>
              <option value="privileged_access">Privileged access</option>
              <option value="excessive_access">Excessive access</option>
              <option value="identity_data_quality">Identity data quality</option>
            </select>
          </label>
        </div>

        {loading ? (
          <div className="risk-empty">Loading risk findings...</div>
        ) : visibleFindings.length === 0 ? (
          <div className="risk-empty">
            No findings match these filters. Run an identity risk assessment
            to evaluate the employee repository.
          </div>
        ) : (
          <div className="risk-table-wrap">
            <table className="risk-table">
              <thead>
                <tr>
                  <th>Employee</th>
                  <th>Risk condition</th>
                  <th>Category</th>
                  <th>Severity</th>
                  <th>Status</th>
                  <th>Last detected</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {visibleFindings.map((item) => (
                  <tr key={item.id}>
                    <td>
                      <strong>{item.employee.name}</strong>
                      <small>{item.employee.employee_id}</small>
                    </td>
                    <td>
                      <strong>{item.rule_code}</strong>
                      <small>{item.rule_name}</small>
                    </td>
                    <td>{item.category.replaceAll("_", " ")}</td>
                    <td><Severity value={item.severity} /></td>
                    <td><Status value={item.status} /></td>
                    <td>
                      {item.last_detected_at
                        ? new Date(item.last_detected_at).toLocaleString()
                        : "—"}
                    </td>
                    <td>
                      <button
                        className="risk-link"
                        onClick={() => {
                          setSelected(item);
                          setNextStatus(
                            item.status === "open"
                              ? "under_review"
                              : "resolved"
                          );
                          setNotes("");
                        }}
                      >
                        Review
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {selected && (
        <div className="risk-modal-backdrop">
          <section className="risk-modal">
            <div className="risk-modal-heading">
              <div>
                <span className="risk-eyebrow">
                  {selected.rule_code} / FINDING #{selected.id}
                </span>
                <h2>Identity risk review</h2>
              </div>
              <button
                className="risk-close"
                onClick={() => setSelected(null)}
                aria-label="Close review"
              >
                ×
              </button>
            </div>

            <div className="risk-detail-grid">
              <div>
                <span>Employee</span>
                <strong>{selected.employee.name}</strong>
                <small>{selected.employee.employee_id}</small>
              </div>
              <div>
                <span>Job title</span>
                <strong>{selected.employee.job_title || "Not recorded"}</strong>
                <small>{selected.employee.department || "No department"}</small>
              </div>
              <div>
                <span>Employment status</span>
                <strong>{selected.employee.employment_status}</strong>
                <small>{selected.employee.email}</small>
              </div>
              <div>
                <span>Severity / status</span>
                <strong><Severity value={selected.severity} /></strong>
                <small><Status value={selected.status} /></small>
              </div>
            </div>

            <div className="risk-description">
              <strong>{selected.rule_name}</strong>
              <p>{selected.description}</p>
            </div>

            <div className="risk-evidence">
              <strong>Detection evidence</strong>
              <pre>{JSON.stringify(selected.evidence, null, 2)}</pre>
            </div>

            <label className="risk-form-label">
              Review outcome
              <select
                value={nextStatus}
                onChange={(event) => setNextStatus(event.target.value)}
              >
                {selected.status === "open" && (
                  <option value="under_review">Move to under review</option>
                )}
                {selected.status === "under_review" && (
                  <>
                    <option value="resolved">Resolve finding</option>
                    <option value="accepted_risk">Accept risk</option>
                  </>
                )}
              </select>
            </label>

            <label className="risk-form-label">
              Review notes / remediation justification
              <textarea
                rows="4"
                value={notes}
                onChange={(event) => setNotes(event.target.value)}
                placeholder="Describe the investigation, remediation or accepted-risk justification..."
              />
            </label>

            <div className="risk-modal-actions">
              <button
                className="risk-button secondary"
                onClick={() => setSelected(null)}
              >
                Cancel
              </button>
              <button
                className="risk-button primary"
                disabled={notes.trim().length < 5}
                onClick={saveDecision}
              >
                Save review decision
              </button>
            </div>
          </section>
        </div>
      )}
    </main>
  );
}
