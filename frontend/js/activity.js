// "Agent activity": the real tool calls of one answer. Collapsed by default.
import { el } from "./dom.js";
import { t, tn } from "./i18n.js";

const OUTCOME = {
  success: { icon: "✓", text: "activity.success", bad: false },
  timeout: { icon: "⚠", text: "activity.timeout", bad: true },
  error: { icon: "✗", text: "activity.error", bad: true },
};

export function agentActivity(toolCalls) {
  const box = el("details", "activity");
  const count = toolCalls.length;
  box.append(el("summary", "", tn("activity.summary", count)));
  if (!count) {
    box.append(el("p", "muted", t("activity.none")));
    return box;
  }
  const list = el("ul", "activity-list");
  for (const call of toolCalls) {
    const outcome = OUTCOME[call.status] ?? OUTCOME.error;
    const row = el("li", outcome.bad ? "tool bad" : "tool");
    row.append(el("span", "tool-name", `${call.server}: ${call.tool}`));
    const state = el("span", "tool-state");
    const icon = el("span", "", outcome.icon);
    icon.setAttribute("aria-hidden", "true");
    state.append(icon, ` ${t(outcome.text)}`);
    row.append(state);
    if (typeof call.duration_ms === "number") row.append(el("span", "muted", `${call.duration_ms} ms`));
    if (outcome.bad) {
      const why = t(call.status === "timeout" ? "activity.whyTimeout" : "activity.whyError");
      row.append(el("span", "tool-why", why));
    }
    list.append(row);
  }
  box.append(list);
  return box;
}
