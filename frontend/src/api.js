const BASE = (import.meta.env.VITE_API_URL || "http://localhost:5000").replace(/\/$/, "");

async function request(path, options = {}) {
  let res;
  try {
    res = await fetch(`${BASE}${path}`, {
      headers: { "Content-Type": "application/json" },
      ...options,
    });
  } catch {
    throw new Error("Cannot reach the server. It may be waking up, so try again in a few seconds.");
  }
  let data = null;
  try {
    data = await res.json();
  } catch {
    /* non-JSON response */
  }
  if (!res.ok) {
    throw new Error((data && data.error) || `Request failed (${res.status})`);
  }
  return data;
}

export const createInquiry = (payload) =>
  request("/api/inquiries", { method: "POST", body: JSON.stringify(payload) });

export const fetchInquiries = (status) =>
  request(`/api/inquiries${status ? `?status=${encodeURIComponent(status)}` : ""}`);

export const updateStatus = (id, status) =>
  request(`/api/inquiries/${id}`, { method: "PATCH", body: JSON.stringify({ status }) });
