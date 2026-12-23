// Weather cards built only from fields the forecast tool actually returned.
import { el, isNumber } from "./dom.js";
import { getLang, t } from "./i18n.js";

// WMO weather interpretation codes (the standard Open-Meteo documents).
const WMO = [
  [[0], "wmo.clear", "☀️"],
  [[1], "wmo.mostlyClear", "🌤️"],
  [[2], "wmo.partlyCloudy", "⛅"],
  [[3], "wmo.overcast", "☁️"],
  [[45, 48], "wmo.fog", "🌫️"],
  [[51, 53, 55], "wmo.drizzle", "🌦️"],
  [[56, 57], "wmo.freezingDrizzle", "🌧️"],
  [[61, 63, 65], "wmo.rain", "🌧️"],
  [[66, 67], "wmo.freezingRain", "🌧️"],
  [[71, 73, 75, 77], "wmo.snow", "🌨️"],
  [[80, 81, 82], "wmo.showers", "🌦️"],
  [[85, 86], "wmo.snowShowers", "🌨️"],
  [[95], "wmo.thunder", "⛈️"],
  [[96, 99], "wmo.hail", "⛈️"],
];

function condition(code) {
  const hit = WMO.find(([codes]) => codes.includes(code));
  return hit ? { label: t(hit[1]), icon: hit[2] } : null;
}

const unit = (units, key) => (units && typeof units[key] === "string" ? units[key] : "");
const num = (value, suffix) => (isNumber(value) ? `${Math.round(value * 10) / 10}${suffix}` : null);
// Provider timestamps already carry the location's offset; read the clock text directly.
const clock = (iso) => (typeof iso === "string" && iso.length >= 16 ? iso.slice(11, 16) : null);
const weekday = (day) => {
  const date = new Date(`${day}T00:00:00Z`);
  return Number.isNaN(date.getTime())
    ? day
    : new Intl.DateTimeFormat(getLang(), { weekday: "short", day: "numeric", timeZone: "UTC" }).format(date);
};

function nearestLocation(forecast, locations) {
  let best = null;
  let bestDistance = Infinity;
  for (const loc of locations) {
    if (!isNumber(loc.latitude) || !isNumber(loc.longitude)) continue;
    const d = Math.hypot(loc.latitude - forecast.latitude, loc.longitude - forecast.longitude);
    if (d < bestDistance) [best, bestDistance] = [loc, d];
  }
  return bestDistance < 0.5 ? best : null; // grid points differ slightly from the place
}

function stat(label, value) {
  const box = el("div", "stat");
  box.append(el("dt", "", label), el("dd", "", value));
  return box;
}

function currentBlock(data) {
  const cur = data.current;
  if (!cur || typeof cur !== "object") return null;
  const units = data.current_units;
  const cond = condition(cur.weather_code);
  const wrap = el("div", "wx-current");
  const main = el("div", "wx-main");
  if (cond) {
    const icon = el("span", "wx-icon", cond.icon);
    icon.setAttribute("aria-hidden", "true");
    main.append(icon);
  }
  const temp = num(cur.temperature_2m, unit(units, "temperature_2m"));
  const text = el("div");
  if (temp) text.append(el("div", "wx-temp", temp));
  if (cond) text.append(el("div", "wx-cond", cond.label));
  main.append(text);
  wrap.append(main);
  const facts = el("dl", "stats");
  const feels = num(cur.apparent_temperature, unit(units, "apparent_temperature"));
  const humidity = num(cur.relative_humidity_2m, unit(units, "relative_humidity_2m"));
  const wind = num(cur.wind_speed_10m, ` ${unit(units, "wind_speed_10m")}`.trimEnd());
  const precip = num(cur.precipitation, ` ${unit(units, "precipitation")}`.trimEnd());
  if (feels) facts.append(stat(t("wx.feels"), feels));
  if (humidity) facts.append(stat(t("wx.humidity"), humidity));
  if (wind) facts.append(stat(t("wx.wind"), wind));
  if (precip) facts.append(stat(t("wx.precip"), precip));
  if (facts.children.length) wrap.append(facts);
  return wrap;
}

