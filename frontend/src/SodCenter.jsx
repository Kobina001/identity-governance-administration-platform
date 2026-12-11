
import { useCallback, useEffect, useState } from "react";
import "./sod.css";

const API = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";
const DEFAULT_REVIEWER = "11";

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
    <span className={`sod-pill sod-${value || "unknown"}`}>
      {value || "Unknown"}
    </span>
  );
}

function Status({ value }) {
  return (
    <span className={`sod-pill sod-status-${value || "unknown"}`}>
      {(value || "unknown").replaceAll("_", " ")}
    </span>
  );
}

export default function SodCenter() {
  const [reviewer, setReviewer] = useState(DEFAULT_REVIEWER);
  const [summary, setSummary] = useState(null);
  const [rules, setRules] = useState([]);
  const [findings, setFindings] = useState([]);
  const [filterStatus, setFilterStatus] = useState("all");
  const [filterSeverity, setFilterSeverity] = useState("all");
  const [selected, setSelected] = useState(null);
  const [resolutionNotes, setResolutionNotes] = useState("");
  const [nextStatus, setNextStatus] = useState("under_review");
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const loadData = useCallback(async () => {
    setLoading(true);
    setError("");

    try {
      const [summaryData, rulesData, findingsData] = await Promise.all([
        api("/api/v1/sod/summary"),
        api("/api/v1/sod/rules"),
        api("/api/v1/sod/findings"),
      ]);

      setSummary(summaryData);
      setRules(rulesData);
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

  async function initializeRules() {
    setError("");
    setMessage("");

    try {
      const result = await api(
        `/api/v1/sod/rules/initialize?actor_employee_id=${reviewer}`,
        { method: "POST" }
      );

      setMessage(
        `Rules initialized. Created: ${result.created.length}; already present: ${result.already_existing.length}.`
      );

      await loadData();
    } catch (err) {
      setError(err.message);
    }
  }

  async function runScan() {
    setError("");
    setMessage("");

    try {
      const result = await api(
        `/api/v1/sod/scan?actor_employee_id=${reviewer}`,
        { method: "POST" }
      );

      setMessage(
        `Scan completed. ${result.findings_detected} conflicts detected; ${result.new_findings} new findings created.`
      );

      setSelected(null);
      await loadData();
    } catch (err) {
      setError(err.message);
    }
  }

  async function updateFinding() {
    if (!selected) return;

    setError("");
    setMessage("");

    try {
      await api(
        `/api/v1/sod/findings/${selected.id}/status`,
        {
          method: "PATCH",
          body: JSON.stringify({
            actor_employee_id: Number(reviewer),
            status: nextStatus,
            resolution_notes: resolutionNotes,
          }),
        }
      );

      setMessage(`Finding #${selected.id} updated successfully.`);
      setSelected(null);
      setResolutionNotes("");
      await loadData();
    } catch (err) {
      setError(err.message);
    }
  }

  const visibleFindings = findings.filter((finding) => {
    const statusMatches =
      filterStatus === "all" || finding.status === filterStatus;

    const severityMatches =
      filterSeverity === "all" ||
      finding.rule.severity === filterSeverity;

    return statusMatches && severityMatches;
  });

  return (
    <main className="sod-page">
      <div className="sod-heading">
        <div>
          <div className="sod-eyebrow">IDENTITY GOVERNANCE / CONTROL MONITORING</div>
          <h1>Segregation of Duties</h1>
          <p>
            Detect conflicting access combinations and manage governance
            findings across the enterprise.
          </p>
        </div>

        <div className="sod-actions">
          <button className="sod-button secondary" onClick={loadData}>
            Refresh
          </button>
          <button className="sod-button secondary" onClick={initializeRules}>
            Initialize rules
          </button>
          <button className="sod-button primary" onClick={runScan}>
            Run SoD scan
          </button>
        </div>
      </div>

      {error && <div className="sod-alert error">{error}</div>}
      {message && <div className="sod-alert success">{message}</div>}

      <section className="sod-reviewer">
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

      <section className="sod-metrics">
        <article className="sod-metric">
          <span>Total findings</span>
          <strong>{summary?.total_findings ?? "—"}</strong>
        </article>
        <article className="sod-metric">
          <span>Critical conflicts</span>
          <strong className="danger">
            {summary?.critical ?? "—"}
          </strong>
        </article>
        <article className="sod-metric">
          <span>High conflicts</span>
          <strong className="warning">
            {summary?.high ?? "—"}
          </strong>
        </article>
        <article className="sod-metric">
          <span>Affected employees</span>
          <strong>{summary?.affected_employees ?? "—"}</strong>
        </article>
        <article className="sod-metric">
          <span>Under review</span>
          <strong>{summary?.under_review ?? "—"}</strong>
        </article>
        <article className="sod-metric">
          <span>Resolved</span>
          <strong>{summary?.resolved ?? "—"}</strong>
        </article>
      </section>

      <section className="sod-section">
        <div className="sod-section-heading">
          <div>
            <h2>Detection rules</h2>
            <p>Active combinations monitored by the SoD engine.</p>
          </div>
          <span>{rules.length} rules configured</span>
        </div>

        <div className="sod-rule-grid">
          {rules.map((rule) => (
            <article className="sod-rule-card" key={rule.id}>
              <div className="sod-rule-top">
                <span className="sod-rule-code">{rule.code}</span>
                <Severity value={rule.severity} />
              </div>
              <h3>{rule.name}</h3>
              <p>{rule.description}</p>
              <div className="sod-entitlements">
                <span>{rule.entitlement_a}</span>
                <span className="sod-plus">+</span>
                <span>{rule.entitlement_b}</span>
              </div>
              <div className="sod-rule-footer">
                <span className={rule.active ? "sod-active" : "sod-inactive"}>
                  {rule.active ? "Active" : "Inactive"}
                </span>
              </div>
            </article>
          ))}
          {rules.length === 0 && (
            <div className="sod-empty">
              No rules configured. Select Initialize rules to create the
              three default controls.
            </div>
          )}
        </div>
      </section>

      <section className="sod-section">
        <div className="sod-section-heading">
          <div>
            <h2>Conflict findings</h2>
            <p>
              Employees who currently hold both entitlements defined by a rule.
            </p>
          </div>
          <span>{visibleFindings.length} displayed</span>
        </div>

        <div className="sod-filters">
          <label>
            Status
            <select
              value={filterStatus}
              onChange={(event) => setFilterStatus(event.target.value)}
            >
              <option value="all">All statuses</option>
              <option value="open">Open</option>
              <option value="under_review">Under review</option>
              <option value="resolved">Resolved</option>
              <option value="accepted_risk">Accepted risk</option>
            </select>
          </label>

          <label>
            Severity
            <select
              value={filterSeverity}
              onChange={(event) => setFilterSeverity(event.target.value)}
            >
              <option value="all">All severities</option>
              <option value="critical">Critical</option>
              <option value="high">High</option>
              <option value="medium">Medium</option>
              <option value="low">Low</option>
            </select>
          </label>
        </div>

        {loading ? (
          <div className="sod-empty">Loading findings...</div>
        ) : visibleFindings.length === 0 ? (
          <div className="sod-empty">
            No findings match the selected filters. Initialize the rules and
            run a scan to evaluate current access.
          </div>
        ) : (
          <div className="sod-table-wrap">
            <table className="sod-table">
              <thead>
                <tr>
                  <th>Employee</th>
                  <th>Rule</th>
                  <th>Conflicting access</th>
                  <th>Severity</th>
                  <th>Status</th>
                  <th>Last detected</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {visibleFindings.map((finding) => (
                  <tr key={finding.id}>
                    <td>
                      <strong>{finding.employee.name}</strong>
                      <small>{finding.employee.employee_id}</small>
                    </td>
                    <td>
                      <strong>{finding.rule.code}</strong>
                      <small>{finding.rule.name}</small>
                    </td>
                    <td>
                      {finding.conflicting_entitlements
                        .filter(Boolean)
                        .map((entitlement) => (
                          <span
                            className="sod-access-tag"
                            key={entitlement.code}
                          >
                            {entitlement.code}
                          </span>
                        ))}
                    </td>
                    <td><Severity value={finding.rule.severity} /></td>
                    <td><Status value={finding.status} /></td>
                    <td>
                      {finding.last_detected_at
                        ? new Date(finding.last_detected_at).toLocaleString()
                        : "—"}
                    </td>
                    <td>
                      <button
                        className="sod-link-button"
                        onClick={() => {
                          setSelected(finding);
                          setNextStatus(
                            finding.status === "open"
                              ? "under_review"
                              : "resolved"
                          );
                          setResolutionNotes("");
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
        <div className="sod-modal-backdrop">
          <section className="sod-modal">
            <div className="sod-modal-heading">
              <div>
                <span className="sod-eyebrow">FINDING #{selected.id}</span>
                <h2>Review SoD conflict</h2>
              </div>
              <button
                className="sod-close"
                onClick={() => setSelected(null)}
                aria-label="Close review"
              >
                ×
              </button>
            </div>

            <div className="sod-detail-grid">
              <div>
                <span>Employee</span>
                <strong>{selected.employee.name}</strong>
                <small>{selected.employee.employee_id}</small>
              </div>
              <div>
                <span>Department / role</span>
                <strong>{selected.employee.job_title}</strong>
                <small>Employment status: {selected.employee.employment_status}</small>
              </div>
              <div>
                <span>Rule</span>
                <strong>{selected.rule.code}</strong>
                <small>{selected.rule.name}</small>
              </div>
              <div>
                <span>Severity / status</span>
                <strong><Severity value={selected.rule.severity} /></strong>
                <small><Status value={selected.status} /></small>
              </div>
            </div>

            <p className="sod-description">{selected.rule.description}</p>

            <div className="sod-conflict-box">
              {selected.conflicting_entitlements
                .filter(Boolean)
                .map((entitlement) => (
                  <div key={entitlement.code}>
                    <strong>{entitlement.code}</strong>
                    <span>{entitlement.name}</span>
                    <small>{entitlement.application}</small>
                  </div>
                ))}
            </div>

            <label className="sod-form-label">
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

            <label className="sod-form-label">
              Review notes / justification
              <textarea
                rows="4"
                value={resolutionNotes}
                onChange={(event) => setResolutionNotes(event.target.value)}
                placeholder="Explain the review decision and any remediation performed..."
              />
            </label>

            <div className="sod-modal-actions">
              <button
                className="sod-button secondary"
                onClick={() => setSelected(null)}
              >
                Cancel
              </button>
              <button
                className="sod-button primary"
                disabled={resolutionNotes.trim().length < 5}
                onClick={updateFinding}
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
