import { api, readiness } from "./api.js";
import { clearEmpty, renderAssistant, renderConversation, renderError, renderUser, showEmpty, showLoading } from "./chat.js";
import { refreshList } from "./conversations.js";
import { getLang, initLang, onLangChange, setLang, t } from "./i18n.js";
import { loadSummary, mountEvaluation } from "./evaluation.js";

const form = document.getElementById("composer");
const input = document.getElementById("input");
const sendButton = document.getElementById("send");
const statusEl = document.getElementById("app-status");
const sidebar = document.getElementById("sidebar");
const menuButton = document.getElementById("menu");

initLang();
const langSelect = document.getElementById("lang");
langSelect.value = getLang();
langSelect.addEventListener("change", () => setLang(langSelect.value));

let conversationId = null;
let busy = false;

async function reloadList() {
  try {
    await refreshList(conversationId, openConversation, removeConversation);
  } catch {
    /* the list is optional; chat keeps working */
  }
}

async function openConversation(id) {
  location.hash = "#/";
  try {
    renderConversation(await api.getConversation(id));
    conversationId = id;
  } catch (err) {
    renderError(err.message);
  }
  sidebar.classList.remove("open");
  menuButton.setAttribute("aria-expanded", "false");
  await reloadList();
}

async function removeConversation(id) {
  try {
    await api.deleteConversation(id);
  } catch (err) {
    renderError(err.message);
    return;
  }
  if (id === conversationId) startNewChat();
  await reloadList();
}

function startNewChat() {
  conversationId = null;
  showEmpty(send);
  location.hash = "#/";
  input.focus();
}

function autosize() {
  input.style.height = "auto";
  input.style.height = `${Math.min(input.scrollHeight, 160)}px`;
}

async function send(text, { echo = true } = {}) {
  if (!text || busy) return; // no duplicate submissions while a request is in flight
  busy = true;
  sendButton.disabled = true;
  input.disabled = true;
  clearEmpty();
  if (echo) renderUser(text);
  input.value = "";
  autosize();
  const loading = showLoading();
  try {
    const reply = await api.chat(conversationId, text);
    conversationId = reply.conversation_id;
    loading.remove();
    renderAssistant(reply.message, reply.tool_calls);
  } catch (err) {
    loading.remove();
    renderError(err.message, () => send(text, { echo: false }));
  } finally {
    busy = false;
    sendButton.disabled = false;
    input.disabled = false;
    input.focus();
    await reloadList();
  }
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  send(input.value.trim());
});
input.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey && !event.isComposing) {
    event.preventDefault();
    form.requestSubmit();
  }
});
input.addEventListener("input", autosize);
document.getElementById("new-chat").addEventListener("click", startNewChat);
menuButton.addEventListener("click", () => {
  const open = sidebar.classList.toggle("open");
  menuButton.setAttribute("aria-expanded", String(open));
});

// Views: #/ is the chat, #/evaluation the dashboard.
function route() {
  const evaluation = location.hash.startsWith("#/evaluation");
  document.getElementById("view-chat").hidden = evaluation;
  document.getElementById("view-evaluation").hidden = !evaluation;
  for (const link of document.querySelectorAll("[data-nav]")) {
    const active = (link.dataset.nav === "evaluation") === evaluation;
    if (active) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  }
  if (evaluation) mountEvaluation(document.getElementById("evaluation-root"));
}
window.addEventListener("hashchange", route);

let lastStatus = null;

function paintStatus() {
  if (!lastStatus) return;
  const state = lastStatus;
  const down = Object.entries(state.providers).filter(([, v]) => v !== "available").map(([k]) => k);
  let text = t("status.online");
  let kind = "ok";
  if (!state.reachable) [text, kind] = [t("status.offline"), "bad"];
  else if (!state.ok) [text, kind] = [t("status.dbDown"), "bad"];
  else if (down.length) [text, kind] = [t("status.partial", { list: down.join(", ") }), "warn"];
  statusEl.textContent = text;
  statusEl.dataset.kind = kind;
}

async function checkStatus() {
  lastStatus = await readiness();
  paintStatus();
}

// Switching language redraws the interface. Stored answers are not translated or changed:
// only new answers use the new language.
onLangChange(async () => {
  paintStatus();
  route();
  reloadList();
  if (busy) return; // the pending reply is drawn in the new language when it arrives
  if (!conversationId) return showEmpty(send);
  try {
    renderConversation(await api.getConversation(conversationId));
  } catch {
    /* keep what is on screen */
  }
});

showEmpty(send);
route();
reloadList();
checkStatus();
setInterval(checkStatus, 30000);
loadSummary();
