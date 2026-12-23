// Language detection, key parity between EN / RU / ES, and a rendered switch.
import assert from "node:assert/strict";
import { cpSync, mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { pathToFileURL } from "node:url";
import test, { before } from "node:test";
import { JSDOM } from "jsdom";

const ROOT = new URL("../../frontend/", import.meta.url);
const TMP = mkdtempSync(join(tmpdir(), "epam-fe-i18n-"));
cpSync(new URL("js", ROOT), join(TMP, "js"), { recursive: true });
writeFileSync(join(TMP, "package.json"), '{"type":"module"}');
const mod = (name) => import(pathToFileURL(join(TMP, "js", name)));

let i18n, activity, news;

before(async () => {
  const dom = new JSDOM(readFileSync(new URL("index.html", ROOT), "utf8"), { url: "https://example.test/" });
  Object.assign(globalThis, { window: dom.window, document: dom.window.document, location: dom.window.location });
  i18n = await mod("i18n.js");
  activity = await mod("activity.js");
  news = await mod("news.js");
});

const placeholders = (text) => [...text.matchAll(/\{(\w+)\}/g)].map((m) => m[1]).sort().join(",");

test("every English key exists in Russian and Spanish with the same placeholders", () => {
  const { DICT } = i18n;
  for (const lang of ["ru", "es"]) {
    for (const [key, text] of Object.entries(DICT.en)) {
      assert.ok(key in DICT[lang], `${lang} is missing ${key}`);
      assert.equal(placeholders(DICT[lang][key]), placeholders(text), `${lang} ${key} placeholders`);
    }
    for (const key of Object.keys(DICT[lang])) {
      assert.ok(key in DICT.en || key.startsWith("activity.summary."), `${lang} has an unknown key ${key}`);
    }
  }
});

test("the browser language list picks the first supported language, English otherwise", () => {
  assert.equal(i18n.detectLang(["ru-RU", "en"]), "ru");
  assert.equal(i18n.detectLang(["de-DE", "es-MX", "en"]), "es");
  assert.equal(i18n.detectLang(["fr", "de"]), "en");
  assert.equal(i18n.detectLang([]), "en");
  assert.equal(i18n.detectLang(undefined), "en");
});

test("switching the language redraws static text, the page language and new renders", () => {
  i18n.setLang("ru");
  assert.equal(document.documentElement.lang, "ru");
  assert.equal(document.querySelector('[data-i18n="composer.send"]').textContent, "Отправить");
  assert.equal(document.getElementById("input").placeholder, "Спросите о погоде или последних новостях");
  assert.match(activity.agentActivity([]).textContent, /Действия агента · 0 вызовов инструментов/);
  const one = [{ server: "news", tool: "search_news", status: "timeout", duration_ms: 5 }];
  assert.match(activity.agentActivity(one).textContent, /1 вызов инструмента/);
  assert.match(activity.agentActivity(one).textContent, /Время вышло/);
  i18n.setLang("es");
  assert.match(activity.agentActivity(one).textContent, /1 llamada a herramienta/);
  const empty = news.newsCards([{ server: "news", status: "success", result: { topic: "TECHNOLOGY", articles: [] } }]);
  assert.match(empty[0].textContent, /Últimas noticias de tecnología/);
  i18n.setLang("en");
  assert.match(activity.agentActivity(one).textContent, /· 1 tool call(?!s)/);
});

test("unknown keys show the key and unknown languages are ignored", () => {
  assert.equal(i18n.t("no.such.key"), "no.such.key");
  i18n.setLang("de");
  assert.equal(i18n.getLang(), "en");
});
