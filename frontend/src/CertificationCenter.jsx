
import { useCallback, useEffect, useState } from "react";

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

function Pill({ value }) {
  return (
    <span className={`cert-pill cert-${String(value || "").toLowerCase()}`}>
      {value || "Unknown"}
    </span>
  );
}

export default function CertificationCenter() {
  const [campaigns, setCampaigns] = useState([]);
  const [employees, setEmployees] = useState([]);
  const [selectedCampaign, setSelectedCampaign] = useState("");
  const [reviewer, setReviewer] = useState("11");
  const [creator, setCreator] = useState("11");

  const [campaignName, setCampaignName] = useState(
    "Q4 2026 Enterprise Access Certification"
  );
  const [dueDate, setDueDate] = useState("");

  const [reviews, setReviews] = useState([]);
  const [reviewSummary, setReviewSummary] = useState(null);
  const [report, setReport] = useState(null);
  const [comments, setComments] = useState({});

  const [loading, setLoading] = useState(false);
  const [busyItem, setBusyItem] = useState(null);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const loadBaseData = useCallback(async () => {
    setLoading(true);
    setError("");

    try {
      const [campaignData, employeeData] = await Promise.all([
        api("/api/v1/certifications"),
        api("/api/v1/employees/"),
      ]);

      setCampaigns(campaignData);
      setEmployees(employeeData);

      if (!selectedCampaign && campaignData.length) {
        setSelectedCampaign(String(campaignData[0].id));
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [selectedCampaign]);

  
const loadCampaignData = useCallback(async () => {
  if (!selectedCampaign || !reviewer) {
    setReviews([]);
    setReviewSummary(null);
    setReport(null);
    return;
  }

  setError("");

  try {
    const [reviewData, summaryData] = await Promise.all([
      api(
        `/api/v1/certifications/${selectedCampaign}/my-reviews?reviewer_employee_id=${reviewer}&decision=pending`
      ),
      api(
        `/api/v1/certifications/${selectedCampaign}/my-review-summary?reviewer_employee_id=${reviewer}`
      ),
    ]);

    setReviews(reviewData);
    setReviewSummary(summaryData);

    // The organization-wide report is available to IGA reviewers only.
    try {
      const reportData = await api(
        `/api/v1/certifications/${selectedCampaign}/report?reviewer_employee_id=${reviewer}`
      );
      setReport(reportData);
    } catch {
      setReport(null);
    }
  } catch (err) {
    setError(err.message);
  }
}, [selectedCampaign, reviewer]);


  useEffect(() => {
    loadBaseData();
  }, [loadBaseData]);

  useEffect(() => {
    loadCampaignData();
  }, [loadCampaignData]);

  async function createCampaign(event) {
    event.preventDefault();
    setError("");
    setNotice("");

    try {
      const payload = {
        name: campaignName,
        created_by_employee_id: Number(creator),
        due_date: dueDate || null,
      };

      const result = await api("/api/v1/certifications", {
        method: "POST",
        body: JSON.stringify(payload),
      });

      setNotice(
        `Campaign created successfully with ${result.campaign.total_items} access items.`
      );

      await loadBaseData();
      setSelectedCampaign(String(result.campaign.id));
    } catch (err) {
      setError(err.message);
    }
  }

  async function submitDecision(item, decision) {
    const note = comments[item.id] || "";

    if (note.trim().length < 5) {
      setError("Enter at least five characters of review comments.");
      return;
    }

    setBusyItem(item.id);
    setError("");
    setNotice("");

    try {
      await api(
        `/api/v1/certifications/${selectedCampaign}/reviews/${item.id}/decision`,
        {
          method: "POST",
          body: JSON.stringify({
            reviewer_employee_id: Number(reviewer),
            decision,
            comments: note,
          }),
        }
      );

      setNotice(
        `${item.employee_code} — ${item.entitlement_code} was ${decision}.`
      );

      setComments((current) => ({
        ...current,
        [item.id]: "",
      }));

      await loadCampaignData();
      await loadBaseData();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusyItem(null);
    }
  }

  async function refreshAll() {
    await loadBaseData();
    await loadCampaignData();
  }

  const selected = campaigns.find(
    (campaign) => String(campaign.id) === selectedCampaign
  );

  const activeReviewers = employees.filter(
    (employee) => employee.status === "active"
  );

  const inactivePending = reviews.filter(
    (item) => item.employee_status !== "active"
  );

  const highRiskPending = reviews.filter(
    (item) => ["high", "critical"].includes(item.risk_level)
  );

  return (
    <div className="certification-center">
      <div className="cert-intro">
        <div>
          <div className="cert-eyebrow">IDENTITY GOVERNANCE / CONTROL CENTER</div>
          <h2>Access Certification</h2>
          <p>
            Review existing permissions, confirm legitimate business access,
            and revoke permissions that are no longer required.
          </p>
        </div>
        <button className="cert-refresh" onClick={refreshAll}>
          ↻ Refresh
        </button>
      </div>

      {error && <div className="cert-alert error">{error}</div>}
      {notice && <div className="cert-alert success">{notice}</div>}

      <div className="cert-stats">
        <div className="cert-stat">
          <span>Total campaigns</span>
          <strong>{campaigns.length}</strong>
        </div>
        <div className="cert-stat">
          <span>Access items in campaign</span>
          <strong>{selected?.total_items ?? 0}</strong>
        </div>
        <div className="cert-stat">
          <span>Pending reviews assigned to reviewer</span>
          <strong>{reviewSummary?.pending ?? 0}</strong>
        </div>
        <div className="cert-stat">
          <span>Campaign completion</span>
          <strong>{selected?.completion_percentage ?? 0}%</strong>
        </div>
      </div>

      <div className="cert-layout">
        <section className="cert-panel">
          <div className="cert-panel-heading">
            <div>
              <h3>Create certification campaign</h3>
              <p>Capture a snapshot of current active access assignments.</p>
            </div>
          </div>

          <form className="cert-form" onSubmit={createCampaign}>
            <label>Campaign name</label>
            <input
              value={campaignName}
              onChange={(event) => setCampaignName(event.target.value)}
              minLength={5}
              maxLength={150}
              required
            />

            <label>Campaign administrator</label>
            <select
              value={creator}
              onChange={(event) => setCreator(event.target.value)}
              required
            >
              <option value="">Select administrator</option>
              {activeReviewers.map((employee) => (
                <option key={employee.id} value={employee.id}>
                  {employee.employee_id} — {employee.first_name} {employee.last_name}
                </option>
              ))}
            </select>

            <label>Due date</label>
            <input
              type="date"
              value={dueDate}
              onChange={(event) => setDueDate(event.target.value)}
            />

            <p className="cert-help">
              Only an employee with the active USER_ACCESS_APPROVE entitlement
              can create a campaign.
            </p>

            <button className="cert-primary" type="submit">
              + Launch certification campaign
            </button>
          </form>
        </section>

        <section className="cert-panel">
          <div className="cert-panel-heading">
            <div>
              <h3>Campaign workspace</h3>
              <p>Select a campaign and the reviewer responsible for decisions.</p>
            </div>
          </div>

          <label>Certification campaign</label>
          <select
            value={selectedCampaign}
            onChange={(event) => setSelectedCampaign(event.target.value)}
          >
            <option value="">Select campaign</option>
            {campaigns.map((campaign) => (
              <option key={campaign.id} value={campaign.id}>
                #{campaign.id} — {campaign.name}
              </option>
            ))}
          </select>

          <label>Acting reviewer</label>
          <select
            value={reviewer}
            onChange={(event) => setReviewer(event.target.value)}
          >
            <option value="">Select reviewer</option>
            {activeReviewers.map((employee) => (
              <option key={employee.id} value={employee.id}>
                {employee.employee_id} — {employee.first_name} {employee.last_name}
              </option>
            ))}
          </select>

          {selected && (
            <div className="cert-campaign-info">
              <div>
                <span>Campaign status</span>
                <Pill value={selected.status} />
              </div>
              <div>
                <span>Due date</span>
                <strong>{selected.due_date || "Not specified"}</strong>
              </div>
              <div>
                <span>Campaign review items</span>
                <strong>{selected.total_items}</strong>
              </div>
              <div>
                <span>Pending / certified / revoked</span>
                <strong>
                  {selected.pending_items} / {selected.certified_items} / {selected.revoked_items}
                </strong>
              </div>
              {selected.overdue && (
                <div className="cert-overdue">Campaign is overdue</div>
              )}
              <div className="cert-progress">
                <div>
                  <span>Completion progress</span>
                  <strong>{selected.completion_percentage}%</strong>
                </div>
                <div className="cert-progress-track">
                  <div
                    style={{ width: `${selected.completion_percentage}%` }}
                  />
                </div>
              </div>
            </div>
          )}
        </section>
      </div>

      {selectedCampaign && (
        <>
          <div className="cert-section-heading">
            <div>
              <h3>My review queue</h3>
              <p>
                Review only the employee access records you are authorized to
                decide.
              </p>
            </div>
            <span className="cert-queue-count">{reviews.length} pending</span>
          </div>

          <div className="cert-risk-strip">
            <div>
              <span>Inactive / terminated employees</span>
              <strong>{inactivePending.length}</strong>
            </div>
            <div>
              <span>High / critical permissions</span>
              <strong>{highRiskPending.length}</strong>
            </div>
            <div>
              <span>Certified by this reviewer</span>
              <strong>{reviewSummary?.certified ?? 0}</strong>
            </div>
            <div>
              <span>Revoked by this reviewer</span>
              <strong>{reviewSummary?.revoked ?? 0}</strong>
            </div>
          </div>

          {loading ? (
            <div className="cert-empty">Loading certification data...</div>
          ) : reviews.length === 0 ? (
            <div className="cert-empty">
              <strong>No pending reviews available</strong>
              <p>
                This reviewer has no pending items in the selected campaign,
                or the campaign has been completed.
              </p>
            </div>
          ) : (
            <div className="cert-review-list">
              {reviews.map((item) => (
                <article className="cert-review-card" key={item.id}>
                  <div className="cert-review-top">
                    <div>
                      <span className="cert-item-id">REVIEW ITEM #{item.id}</span>
                      <h3>{item.entitlement_name}</h3>
                      <p>
                        {item.entitlement_code} · {item.application}
                      </p>
                    </div>
                    <Pill value={item.risk_level} />
                  </div>

                  <div className="cert-identity-grid">
                    <div>
                      <span>Employee</span>
                      <strong>
                        {item.employee_name} ({item.employee_code})
                      </strong>
                    </div>
                    <div>
                      <span>Employment status</span>
                      <Pill value={item.employee_status} />
                    </div>
                    <div>
                      <span>Assignment source</span>
                      <strong>{item.assignment_source || "Unknown"}</strong>
                    </div>
                    <div>
                      <span>Assignment status</span>
                      <Pill value={item.assignment_status} />
                    </div>
                  </div>

                  {item.employee_status !== "active" && (
                    <div className="cert-warning">
                      This employee is {item.employee_status}. The system
                      will not allow this access to be certified. Revoke it
                      if it should no longer exist.
                    </div>
                  )}

                  <label>Review comments</label>
                  <textarea
                    value={comments[item.id] || ""}
                    onChange={(event) =>
                      setComments((current) => ({
                        ...current,
                        [item.id]: event.target.value,
                      }))
                    }
                    minLength={5}
                    placeholder="Explain why this access should be retained or revoked."
                  />

                  <div className="cert-decision-actions">
                    <button
                      className="cert-primary"
                      disabled={
                        busyItem === item.id ||
                        item.employee_status !== "active"
                      }
                      onClick={() => submitDecision(item, "certified")}
                    >
                      Certify access
                    </button>
                    <button
                      className="cert-danger"
                      disabled={busyItem === item.id}
                      onClick={() => submitDecision(item, "revoked")}
                    >
                      Revoke access
                    </button>
                  </div>
                </article>
              ))}
            </div>
          )}

          {report && (
            <section className="cert-panel cert-report">
              <div className="cert-panel-heading">
                <div>
                  <h3>Campaign risk observations</h3>
                  <p>Live figures from the campaign report endpoint.</p>
                </div>
              </div>
              <div className="cert-risk-strip">
                <div>
                  <span>Inactive / terminated with pending access</span>
                  <strong>
                    {report.risk_observations.inactive_or_terminated_with_pending_access}
                  </strong>
                </div>
                <div>
                  <span>High / critical pending access</span>
                  <strong>{report.risk_observations.high_or_critical_pending}</strong>
                </div>
                <div>
                  <span>Access revoked during campaign</span>
                  <strong>{report.risk_observations.revoked_during_campaign}</strong>
                </div>
              </div>
            </section>
          )}
        </>
      )}
    </div>
  );
}