function hourlyBlock(data) {
  const hours = Array.isArray(data.hourly) ? data.hourly : [];
  const from = data.current?.time;
  const upcoming = from ? hours.filter((h) => typeof h.time === "string" && h.time >= from.slice(0, 13)) : hours;
  const shown = upcoming.slice(0, 24);
  if (!shown.length) return null;
  const units = data.hourly_units;
  const section = el("section", "wx-section");
  section.append(el("h4", "", t("wx.hourly")));
  const row = el("ul", "hourly");
  row.setAttribute("aria-label", t("wx.hourly"));
  row.tabIndex = 0; // keyboard users can scroll the strip
  for (const h of shown) {
    const cond = condition(h.weather_code);
    const li = el("li", "hour");
    li.append(el("span", "hour-time", clock(h.time) ?? ""));
    if (cond) {
      const icon = el("span", "hour-icon", cond.icon);
      icon.setAttribute("aria-hidden", "true");
      icon.title = cond.label;
      li.append(icon);
    }
    li.append(el("span", "hour-temp", num(h.temperature_2m, unit(units, "temperature_2m")) ?? "–"));
    const rain = num(h.precipitation_probability, unit(units, "precipitation_probability"));
    if (rain) li.append(el("span", "hour-rain", `💧 ${rain}`));
    row.append(li);
  }
  section.append(row);
  return section;
}

function dailyBlock(data) {
  const days = Array.isArray(data.daily) ? data.daily : [];
  if (days.length < 2) return null;
  const units = data.daily_units;
  const section = el("section", "wx-section");
  section.append(el("h4", "", t("wx.daily")));
  const list = el("ul", "daily");
  for (const d of days) {
    const cond = condition(d.weather_code);
    const li = el("li", "day");
    li.append(el("span", "day-name", weekday(d.time)));
    const label = el("span", "day-cond");
    if (cond) {
      const icon = el("span", "", cond.icon);
      icon.setAttribute("aria-hidden", "true");
      label.append(icon, ` ${cond.label}`);
    }
    li.append(label);
    const hi = num(d.temperature_2m_max, unit(units, "temperature_2m_max"));
    const lo = num(d.temperature_2m_min, unit(units, "temperature_2m_min"));
    li.append(el("span", "day-temps", [hi, lo].filter(Boolean).join(" / ")));
    const rain = num(d.precipitation_probability_max, unit(units, "precipitation_probability_max"));
    li.append(el("span", "day-rain", rain ? `💧 ${rain}` : ""));
    list.append(li);
  }
  section.append(list);
  return section;
}

function card(data, location) {
  const box = el("section", "card weather-card");
  box.setAttribute("aria-label", t("wx.aria"));
  const head = el("header", "card-head");
  const place = location
    ? [location.name, location.country].filter((v) => typeof v === "string" && v).join(", ")
    : isNumber(data.latitude) && isNumber(data.longitude)
      ? `${data.latitude.toFixed(2)}, ${data.longitude.toFixed(2)}`
      : t("wx.forecast");
  head.append(el("h3", "", place));
  const updated = clock(data.current?.time);
  head.append(el("span", "muted", updated ? t("wx.current", { time: updated }) : t("wx.forecast")));
  box.append(head);
  for (const part of [currentBlock(data), hourlyBlock(data), dailyBlock(data)]) if (part) box.append(part);
  const foot = el("footer", "card-foot");
  const zone = typeof data.timezone === "string" ? t("wx.zone", { zone: data.timezone }) : "";
  foot.textContent = `${t("wx.source")}${zone}`;
  box.append(foot);
  return box;
}

export function weatherCards(toolCalls) {
  const ok = toolCalls.filter((c) => c.server === "weather" && c.status === "success" && c.result);
  const locations = ok
    .filter((c) => c.tool.endsWith("search_locations"))
    .flatMap((c) => (Array.isArray(c.result?.results) ? c.result.results : []));
  return ok
    .filter((c) => c.tool.endsWith("get_forecast") && c.result && typeof c.result === "object")
    .filter((c) => c.result.current || c.result.hourly || c.result.daily)
    .map((c) => card(c.result, nearestLocation(c.result, locations)));
}
