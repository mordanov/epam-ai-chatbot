// News cards built from the articles the news tool returned. Nothing is invented.
import { el, externalLink, formatDateTime, isSafeUrl } from "./dom.js";
import { hasKey, t } from "./i18n.js";

function heading(result) {
  const topic = typeof result.topic === "string" && result.topic ? result.topic : null;
  if (topic && topic !== "TOP") {
    const name = hasKey(`topic.${topic}`) ? t(`topic.${topic}`) : topic.toLowerCase().replaceAll("_", " ");
    return t("news.latestTopic", { topic: name });
  }
  if (typeof result.query === "string" && result.query) return t("news.latestQuery", { query: result.query });
  return t("news.latest");
}

function article(item) {
  const card = el("article", "news-item");
  const url = isSafeUrl(item.url) ? item.url : null;
  const title = el("h4", "news-title");
  title.append(url ? externalLink(item.title, url) : item.title);
  card.append(title);
  const meta = el("p", "news-meta");
  const date = item.published_at ? formatDateTime(item.published_at) : null;
  const parts = [item.source, date].filter((v) => typeof v === "string" && v);
  if (parts.length) meta.textContent = parts.join(" · ");
  if (parts.length) card.append(meta);
  if (typeof item.summary === "string" && item.summary) card.append(el("p", "news-summary", item.summary));
  if (url) {
    const link = externalLink(t("news.read"), url, "news-link");
    link.append(" ↗");
    card.append(link);
  }
  return card;
}

export function newsCards(toolCalls) {
  const seen = new Set();
  const cards = [];
  for (const call of toolCalls) {
    if (call.server !== "news" || call.status !== "success" || !call.result) continue;
    const list = Array.isArray(call.result.articles) ? call.result.articles : [];
    const items = list.filter((a) => {
      if (!a || typeof a.title !== "string" || !a.title) return false;
      const key = a.url || a.title;
      if (seen.has(key)) return false;
      seen.add(key);
      return true;
    });
    const box = el("section", "card news-card");
    box.append(el("h3", "", heading(call.result)));
    if (!items.length) {
      box.append(el("p", "muted", t("news.none")));
    } else {
      const grid = el("div", "news-grid");
      for (const item of items) grid.append(article(item));
      box.append(grid);
    }
    cards.push(box);
  }
  return cards;
}

export function articleUrls(toolCalls) {
  return new Set(
    toolCalls
      .filter((c) => c.server === "news" && c.status === "success")
      .flatMap((c) => (Array.isArray(c.result?.articles) ? c.result.articles : []))
      .map((a) => a.url),
  );
}
