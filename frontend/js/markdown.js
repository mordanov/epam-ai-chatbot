// Small, safe Markdown subset: paragraphs, headings, lists, bold, italic, code, links.
// Builds DOM nodes only (no innerHTML). Links must be http(s); bare URLs show their host.
import { el, externalLink, hostLabel, isSafeUrl } from "./dom.js";

const INLINE =
  /(\*\*[^*]+\*\*|`[^`]+`|\[[^\]]+\]\(https?:\/\/[^\s)]+\)|https?:\/\/[^\s<>()]+|\*[^*\s][^*]*\*)/g;
const MD_LINK = /^\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)$/;

function appendLink(parent, label, url) {
  parent.append(isSafeUrl(url) ? externalLink(label, url) : label);
}

function inline(parent, text) {
  for (const part of text.split(INLINE)) {
    if (!part) continue;
    const md = MD_LINK.exec(part);
    if (part.startsWith("**") && part.endsWith("**") && part.length > 4) {
      parent.append(el("strong", "", part.slice(2, -2)));
    } else if (part.startsWith("`") && part.endsWith("`") && part.length > 2) {
      parent.append(el("code", "", part.slice(1, -1)));
    } else if (md) {
      appendLink(parent, md[1], md[2]);
    } else if (/^https?:\/\//.test(part)) {
      const trail = /[.,;:!?]+$/.exec(part)?.[0] ?? "";
      const url = trail ? part.slice(0, -trail.length) : part;
      appendLink(parent, hostLabel(url), url);
      if (trail) parent.append(trail);
    } else if (part.startsWith("*") && part.endsWith("*") && part.length > 2) {
      parent.append(el("em", "", part.slice(1, -1)));
    } else {
      parent.append(part);
    }
  }
}

export function renderMarkdown(text) {
  const root = el("div", "md");
  let paragraph = null;
  let list = null;
  const closeBlocks = () => {
    paragraph = null;
    list = null;
  };
  for (const raw of String(text ?? "").split("\n")) {
    const line = raw.trimEnd();
    const heading = /^(#{1,6})\s+(.*)$/.exec(line);
    const item = /^\s*(?:[-*•]|(\d+)[.)])\s+(.*)$/.exec(line);
    if (!line.trim()) {
      closeBlocks();
    } else if (heading) {
      closeBlocks();
      const h = el("h4");
      inline(h, heading[2]);
      root.append(h);
    } else if (item) {
      const kind = item[1] ? "ol" : "ul";
      if (!list || list.tagName.toLowerCase() !== kind) {
        list = el(kind);
        root.append(list);
      }
      paragraph = null;
      const li = el("li");
      inline(li, item[2]);
      list.append(li);
    } else {
      list = null;
      if (!paragraph) {
        paragraph = el("p");
        root.append(paragraph);
      } else {
        paragraph.append(el("br"));
      }
      inline(paragraph, line.trim());
    }
  }
  return root;
}
