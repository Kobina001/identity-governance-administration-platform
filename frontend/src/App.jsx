
import { useCallback, useEffect, useState } from "react";
import "./index.css";
import CertificationCenter from "./CertificationCenter";
import SodCenter from "./SodCenter";
import IdentityRiskCenter from "./IdentityRiskCenter";
import ReportingCenter from "./ReportingCenter";

const API = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

async function api(path, options = {}) {
  const response = await fetch(`${API}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });

  const data = await response.json().catch(() => ({}));

  if (!response.ok) {
    throw new Error(data.detail || data.message || "Request failed.");
  }

  return data;
}

function Status({ value }) {
  return (
    <span className={`status status-${String(value || "").toLowerCase()}`}>
      {value || "Unknown"}
    </span>
  );
}

function App() {
  const [page, setPage] = useState("Overview");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const [summary, setSummary] = useState({});
  const [employees, setEmployees] = useState([]);
  const [entitlements, setEntitlements] = useState([]);
  const [assignments, setAssignments] = useState([]);
  const [requests, setRequests] = useState([]);
  const [pending, setPending] = useState([]);

  const [requestEmployee, setRequestEmployee] = useState("");
  const [requestEntitlement, setRequestEntitlement] = useState("");
  const [justification, setJustification] = useState("");

  const [reviewer, setReviewer] = useState("");
  const [decisionComments, setDecisionComments] = useState({});
  const [busyRequest, setBusyRequest] = useState(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError("");

    try {
      const [
        summaryData,
        employeeData,
        entitlementData,
        assignmentData,
        requestData,
      ] = await Promise.all([
        api("/api/v1/summary"),
        api("/api/v1/employees/"),
        api("/api/v1/entitlements"),
        api("/api/v1/access-assignments"),
        api("/api/v1/access-requests"),
      ]);

      setSummary(summaryData);
      setEmployees(employeeData);
      setEntitlements(entitlementData);
      setAssignments(assignmentData);
      setRequests(requestData);

      if (!requestEmployee && employeeData.length) {
        const active = employeeData.find((item) => item.status === "active");
        if (active) setRequestEmployee(String(active.id));
      }

      if (!reviewer && employeeData.length) {
        const activeReviewer = employeeData.find(
          (item) =>
            item.status === "active" &&
            item.employee_id === "EMP-1002"
        );
        if (activeReviewer) setReviewer(String(activeReviewer.id));
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [requestEmployee, reviewer]);

  const loadPending = useCallback(async () => {
    if (!reviewer) {
      setPending([]);
      return;
    }

    try {
      const data = await api(
        `/api/v1/approvals/pending?reviewer_employee_id=${reviewer}`
      );
      setPending(data);
    } catch (err) {
      setPending([]);
      setError(err.message);
    }
  }, [reviewer]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  useEffect(() => {
    loadPending();
  }, [loadPending]);

  async function submitRequest(event) {
    event.preventDefault();
    setError("");
    setNotice("");

    try {
      await api("/api/v1/access-requests", {
        method: "POST",
        body: JSON.stringify({
          employee_id: Number(requestEmployee),
          entitlement_id: Number(requestEntitlement),
          justification,
        }),
      });

      setJustification("");
      setRequestEntitlement("");
      setNotice("Access request submitted successfully.");
      await loadData();
      await loadPending();
    } catch (err) {
      setError(err.message);
    }
  }

  async function decideRequest(requestId, decision) {
    const comments = decisionComments[requestId] || "";

    if (!reviewer) {
      setError("Select a reviewer before making a decision.");
      return;
    }

    if (comments.trim().length < 5) {
      setError("Please provide at least five characters of decision comments.");
      return;
    }

    setBusyRequest(requestId);
    setError("");
    setNotice("");

    try {
      await api(`/api/v1/access-requests/${requestId}/decision`, {
        method: "POST",
        body: JSON.stringify({
          reviewer_employee_id: Number(reviewer),
          decision,
          comments,
        }),
      });

      setNotice(`Request #${requestId} was ${decision}.`);
      setDecisionComments((current) => ({
        ...current,
        [requestId]: "",
      }));

      await loadData();
      await loadPending();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusyRequest(null);
    }
  }

  const activeEmployees = employees.filter(
    (employee) => employee.status === "active"
  );

  const pendingRequests = requests.filter(
    (request) => request.status === "pending"
  );

  const approvedRequests = requests.filter(
    (request) => request.status === "approved"
  );

  const rejectedRequests = requests.filter(
    (request) => request.status === "rejected"
  );

  const navigation = [
    "Overview",
    "Employees",
    "Entitlements",
    "Access Inventory",
    "Access Requests",
    "Approval Queue",
    "Request History",
    "Access Certification",
    "Segregation of Duties",
    "Identity Risk",
    "Enterprise Reporting",
  ];

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark">A</div>
          <div>
            <strong>APEX IGA</strong>
            <span>Identity Governance</span>
          </div>
        </div>

        <div className="nav-label">WORKSPACE</div>
        <nav>
          {navigation.map((item) => (
            <button
              key={item}
              className={`nav-item ${page === item ? "selected" : ""}`}
              onClick={() => {
                setPage(item);
                setError("");
                setNotice("");
              }}
            >
              <span className="nav-dot" />
              {item}
              {item === "Approval Queue" && pending.length > 0 && (
                <span className="nav-count">{pending.length}</span>
              )}
            </button>
          ))}
        </nav>

        <div className="sidebar-footer">
          <span className="online-dot" />
          API connection
          <strong>Connected when loaded</strong>
        </div>
      </aside>

      <main className="main-area">
        <header className="topbar">
          <div>
            <div className="breadcrumb">APEX FINANCIAL / IGA PLATFORM</div>
            <h1>{page}</h1>
          </div>
          <div className="topbar-actions">
            <span className="environment">DEVELOPMENT ENVIRONMENT</span>
            <button className="secondary-button" onClick={loadData}>
              ↻ Refresh data
            </button>
          </div>
        </header>

        <div className="content">
          {error && <div className="alert alert-error">{error}</div>}
          {notice && <div className="alert alert-success">{notice}</div>}

          {loading ? (
            <div className="loading-panel">Loading identity governance data...</div>
          ) : (
            <>
              {page === "Overview" && (
                <>
                  <div className="welcome">
                    <div>
                      <h2>Identity Governance Overview</h2>
                      <p>
                        Monitor identities, entitlements, access requests and
                        approval activity across Apex Financial.
                      </p>
                    </div>
                    <button
                      className="primary-button"
                      onClick={() => setPage("Access Requests")}
                    >
                      + New access request
                    </button>
                  </div>

                  <div className="metric-grid">
                    <Metric label="Total employees" value={summary.total_employees ?? employees.length} />
                    <Metric label="Active employees" value={summary.active_employees ?? activeEmployees.length} />
                    <Metric label="Entitlements" value={summary.total_entitlements ?? entitlements.length} />
                    <Metric label="Active assignments" value={summary.active_access_assignments ?? assignments.length} />
                  </div>

                  <div className="metric-grid three">
                    <Metric label="Pending requests" value={pendingRequests.length} />
                    <Metric label="Approved requests" value={approvedRequests.length} />
                    <Metric label="Rejected requests" value={rejectedRequests.length} />
                  </div>

                  <section className="panel">
                    <PanelHeading
                      title="Recent access requests"
                      subtitle="Latest employee entitlement requests"
                      action="View all"
                      onAction={() => setPage("Request History")}
                    />
                    <RequestTable requests={requests.slice(0, 6)} />
                  </section>
                </>
              )}

              {page === "Employees" && (
                <section className="panel">
                  <PanelHeading
                    title="Employee repository"
                    subtitle="Identity records from the enterprise directory"
                  />
                  <div className="table-wrap">
                    <table>
                      <thead>
                        <tr>
                          <th>Employee ID</th>
                          <th>Name</th>
                          <th>Email</th>
                          <th>Department</th>
                          <th>Job title</th>
                          <th>Status</th>
                        </tr>
                      </thead>
                      <tbody>
                        {employees.map((employee) => (
                          <tr key={employee.id}>
                            <td>{employee.employee_id}</td>
                            <td>{employee.first_name} {employee.last_name}</td>
                            <td>{employee.email}</td>
                            <td>{employee.department_name || employee.department?.name || employee.department_id}</td>
                            <td>{employee.job_title}</td>
                            <td><Status value={employee.status} /></td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </section>
              )}

              {page === "Entitlements" && (
                <section className="panel">
                  <PanelHeading
                    title="Entitlement catalogue"
                    subtitle="Business permissions available for assignment"
                  />
                  <div className="table-wrap">
                    <table>
                      <thead>
                        <tr>
                          <th>Code</th>
                          <th>Entitlement</th>
                          <th>Application</th>
                          <th>Risk</th>
                        </tr>
                      </thead>
                      <tbody>
                        {entitlements.map((item) => (
                          <tr key={item.id}>
                            <td><strong>{item.code}</strong></td>
                            <td>{item.name}</td>
                            <td>{item.application}</td>
                            <td><Status value={item.risk_level} /></td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </section>
              )}

              {page === "Access Inventory" && (
                <section className="panel">
                  <PanelHeading
                    title="Access inventory"
                    subtitle="Currently active employee entitlement assignments"
                  />
                  <div className="table-wrap">
                    <table>
                      <thead>
                        <tr>
                          <th>Employee</th>
                          <th>Entitlement</th>
                          <th>Application</th>
                          <th>Risk</th>
                          <th>Assignment source</th>
                        </tr>
                      </thead>
                      <tbody>
                        {assignments.map((item) => (
                          <tr key={item.id}>
                            <td>{item.employee_name || item.employee_id}</td>
                            <td>{item.entitlement_code || item.entitlement_name || item.entitlement_id}</td>
                            <td>{item.application}</td>
                            <td><Status value={item.risk_level} /></td>
                            <td>{item.source}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </section>
              )}

              {page === "Access Requests" && (
                <div className="two-column">
                  <section className="panel">
                    <PanelHeading
                      title="Submit access request"
                      subtitle="Request an entitlement for an active employee"
                    />

                    <form className="request-form" onSubmit={submitRequest}>
                      <label>Employee</label>
                      <select
                        value={requestEmployee}
                        onChange={(event) => setRequestEmployee(event.target.value)}
                        required
                      >
                        <option value="">Select employee</option>
                        {activeEmployees.map((employee) => (
                          <option key={employee.id} value={employee.id}>
                            {employee.employee_id} — {employee.first_name} {employee.last_name}
                          </option>
                        ))}
                      </select>

                      <label>Requested entitlement</label>
                      <select
                        value={requestEntitlement}
                        onChange={(event) => setRequestEntitlement(event.target.value)}
                        required
                      >
                        <option value="">Select entitlement</option>
                        {entitlements.map((item) => (
                          <option key={item.id} value={item.id}>
                            {item.code} — {item.name} ({item.risk_level})
                          </option>
                        ))}
                      </select>

                      <label>Business justification</label>
                      <textarea
                        value={justification}
                        onChange={(event) => setJustification(event.target.value)}
                        placeholder="Explain why this employee requires the entitlement, the business task it supports, and why existing access is insufficient."
                        minLength={15}
                        maxLength={1000}
                        required
                      />

                      <p className="field-help">
                        Requests require a business justification and manager
                        or authorized IGA reviewer approval.
                      </p>

                      <button className="primary-button full" type="submit">
                        Submit access request
                      </button>
                    </form>
                  </section>

                  <section className="panel">
                    <PanelHeading
                      title="Request status"
                      subtitle="Current workflow totals"
                    />
                    <div className="status-summary">
                      <div><span>Pending</span><strong>{pendingRequests.length}</strong></div>
                      <div><span>Approved</span><strong>{approvedRequests.length}</strong></div>
                      <div><span>Rejected</span><strong>{rejectedRequests.length}</strong></div>
                    </div>
                    <h3 className="subheading">My employee request history</h3>
                    <label>Choose employee</label>
                    <select
                      value={requestEmployee}
                      onChange={(event) => setRequestEmployee(event.target.value)}
                    >
                      {employees.map((employee) => (
                        <option key={employee.id} value={employee.id}>
                          {employee.employee_id} — {employee.first_name} {employee.last_name}
                        </option>
                      ))}
                    </select>
                    <RequestTable
                      requests={requests.filter(
                        (item) => String(item.employee_id) === requestEmployee
                      )}
                    />
                  </section>
                </div>
              )}

              {page === "Approval Queue" && (
                <section className="panel">
                  <PanelHeading
                    title="Approval work queue"
                    subtitle="Review access requests assigned to you by manager relationship or IGA approval authority"
                  />

                  <div className="reviewer-selector">
                    <div>
                      <label>Acting reviewer</label>
                      <select
                        value={reviewer}
                        onChange={(event) => setReviewer(event.target.value)}
                      >
                        <option value="">Select reviewer</option>
                        {activeEmployees.map((employee) => (
                          <option key={employee.id} value={employee.id}>
                            {employee.employee_id} — {employee.first_name} {employee.last_name}
                          </option>
                        ))}
                      </select>
                    </div>
                    <button className="secondary-button" onClick={loadPending}>
                      Refresh queue
                    </button>
                  </div>

                  {pending.length === 0 ? (
                    <div className="empty-state">
                      <strong>No pending approvals</strong>
                      <p>There are currently no requests available to this reviewer.</p>
                    </div>
                  ) : (
                    <div className="approval-list">
                      {pending.map((request) => (
                        <article className="approval-card" key={request.id}>
                          <div className="approval-card-top">
                            <div>
                              <span className="request-id">REQUEST #{request.id}</span>
                              <h3>{request.entitlement_name}</h3>
                              <p>{request.entitlement_code} · {request.application}</p>
                            </div>
                            <Status value={request.risk_level} />
                          </div>

                          <div className="request-facts">
                            <div><span>Employee</span><strong>{request.employee_name} ({request.employee_code})</strong></div>
                            <div><span>Department</span><strong>{request.department || "Not specified"}</strong></div>
                            <div><span>Manager</span><strong>{request.manager_name || "No direct manager"}</strong></div>
                            <div><span>Submitted</span><strong>{request.requested_at ? new Date(request.requested_at).toLocaleString() : "—"}</strong></div>
                          </div>

                          <div className="justification">
                            <span>Business justification</span>
                            <p>{request.justification}</p>
                          </div>

                          <label>Decision comments</label>
                          <textarea
                            value={decisionComments[request.id] || ""}
                            onChange={(event) =>
                              setDecisionComments((current) => ({
                                ...current,
                                [request.id]: event.target.value,
                              }))
                            }
                            placeholder="Explain the reason for your approval or rejection."
                            minLength={5}
                          />

                          <div className="decision-actions">
                            <button
                              className="primary-button"
                              disabled={busyRequest === request.id}
                              onClick={() => decideRequest(request.id, "approved")}
                            >
                              Approve and grant access
                            </button>
                            <button
                              className="danger-button"
                              disabled={busyRequest === request.id}
                              onClick={() => decideRequest(request.id, "rejected")}
                            >
                              Reject request
                            </button>
                          </div>
                        </article>
                      ))}
                    </div>
                  )}
                </section>
              )}

              {page === "Request History" && (
                <section className="panel">
                  <PanelHeading
                    title="Access request history"
                    subtitle="All submitted requests and their recorded decisions"
                  />
                  <div className="table-wrap">
                    <RequestTable requests={requests} detailed />
                  </div>
                </section>
              )}

              {page === "Access Certification" && <CertificationCenter />}
                                   {page === "Segregation of Duties" && <SodCenter />}
                                   {page === "Identity Risk" && <IdentityRiskCenter />}
              {page === "Enterprise Reporting" && <ReportingCenter />}
            </>
          )}
        </div>
      </main>
    </div>
  );
}

function Metric({ label, value }) {
  return (
    <div className="metric-card">
      <span>{label}</span>
      <strong>{value}</strong>
    </div>
  );
}

function PanelHeading({ title, subtitle, action, onAction }) {
  return (
    <div className="panel-heading">
      <div>
        <h2>{title}</h2>
        <p>{subtitle}</p>
      </div>
      {action && (
        <button className="text-button" onClick={onAction}>{action} →</button>
      )}
    </div>
  );
}

function RequestTable({ requests, detailed = false }) {
  if (!requests.length) {
    return <div className="empty-state">No access requests found.</div>;
  }

  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Request</th>
            <th>Employee</th>
            <th>Entitlement</th>
            <th>Application</th>
            <th>Status</th>
            {detailed && <th>Decision history</th>}
          </tr>
        </thead>
        <tbody>
          {requests.map((request) => (
            <tr key={request.id}>
              <td>#{request.id}</td>
              <td>{request.employee_name || request.employee_code}</td>
              <td>{request.entitlement_code || request.entitlement_name}</td>
              <td>{request.application}</td>
              <td><Status value={request.status} /></td>
              {detailed && (
                <td>
                  {request.approvals?.length
                    ? request.approvals.map((approval) => (
                        <div key={approval.id} className="approval-history">
                          <strong>{approval.decision}</strong>
                          <span>{approval.reviewer_name}</span>
                          <small>{approval.comments}</small>
                        </div>
                      ))
                    : "Awaiting decision"}
                </td>
              )}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export default App;