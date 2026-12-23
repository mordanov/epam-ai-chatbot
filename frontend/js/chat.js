// Renders messages. Everything from the model or providers is inserted with textContent;
// links come only from the structured `sources` field and must be http(s).
const messagesEl = document.getElementById("messages");

function isSafeUrl(value) {
  try {
    const url = new URL(value);
    return url.protocol === "https:" || url.protocol === "http:";
  } catch {
    return false;
  }
}

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

export function renderMessage(role, content, sources = [], toolCalls = []) {
  const box = el("article", `msg ${role}`);
  box.append(el("div", "text", content));
  const failed = toolCalls.filter((c) => c.status !== "success");
  if (toolCalls.length || sources.length) {
    const meta = el("div", "meta");
    for (const call of toolCalls) {
      const badge = el("span", call.status === "success" ? "badge" : "badge bad",
        `${call.server}: ${call.tool} (${call.status})`);
      meta.append(badge);
    }
    const safe = sources.filter((s) => isSafeUrl(s.url));
    if (safe.length) {
      meta.append(el("div", "", "Sources:"));
      const list = el("ul");
      for (const source of safe) {
        const link = el("a", "", source.name || source.url);
        link.href = source.url;
        link.target = "_blank";
        link.rel = "noopener noreferrer";
        const item = el("li");
        item.append(link);
        list.append(item);
      }
      meta.append(list);
    }
    box.append(meta);
  }
  if (failed.length) {
    box.append(el("div", "warning", "Some live data could not be retrieved."));
  }
  messagesEl.append(box);
  messagesEl.scrollTop = messagesEl.scrollHeight;
  return box;
}

export function renderConversation(detail) {
  messagesEl.replaceChildren();
  if (!detail.messages.length) return showEmpty();
  for (const m of detail.messages) renderMessage(m.role, m.content, m.sources);
}

export function showEmpty() {
  messagesEl.replaceChildren(el("p", "empty", "Ask about the weather or the latest news."));
}

export function showLoading() {
  const node = el("div", "msg assistant loading", "Thinking…");
  messagesEl.append(node);
  messagesEl.scrollTop = messagesEl.scrollHeight;
  return node;
}

export function clearEmpty() {
  const empty = messagesEl.querySelector(".empty");
  if (empty) empty.remove();
}
