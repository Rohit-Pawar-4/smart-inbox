import { useCallback, useEffect, useState } from "react";
import InquiryForm from "./InquiryForm.jsx";
import Dashboard from "./Dashboard.jsx";
import { fetchInquiries } from "./api.js";

export default function App() {
  const [inquiries, setInquiries] = useState([]);
  const [filter, setFilter] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      setInquiries(await fetchInquiries(filter));
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [filter]);

  useEffect(() => {
    load();
  }, [load]);

  return (
    <div className="app">
      <header>
        <h1>Smart Inbox</h1>
        <p>Support &amp; lead triage. Submit a customer message and AI categorizes it, rates urgency, and drafts a reply.</p>
      </header>
      <main>
        <InquiryForm onCreated={load} />
        <Dashboard
          inquiries={inquiries}
          loading={loading}
          error={error}
          filter={filter}
          setFilter={setFilter}
          onChanged={load}
          onRefresh={load}
        />
      </main>
    </div>
  );
}
