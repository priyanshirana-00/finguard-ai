const API_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

export async function apiRequest(path, options = {}) {
  const token = localStorage.getItem("finguard-token");
  const headers = new Headers(options.headers || {});
  if (token) headers.set("Authorization", `Bearer ${token}`);
  if (options.body && !(options.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }
  let response;
  try {
    response = await fetch(`${API_URL}${path}`, { ...options, headers });
  } catch (error) {
    throw new Error(
      `Cannot connect to the FinGuard API at ${API_URL}. Start the backend server and try again.`,
    );
  }
  if (response.status === 204) return null;
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) {
    const detail = payload.detail;
    const rowErrors = detail?.errors
      ?.map((item) => `Row ${item.row}${item.field ? ` (${item.field})` : ""}: ${item.message}`)
      .join(" ");
    const validationErrors = Array.isArray(detail)
      ? detail.map((item) => `${item.loc?.join(".") || "Input"}: ${item.msg}`).join(" ")
      : "";
    const message =
      typeof detail === "string"
        ? detail
        : [detail?.message, rowErrors, validationErrors].filter(Boolean).join(" ") ||
          "The request could not be completed.";
    throw new Error(message);
  }
  return payload;
}

export async function login(email, password) {
  return apiRequest("/api/auth/login", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
}
