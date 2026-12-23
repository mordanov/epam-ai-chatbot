// Fetch wrapper: JSON in/out, a request id per call, and normalized errors.
import { getLang, hasKey, t } from "./i18n.js";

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
    throw new ApiError("NETWORK_ERROR", t("error.NETWORK_ERROR"), 0);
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
    const code = err.code || "INTERNAL_ERROR";
    // Error text comes from the stable code, so it follows the interface language.
    throw new ApiError(code, hasKey(`error.${code}`) ? t(`error.${code}`) : err.message || t("error.generic"), response.status);
  }
  return data;
}

export const api = {
  chat: (conversationId, message) =>
    request("POST", "/chat", { conversation_id: conversationId, message, language: getLang() }),
  listConversations: () => request("GET", "/conversations"),
  getConversation: (id) => request("GET", `/conversations/${id}`),
  deleteConversation: (id) => request("DELETE", `/conversations/${id}`),
  listEvaluations: () => request("GET", "/evaluations"),
  getEvaluation: (id) => request("GET", `/evaluations/${id}`),
  runEvaluation: () => request("POST", "/evaluations/run"),
  groundedness: () => request("GET", "/evaluations/groundedness"),
};

// Readiness is outside /api/v1 and is allowed to return 503, so it bypasses `request`.
export async function readiness() {
  try {
    const response = await fetch("/health/ready", { headers: { Accept: "application/json" } });
    const body = await response.json().catch(() => ({}));
    return { reachable: true, ok: response.ok, providers: body.providers ?? {} };
  } catch {
    return { reachable: false, ok: false, providers: {} };
  }
}
