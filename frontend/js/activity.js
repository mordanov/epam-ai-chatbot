// "Agent activity": the real tool calls of one answer. Collapsed by default.
import { el } from "./dom.js";

const OUTCOME = {
  success: { icon: "✓", text: "Success", bad: false },
  timeout: { icon: "⚠", text: "Timed out", bad: true },
  error: { icon: "✗", text: "Failed", bad: true },
};

export function agentActivity(toolCalls) {
  const box = el("details", "activity");
  const count = toolCalls.length;
  box.append(el("summary", "", `Agent activity · ${count} tool call${count === 1 ? "" : "s"}`));
  if (!count) {
    box.append(el("p", "muted", "This answer did not need any live data tools."));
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
    state.append(icon, ` ${outcome.text}`);
    row.append(state);
    if (typeof call.duration_ms === "number") row.append(el("span", "muted", `${call.duration_ms} ms`));
    if (outcome.bad) {
      const why = call.status === "timeout" ? "The data provider took too long to answer." : "The data provider did not return a result.";
      row.append(el("span", "tool-why", why));
    }
    list.append(row);
  }
  box.append(list);
  return box;
}
