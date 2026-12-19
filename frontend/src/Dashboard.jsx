import { useState } from "react";
import { updateStatus } from "./api.js";

const STATUSES = ["New", "Reviewed", "Resolved"];

function Badge({ value, kind }) {
  return <span className={`badge ${kind}-${String(value).toLowerCase().replace(/\s+/g, "-")}`}>{value}</span>;
}

function formatDate(iso) {
  return new Date(iso).toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" });
}

export default function Dashboard({ inquiries, loading, error, filter, setFilter, onChanged, onRefresh }) {
  const [busyId, setBusyId] = useState(null);
  const [actionError, setActionError] = useState("");

  async function change(id, status) {
    setBusyId(id);
    setActionError("");
    try {
      await updateStatus(id, status);
      onChanged();
    } catch (err) {
      setActionError(err.message);
    } finally {
      setBusyId(null);
    }
  }

  return (
    <section className="card">
      <div className="dash-head">
        <h2>Inbox</h2>
        <div className="controls">
          <select value={filter} onChange={(e) => setFilter(e.target.value)} aria-label="Filter by status">
            <option value="">All statuses</option>
            {STATUSES.map((s) => (
              <option key={s} value={s}>{s}</option>
            ))}
          </select>
          <button className="ghost" onClick={onRefresh}>Refresh</button>
        </div>
      </div>

      {error && <p className="msg error" role="alert">{error}</p>}
      {actionError && <p className="msg error" role="alert">{actionError}</p>}
      {loading && inquiries.length === 0 && <p className="empty">Loading…</p>}
      {!loading && !error && inquiries.length === 0 && (
        <p className="empty">No inquiries yet. Submit one using the form.</p>
      )}

      {inquiries.length > 0 && (
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Customer</th>
                <th>Category</th>
                <th>Urgency</th>
                <th>Summary &amp; suggested reply</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {inquiries.map((q) => (
                <tr key={q.id}>
                  <td>
                    <strong>{q.name}</strong>
                    <div className="sub">{q.contact}</div>
                    <div className="sub">{formatDate(q.created_at)}</div>
                  </td>
                  <td><Badge value={q.category} kind="cat" /></td>
                  <td><Badge value={q.urgency} kind="urg" /></td>
                  <td className="wide">
                    <div className="msgtext">“{q.message}”</div>
                    {q.summary && <div><strong>Summary:</strong> {q.summary}</div>}
                    {q.suggested_reply ? (
                      <details>
                        <summary>Suggested reply</summary>
                        <p>{q.suggested_reply}</p>
                      </details>
                    ) : (
                      <div className="sub warn" title={q.error || ""}>No AI reply. Needs manual review.</div>
                    )}
                  </td>
                  <td>
                    <Badge value={q.status} kind="st" />
                    <div className="actions">
                      {STATUSES.filter((s) => s !== q.status).map((s) => (
                        <button key={s} className="small" disabled={busyId === q.id} onClick={() => change(q.id, s)}>
                          {s === "New" ? "Reopen" : `Mark ${s}`}
                        </button>
                      ))}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
