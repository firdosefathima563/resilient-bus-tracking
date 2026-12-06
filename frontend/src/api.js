// All calls to the backend go through this file.
const BASE = (import.meta.env.VITE_API_URL || "").replace(/\/$/, "");

export class ApiError extends Error {
  constructor(message, status) {
    super(message);
    this.status = status; // 0 means the server could not be reached
  }
}

export async function api(path, { method = "GET", body, headers = {}, timeout = 8000 } = {}) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeout);
  try {
    const response = await fetch(`${BASE}/api${path}`, {
      method,
      signal: controller.signal,
      headers: {
        "ngrok-skip-browser-warning": "1",
        ...(body ? { "Content-Type": "application/json" } : {}),
        ...headers,
      },
      body: body ? JSON.stringify(body) : undefined,
    });
    const data = await response.json().catch(() => null);
    if (!response.ok) {
      const detail = data?.detail;
      const text = Array.isArray(detail) ? detail.map((d) => d.msg).join(", ") : detail;
      throw new ApiError(text || `Server error ${response.status}`, response.status);
    }
    if (data === null) throw new ApiError("The server sent an unexpected reply", 0);
    return data;
  } catch (error) {
    if (error instanceof ApiError) throw error;
    throw new ApiError("Cannot reach the server", 0);
  } finally {
    clearTimeout(timer);
  }
}
