import { CONFIG } from "./config.js";
import { auth } from "./auth.js";

async function request(path, { method="GET", body=null, authRequired=false } = {}) {
  const headers = { "Content-Type": "application/json" };
  if (authRequired) {
    const token = auth.getToken();
    if (token) headers["Authorization"] = `Bearer ${token}`;
  }

  const res = await fetch(`${CONFIG.API_BASE_URL}${path}`, {
    method,
    headers,
    body: body ? JSON.stringify(body) : null
  });

  const contentType = res.headers.get("content-type") || "";
  const data = contentType.includes("application/json") ? await res.json() : await res.text();

  if (!res.ok) {
    const msg = (data && data.detail) ? data.detail : (typeof data === "string" ? data : "Server xatoligi");
    throw new Error(msg);
  }
  return data;
}

export const api = {
  async login({ username, password, role }) {
    // Backend endpointingiz boshqacha bo‘lsa CONFIG.PATHS.LOGIN ni o‘zgartiring.
    // Kutiladigan javob: { access_token: "..." } yoki { token: "..." }
    const data = await request(CONFIG.PATHS.LOGIN, {
      method: "POST",
      body: { username, password, role }
    });

    const token = data.access_token || data.token;
    if (!token) throw new Error("Token qaytmadi (login endpoint javobini tekshiring)");
    return { token, user: data.user || { username, role } };
  },

  async calculate({ startDate, endDate }) {
    const qs = new URLSearchParams({ start_date: startDate, end_date: endDate });
    return request(`${CONFIG.PATHS.CALCULATE}?${qs.toString()}`, { authRequired: false });
  }
};
