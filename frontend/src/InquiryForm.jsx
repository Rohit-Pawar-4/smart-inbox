import { useState } from "react";
import { createInquiry } from "./api.js";

const EMPTY = { name: "", contact: "", message: "" };

export default function InquiryForm({ onCreated }) {
  const [form, setForm] = useState(EMPTY);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const set = (key) => (e) => setForm({ ...form, [key]: e.target.value });

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    setNotice("");
    setSubmitting(true);
    try {
      const saved = await createInquiry(form);
      setForm(EMPTY);
      setNotice(
        saved.category === "Needs Manual Review"
          ? "Saved. AI triage was unavailable, so it was marked for manual review."
          : `Saved and triaged as ${saved.category} / ${saved.urgency} urgency.`
      );
      onCreated();
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <form className="card form" onSubmit={handleSubmit}>
      <h2>New inquiry</h2>
      <label>
        Name
        <input value={form.name} onChange={set("name")} maxLength={100} required placeholder="Asha Patil" />
      </label>
      <label>
        Email or phone
        <input value={form.contact} onChange={set("contact")} required placeholder="asha@example.com or +91 98765 43210" />
      </label>
      <label>
        Message
        <textarea
          value={form.message}
          onChange={set("message")}
          maxLength={2000}
          rows={5}
          required
          placeholder="Hi, I was charged twice for my last order..."
        />
        <span className="hint">{form.message.length}/2000</span>
      </label>
      <button type="submit" disabled={submitting}>
        {submitting ? "Triaging with AI…" : "Submit inquiry"}
      </button>
      {error && <p className="msg error" role="alert">{error}</p>}
      {notice && <p className="msg ok" role="status">{notice}</p>}
    </form>
  );
}
