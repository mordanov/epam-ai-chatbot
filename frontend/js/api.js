// Fetch wrapper: JSON in/out, a request id per call, and normalized errors.
const BASE = "/api/v1";

export class ApiError extends Error {
  constructor(code, message, status) {
    super(message);
    this.code = code;
    this.status = status;
  }
}

function requestId() {
  // randomUUID needs a secure context and a recent browser; getRandomValues does not.
  if (crypto.randomUUID) return crypto.randomUUID().replaceAll("-", "");
  return Array.from(crypto.getRandomValues(new Uint8Array(16)), (b) => b.toString(16).padStart(2, "0")).join("");
}

async function request(method, path, body) {
  let response;
  try {
    response = await fetch(`${BASE}${path}`, {
      method,
      headers: { "Content-Type": "application/json", "X-Request-ID": requestId() },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new ApiError("NETWORK_ERROR", "Cannot reach the server.", 0);
  }
  if (response.status === 204) return null;
  let data = null;
  try {
    data = await response.json();
  } catch {
    /* non-JSON error page */
  }
  if (!response.ok) {
    const err = data && data.error ? data.error : {};
    throw new ApiError(err.code || "INTERNAL_ERROR", err.message || "Request failed.", response.status);
  }
  return data;
}

export const api = {
  chat: (conversationId, message) =>
    request("POST", "/chat", { conversation_id: conversationId, message }),
  listConversations: () => request("GET", "/conversations"),
  getConversation: (id) => request("GET", `/conversations/${id}`),
  deleteConversation: (id) => request("DELETE", `/conversations/${id}`),
};
