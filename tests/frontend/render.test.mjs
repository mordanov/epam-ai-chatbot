// Renders the real frontend modules in jsdom with payloads captured from the live providers
// (fixtures/). No network and no mocks of provider data: the payloads are real tool output.
import assert from "node:assert/strict";
import { cpSync, mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { pathToFileURL } from "node:url";
import test, { before } from "node:test";
import { JSDOM } from "jsdom";

const ROOT = new URL("../../frontend/", import.meta.url);
const fixture = (name) => JSON.parse(readFileSync(new URL(`../tests/frontend/fixtures/${name}`, ROOT), "utf8"));
const forecast = fixture("weather-forecast.json");
const locations = fixture("weather-locations.json");
const headlines = fixture("news-headlines.json");

// The served directory has no package.json, so load a copy marked as ES modules.
const TMP = mkdtempSync(join(tmpdir(), "epam-fe-"));
cpSync(new URL("js", ROOT), join(TMP, "js"), { recursive: true });
writeFileSync(join(TMP, "package.json"), '{"type":"module"}');
const mod = (name) => import(pathToFileURL(join(TMP, "js", name)));

let weatherCards, newsCards, agentActivity, renderMarkdown, evaluation, chat;

before(async () => {
  const dom = new JSDOM(readFileSync(new URL("index.html", ROOT), "utf8"), { url: "https://example.test/" });
  Object.assign(globalThis, { window: dom.window, document: dom.window.document, location: dom.window.location });
  ({ weatherCards } = await mod("weather.js"));
  ({ newsCards } = await mod("news.js"));
  ({ agentActivity } = await mod("activity.js"));
  ({ renderMarkdown } = await mod("markdown.js"));
  evaluation = await mod("evaluation.js");
  chat = await mod("chat.js");
});

const weatherCalls = () => [
  { server: "weather", tool: "openmeteo_search_locations", status: "success", duration_ms: 90, result: locations },
  { server: "weather", tool: "openmeteo_get_forecast", status: "success", duration_ms: 210, result: forecast },
];

test("weather card shows the place, current values with provider units and a source", () => {
  const [card] = weatherCards(weatherCalls());
  const text = card.textContent;
  assert.match(text, /Málaga, Spain/);
  assert.ok(text.includes(`${forecast.current.temperature_2m}°C`));
  assert.ok(text.includes(`${forecast.current.relative_humidity_2m}%`));
  assert.ok(text.includes(`${forecast.current.wind_speed_10m} km/h`));
  assert.match(text, /Source: Open-Meteo · Times in Europe\/Madrid/);
});

test("hourly strip starts at the current hour, scrolls, and daily forecast lists every day", () => {
  const [card] = weatherCards(weatherCalls());
  const hours = card.querySelectorAll(".hour");
  assert.ok(hours.length > 0 && hours.length <= 24);
  assert.equal(hours[0].querySelector(".hour-time").textContent, forecast.current.time.slice(11, 13) + ":00");
  assert.equal(card.querySelector(".hourly").tabIndex, 0);
  assert.equal(card.querySelectorAll(".day").length, forecast.daily.length);
});

test("missing and null fields are skipped, not invented", () => {
  const sparse = { latitude: 1, longitude: 2, current: { time: "2026-12-23T10:00+01:00", temperature_2m: 5, relative_humidity_2m: null }, current_units: { temperature_2m: "°C" } };
  const [card] = weatherCards([{ server: "weather", tool: "openmeteo_get_forecast", status: "success", result: sparse }]);
  assert.ok(card.textContent.includes("5°C"));
  assert.ok(!card.textContent.includes("Humidity") && !card.textContent.includes("Feels like"));
  assert.equal(card.querySelectorAll(".hour").length, 0);
  assert.match(card.textContent, /1\.00, 2\.00/); // no place resolved: coordinates, not a made-up name
});

test("failed weather calls produce no card", () => {
  assert.deepEqual(weatherCards([{ server: "weather", tool: "openmeteo_get_forecast", status: "error", result: null }]), []);
});

test("news cards: headline and Read article open the article, no raw URL text", () => {
  const [card] = newsCards([{ server: "news", tool: "get_top_headlines", status: "success", result: headlines }]);
  assert.match(card.querySelector("h3").textContent, /Latest Technology news/i);
  const items = card.querySelectorAll(".news-item");
  assert.equal(items.length, headlines.articles.length);
  const first = items[0];
  const links = first.querySelectorAll("a");
  assert.equal(links.length, 2);
  for (const a of links) {
    assert.equal(a.href, headlines.articles[0].url);
    assert.equal(a.rel, "noopener noreferrer");
  }
  assert.ok(first.textContent.includes(headlines.articles[0].source));
  assert.ok(!card.textContent.includes("https://"), "URLs must not appear as text");
});

test("news with no articles and articles without date or summary", () => {
  const empty = newsCards([{ server: "news", tool: "search_news", status: "success", result: { query: "zzz", articles: [] } }]);
  assert.match(empty[0].textContent, /No articles were found/);
  const bare = newsCards([{ server: "news", tool: "search_news", status: "success", result: { query: "x", articles: [{ title: "Only a title", url: "javascript:alert(1)" }] } }]);
  assert.equal(bare[0].querySelectorAll("a").length, 0, "non-http(s) URLs are never linked");
  assert.match(bare[0].textContent, /Only a title/);
});

test("agent activity lists real tool names, status and duration, collapsed by default", () => {
  const calls = [...weatherCalls(), { server: "news", tool: "search_news", status: "timeout", duration_ms: 20000, result: null }];
  const node = agentActivity(calls);
  assert.equal(node.open, false);
  const text = node.textContent;
  assert.match(text, /3 tool calls/);
  assert.match(text, /weather: openmeteo_get_forecast/);
  assert.match(text, /210 ms/);
  assert.match(text, /Timed out/);
  assert.match(text, /took too long/);
  assert.ok(!/Traceback|Exception/.test(text));
  assert.match(agentActivity([]).textContent, /did not need any live data tools/);
});

test("markdown is rendered as DOM: formatting, safe links, no HTML injection", () => {
  const root = renderMarkdown("**Bold** and `code`\n\n- one\n- two\n\nSee https://example.com/a/very/long/path?x=1. [site](https://example.org) <img src=x onerror=alert(1)> [bad](javascript:alert(1))");
  assert.equal(root.querySelector("strong").textContent, "Bold");
  assert.equal(root.querySelectorAll("li").length, 2);
  const links = [...root.querySelectorAll("a")];
  assert.deepEqual(links.map((a) => a.textContent), ["example.com", "site"]);
  assert.equal(root.querySelector("img"), null);
  assert.ok(root.textContent.includes("<img src=x"));
  assert.ok(!root.innerHTML.includes("javascript:alert(1)\""));
});

function run(overrides = {}) {
  return { id: "r1", dataset: "baseline v1.0", model_name: "recorded-fixtures", prompt_version: "p", status: "completed", mode: "deterministic", total_cases: 20, passed_cases: 19, tool_selection_accuracy: 0.95, started_at: "2026-12-23T10:00:00Z", completed_at: "2026-12-23T10:00:02Z", ...overrides };
}

test("evaluation snapshot: no run means an honest empty message, never fake numbers", async () => {
  evaluation.summary.run = null;
  evaluation.summary.loaded = true;
  const node = evaluation.snapshotNode();
  node.open = true;
  node.dispatchEvent(new window.Event("toggle"));
  await new Promise((r) => setTimeout(r, 0));
  assert.match(node.textContent, /No evaluation results available yet\./);
  assert.ok(!/%/.test(node.textContent));
});

test("evaluation snapshot shows the stored run, labels it a benchmark and links to the view", async () => {
  Object.assign(evaluation.summary, { run: run(), groundedness: { available: false }, loaded: true });
  const node = evaluation.snapshotNode();
  node.open = true;
  node.dispatchEvent(new window.Event("toggle"));
  await new Promise((r) => setTimeout(r, 0));
  const text = node.textContent;
  assert.match(text, /95% \(19 \/ 20 cases\)/);
  assert.match(text, /No manual review recorded/);
  assert.match(text, /Deterministic run/);
  assert.match(text, /not a score for this answer/);
  assert.equal(node.querySelector("a").getAttribute("href"), "#/evaluation");
});

test("assistant message combines text, cards, sources and activity without duplicate raw URLs", () => {
  const calls = [...weatherCalls(), { server: "news", tool: "get_top_headlines", status: "success", duration_ms: 400, result: headlines }];
  const sources = [{ kind: "weather", name: "Open-Meteo", url: "https://open-meteo.com/" }, ...headlines.articles.map((a) => ({ kind: "news", name: a.title, url: a.url }))];
  chat.renderAssistant({ content: "Sunny in Málaga.", sources, tool_calls: calls });
  const box = document.querySelector("#messages .msg.assistant");
  assert.equal(box.querySelectorAll(".weather-card").length, 1);
  assert.equal(box.querySelectorAll(".news-card").length, 1);
  const sourceLine = box.querySelector(".sources").textContent;
  assert.match(sourceLine, /Open-Meteo/);
  assert.ok(!headlines.articles.some((a) => sourceLine.includes(a.title)), "news is sourced by its cards");
  assert.equal(box.querySelector("details.activity").open, false);
});

test("empty state offers the four example prompts and a greeting", () => {
  let clicked = null;
  chat.showEmpty((text) => (clicked = text));
  const buttons = [...document.querySelectorAll(".example")];
  assert.equal(buttons.length, 4);
  assert.match(document.querySelector(".empty h2").textContent, /^Good (morning|afternoon|evening)!$/);
  buttons[0].click();
  assert.equal(clicked, "What's the weather in Málaga today?");
});

test("friendly error with retry, without internals", () => {
  let retried = false;
  chat.renderError("Cannot reach the server.", () => (retried = true));
  const bubble = document.querySelector(".error-bubble");
  assert.equal(bubble.getAttribute("role"), "alert");
  bubble.querySelector("button").click();
  assert.equal(retried, true);
});
