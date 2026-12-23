// Chat rendering. Text from the model and providers is inserted via DOM nodes, never innerHTML.
import { el, externalLink, isSafeUrl } from "./dom.js";
import { agentActivity } from "./activity.js";
import { snapshotNode } from "./evaluation.js";
import { renderMarkdown } from "./markdown.js";
import { articleUrls, newsCards } from "./news.js";
import { weatherCards } from "./weather.js";

const messagesEl = document.getElementById("messages");
const EXAMPLES = [
  "What's the weather in Málaga today?",
  "Will it rain in London tomorrow?",
  "Show me today's technology news.",
  "Give me the latest AI news.",
];

function scrollToEnd() {
  messagesEl.scrollTop = messagesEl.scrollHeight;
}

function greeting() {
  const hour = new Date().getHours();
  if (hour < 5 || hour >= 18) return "Good evening!";
  return hour < 12 ? "Good morning!" : "Good afternoon!";
}

function sourcesFooter(sources, toolCalls) {
  const cardUrls = articleUrls(toolCalls); // news cards already name their publisher
  const shown = sources.filter((s) => isSafeUrl(s.url) && (s.kind === "weather" || !cardUrls.has(s.url)));
  if (!shown.length) return null;
  const foot = el("p", "sources");
  foot.append("Sources: ");
  shown.forEach((s, i) => {
    if (i) foot.append(", ");
    foot.append(externalLink(s.name || s.url, s.url));
  });
  return foot;
}

export function renderUser(text) {
  const box = el("article", "msg user");
  box.append(el("div", "bubble", text));
  messagesEl.append(box);
  scrollToEnd();
}

export function renderAssistant(message, toolCalls = message.tool_calls ?? []) {
  const box = el("article", "msg assistant");
  const body = el("div", "bubble");
  body.append(renderMarkdown(message.content));
  for (const card of [...weatherCards(toolCalls), ...newsCards(toolCalls)]) body.append(card);
  const failed = toolCalls.some((c) => c.status !== "success");
  if (failed) body.append(el("p", "warning", "Some live data could not be retrieved."));
  const sources = sourcesFooter(message.sources ?? [], toolCalls);
  if (sources) body.append(sources);
  body.append(agentActivity(toolCalls), snapshotNode());
  box.append(body);
  messagesEl.append(box);
  scrollToEnd();
}

export function renderError(message, onRetry) {
  const box = el("article", "msg assistant");
  const body = el("div", "bubble error-bubble");
  body.setAttribute("role", "alert");
  body.append(el("p", "", message || "Something went wrong."));
  if (onRetry) {
    const retry = el("button", "secondary", "Try again");
    retry.type = "button";
    retry.addEventListener("click", () => {
      box.remove();
      onRetry();
    });
    body.append(retry);
  }
  box.append(body);
  messagesEl.append(box);
  scrollToEnd();
}

export function renderConversation(detail) {
  messagesEl.replaceChildren();
  if (!detail.messages.length) return showEmpty();
  for (const m of detail.messages) {
    if (m.role === "user") renderUser(m.content);
    else renderAssistant(m);
  }
}

export function showEmpty(onPrompt) {
  const box = el("div", "empty");
  box.append(el("h2", "", greeting()), el("p", "muted", "Ask me about weather or the latest news."));
  const list = el("ul", "examples");
  for (const text of EXAMPLES) {
    const item = el("li");
    const button = el("button", "example", text);
    button.type = "button";
    button.addEventListener("click", () => onPrompt?.(text));
    item.append(button);
    list.append(item);
  }
  box.append(list);
  messagesEl.replaceChildren(box);
}

export function showLoading() {
  const node = el("article", "msg assistant");
  const bubble = el("div", "bubble loading");
  bubble.setAttribute("role", "status");
  bubble.append(el("span", "dots"), el("span", "visually-hidden", "The assistant is working on a reply"));
  node.append(bubble);
  messagesEl.append(node);
  scrollToEnd();
  return node;
}

export function clearEmpty() {
  messagesEl.querySelector(".empty")?.remove();
}
