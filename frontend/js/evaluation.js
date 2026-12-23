// Evaluation view and the compact "Evaluation snapshot". Every number comes from the backend:
// the run saved in PostgreSQL and the manual groundedness review file. Nothing is computed here
// beyond displaying the stored counts.
import { api } from "./api.js";
import { el, formatDateTime } from "./dom.js";
import { hasKey, t } from "./i18n.js";

const TARGET = 90; // percent; mirrors TARGET in app/evaluation/run.py

export const summary = { run: null, groundedness: null, loaded: false };

const pct = (ratio) => `${Number((ratio * 100).toFixed(1))}%`;
const modeLabel = (run) => t(run.mode === "live" ? "eval.mode.live" : "eval.mode.deterministic");
const word = (prefix, value) => (hasKey(`${prefix}.${value}`) ? t(`${prefix}.${value}`) : value);

export async function loadSummary() {
  try {
    const runs = await api.listEvaluations();
    summary.run = runs.find((r) => r.status === "completed" && r.tool_selection_accuracy !== null) ?? null;
  } catch {
    summary.run = null;
  }
  try {
    summary.groundedness = await api.groundedness();
  } catch {
    summary.groundedness = null;
  }
  summary.loaded = true;
}

function row(label, value) {
  const line = el("div", "kv");
  line.append(el("dt", "", label), el("dd", "", value));
  return line;
}

// Reference to the latest benchmark run. It is not a score for the answer above it.
// Filled when opened, so it always shows the newest loaded summary.
export function snapshotNode() {
  const box = el("details", "snapshot");
  box.append(el("summary", "", t("snap.title")));
  const body = el("div");
  box.append(body);
  const fill = () => {
    const run = summary.run;
    if (!run) {
      body.replaceChildren(el("p", "muted", t("snap.none")));
      return;
    }
    const list = el("dl", "kvs");
    list.append(row(t("snap.tsa"), t("snap.cases", { pct: pct(run.tool_selection_accuracy), passed: run.passed_cases, total: run.total_cases })));
    const g = summary.groundedness;
    list.append(row(t("snap.ground"), g?.available ? t("snap.groundVal", { passed: g.passed, reviewed: g.reviewed }) : t("snap.groundNone")));
    list.append(row(t("snap.run"), `${formatDateTime(run.completed_at ?? run.started_at) ?? t("snap.unknownTime")} · ${modeLabel(run)}`));
    const note = el("p", "muted small", t("snap.note"));
    const link = el("a", "", t("snap.link"));
    link.href = "#/evaluation";
    note.append(link);
    body.replaceChildren(list, note);
  };
  box.addEventListener("toggle", async () => {
    if (!box.open) return;
    if (!summary.loaded) await loadSummary();
    fill();
  });
  return box;
}

function durationText(run) {
  if (!run.completed_at) return t("eval.na");
  const ms = new Date(run.completed_at) - new Date(run.started_at);
  return ms < 1000 ? `${Math.max(ms, 0)} ms` : `${(ms / 1000).toFixed(1)} s`;
}

function accuracyCard(run) {
  const card = el("section", "card metric");
  card.append(el("h3", "", t("eval.tsa")));
  if (run.status !== "completed" || run.tool_selection_accuracy === null) {
    card.append(el("p", "muted", t("eval.notCompleted", { status: word("eval.status", run.status) })));
    return card;
  }
  const value = run.tool_selection_accuracy * 100;
  const met = value >= TARGET;
  card.append(el("div", "big", pct(run.tool_selection_accuracy)));
  card.append(el("p", "", t("eval.passedOf", { passed: run.passed_cases, total: run.total_cases })));
  const bar = el("div", "bar");
  bar.setAttribute("role", "img");
  bar.setAttribute("aria-label", t("eval.barAria", { pct: pct(run.tool_selection_accuracy), target: TARGET }));
  const fill = el("div", met ? "bar-fill ok" : "bar-fill bad");
  fill.style.width = `${Math.min(value, 100)}%`;
  const mark = el("div", "bar-target");
  mark.style.left = `${TARGET}%`;
  bar.append(fill, mark);
  card.append(bar);
  const status = el("p", met ? "status ok" : "status bad");
  status.append(el("span", "", met ? "✓" : "✗"), ` ${t(met ? "eval.met" : "eval.notMet", { target: TARGET })}`);
  card.append(status);
  card.append(el("p", "formula", `${run.passed_cases} / ${run.total_cases} × 100 = ${pct(run.tool_selection_accuracy)}`));
  card.append(el("p", "muted small", t("eval.failedNote", { n: run.total_cases - run.passed_cases })));
  return card;
}

