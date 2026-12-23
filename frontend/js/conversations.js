import { api } from "./api.js";

const listEl = document.getElementById("conversation-list");

export async function refreshList(activeId, onSelect, onDelete) {
  const items = await api.listConversations();
  listEl.replaceChildren();
  for (const item of items) {
    const row = document.createElement("li");
    if (item.id === activeId) row.className = "active";
    const open = document.createElement("button");
    open.type = "button";
    open.className = "open";
    open.textContent = item.title;
    open.title = item.title;
    open.addEventListener("click", () => onSelect(item.id));
    const del = document.createElement("button");
    del.type = "button";
    del.textContent = "✕";
    del.setAttribute("aria-label", `Delete conversation ${item.title}`);
    del.addEventListener("click", () => onDelete(item.id));
    row.append(open, del);
    listEl.append(row);
  }
}
