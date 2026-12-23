import { api } from "./api.js";
import { clearEmpty, renderConversation, renderMessage, showEmpty, showLoading } from "./chat.js";
import { refreshList } from "./conversations.js";

const form = document.getElementById("composer");
const input = document.getElementById("input");
const sendButton = document.getElementById("send");
const errorEl = document.getElementById("error");

let conversationId = null;
let busy = false;

function showError(message) {
  errorEl.textContent = message || "";
  errorEl.hidden = !message;
}

async function reloadList() {
  try {
    await refreshList(conversationId, openConversation, removeConversation);
  } catch (err) {
    showError(err.message);
  }
}

async function openConversation(id) {
  showError("");
  try {
    renderConversation(await api.getConversation(id));
    conversationId = id;
  } catch (err) {
    showError(err.message);
  }
  await reloadList();
}

async function removeConversation(id) {
  try {
    await api.deleteConversation(id);
  } catch (err) {
    showError(err.message);
    return;
  }
  if (id === conversationId) startNewChat();
  await reloadList();
}

function startNewChat() {
  conversationId = null;
  showError("");
  showEmpty();
  input.focus();
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const text = input.value.trim();
  if (!text || busy) return; // no duplicate submissions while a request is in flight
  busy = true;
  sendButton.disabled = true;
  input.disabled = true;
  showError("");
  clearEmpty();
  renderMessage("user", text);
  input.value = "";
  const loading = showLoading();
  try {
    const reply = await api.chat(conversationId, text);
    conversationId = reply.conversation_id;
    loading.remove();
    renderMessage("assistant", reply.message.content, reply.message.sources, reply.tool_calls);
  } catch (err) {
    loading.remove();
    showError(err.message);
    input.value = text;
  } finally {
    busy = false;
    sendButton.disabled = false;
    input.disabled = false;
    input.focus();
    await reloadList();
  }
});

input.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    form.requestSubmit();
  }
});

document.getElementById("new-chat").addEventListener("click", startNewChat);
showEmpty();
reloadList();