function groundednessCard(g) {
  const card = el("section", "card metric");
  card.append(el("h3", "", t("eval.groundTitle")));
  if (!g || !g.available) {
    card.append(el("p", "", t("eval.groundNone")));
    card.append(el("p", "muted small", t("eval.groundNoneNote")));
    return card;
  }
  card.append(el("div", "big", `${g.passed} / ${g.reviewed}`));
  card.append(el("p", "", t("eval.groundPassed")));
  card.append(el("p", "formula", `${g.passed} / ${g.reviewed} × 100 = ${pct(g.rate)}`));
  card.append(el("p", "muted small", t("eval.groundMeta", { failed: g.failed, version: g.rubric_version, reviewer: g.reviewer, date: g.review_date })));
  const fails = g.reviews.filter((r) => r.score === 0);
  if (fails.length) {
    const list = el("ul", "plain");
    for (const r of fails) list.append(el("li", "", `${r.case_id}: ${r.explanation || t("eval.noExplanation")}`));
    card.append(list);
  }
  return card;
}

function caseTable(run) {
  const wrap = el("div", "table-wrap");
  const table = el("table");
  const head = el("tr");
  for (const h of ["case", "category", "question", "expected", "actual", "result"]) head.append(el("th", "", t(`eval.col.${h}`)));
  const thead = el("thead");
  thead.append(head);
  table.append(thead);
  const body = el("tbody");
  for (const r of run.results) {
    const tr = el("tr", r.passed ? "" : "fail-row");
    tr.append(el("td", "", r.case_key), el("td", "", word("cat", r.category)), el("td", "q", r.question));
    tr.append(el("td", "", r.expected_tools.map((c) => word("cat", c)).join(", ") || t("eval.none")), el("td", "", r.actual_tools.map((c) => word("cat", c)).join(", ") || t("eval.none")));
    tr.append(el("td", r.passed ? "ok" : "bad", t(r.passed ? "eval.pass" : "eval.fail")));
    body.append(tr);
  }
  table.append(body);
  wrap.append(table);
  return wrap;
}

export async function mountEvaluation(root) {
  root.replaceChildren(el("p", "muted", t("eval.loading")));
  let runs = [];
  let detail = null;
  let loadError = null;
  try {
    runs = await api.listEvaluations();
    const latest = runs.find((r) => r.status === "completed") ?? runs[0];
    if (latest) detail = await api.getEvaluation(latest.id);
  } catch (err) {
    loadError = err.message;
  }
  if (!summary.loaded) await loadSummary();
  await render(root, runs, detail, loadError);
}

async function render(root, runs, detail, loadError) {
  const head = el("div", "view-head");
  head.append(el("h2", "", t("eval.title")));
  const runBtn = el("button", "secondary", t("eval.run"));
  runBtn.type = "button";
  const status = el("p", "muted small");
  status.setAttribute("role", "status");
  runBtn.addEventListener("click", async () => {
    runBtn.disabled = true; // one run at a time
    status.textContent = t("eval.running");
    try {
      const fresh = await api.runEvaluation();
      await loadSummary();
      await render(root, await api.listEvaluations(), fresh, null);
    } catch (err) {
      status.textContent = err.code === "EVALUATION_BUSY" ? err.message : t("eval.failed", { message: err.message });
      runBtn.disabled = false;
    }
  });
  head.append(runBtn);
  const intro = el("p", "muted", t("eval.intro"));
  const children = [head, status, intro];

  if (loadError) children.push(el("p", "error-inline", t("eval.loadError", { message: loadError })));
  else if (!detail) children.push(el("p", "empty-eval", t("eval.empty")));
  else {
    if (runs.length > 1) {
      const label = el("label", "run-picker", t("eval.picker"));
      const select = el("select");
      for (const r of runs) {
        const option = el("option", "", `${formatDateTime(r.started_at)} · ${word("eval.mode", r.mode)} · ${r.tool_selection_accuracy === null ? word("eval.status", r.status) : pct(r.tool_selection_accuracy)}`);
        option.value = r.id;
        option.selected = r.id === detail.id;
        select.append(option);
      }
      select.addEventListener("change", async () => render(root, runs, await api.getEvaluation(select.value), null));
      label.append(select);
      children.push(label);
    }
    if (detail.mode !== "live") {
      children.push(el("p", "notice", t("eval.notice")));
    }
    const meta = el("dl", "kvs meta");
    meta.append(row(t("eval.runTime"), formatDateTime(detail.completed_at ?? detail.started_at) ?? t("eval.unknown")));
    meta.append(row(t("eval.dataset"), detail.dataset), row(t("eval.cases"), String(detail.total_cases)));
    meta.append(row(t("eval.statusLabel"), word("eval.status", detail.status)), row(t("eval.duration"), durationText(detail)), row(t("eval.mode"), `${modeLabel(detail)} · ${detail.model_name}`));
    children.push(meta);
    const grid = el("div", "metrics");
    grid.append(accuracyCard(detail), groundednessCard(summary.groundedness));
    children.push(grid);
    children.push(el("h3", "", t("eval.perCase")), caseTable(detail));
  }
  root.replaceChildren(...children);
}
