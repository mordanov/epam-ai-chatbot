// Evaluation view and the compact "Evaluation snapshot". Every number comes from the backend:
// the run saved in PostgreSQL and the manual groundedness review file. Nothing is computed here
// beyond displaying the stored counts.
import { api } from "./api.js";
import { el, formatDateTime } from "./dom.js";

const TARGET = 90; // percent; mirrors TARGET in app/evaluation/run.py

export const summary = { run: null, groundedness: null, loaded: false };

const pct = (ratio) => `${Number((ratio * 100).toFixed(1))}%`;
const modeLabel = (run) => (run.mode === "live" ? "Live run" : "Deterministic run (recorded fixtures)");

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
  box.append(el("summary", "", "Evaluation snapshot"));
  const body = el("div");
  box.append(body);
  const fill = () => {
    const run = summary.run;
    if (!run) {
      body.replaceChildren(el("p", "muted", "No evaluation results available yet."));
      return;
    }
    const list = el("dl", "kvs");
    list.append(row("Tool Selection Accuracy", `${pct(run.tool_selection_accuracy)} (${run.passed_cases} / ${run.total_cases} cases)`));
    const g = summary.groundedness;
    list.append(row("Groundedness", g?.available ? `${g.passed} / ${g.reviewed} answers passed (manual review)` : "No manual review recorded"));
    list.append(row("Evaluation run", `${formatDateTime(run.completed_at ?? run.started_at) ?? "unknown time"} · ${modeLabel(run)}`));
    const note = el("p", "muted small", "Benchmark results for the whole dataset, not a score for this answer. ");
    const link = el("a", "", "Open Evaluation view");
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
  if (!run.completed_at) return "n/a";
  const ms = new Date(run.completed_at) - new Date(run.started_at);
  return ms < 1000 ? `${Math.max(ms, 0)} ms` : `${(ms / 1000).toFixed(1)} s`;
}

function accuracyCard(run) {
  const card = el("section", "card metric");
  card.append(el("h3", "", "Tool Selection Accuracy"));
  if (run.status !== "completed" || run.tool_selection_accuracy === null) {
    card.append(el("p", "muted", `This run did not complete (status: ${run.status}).`));
    return card;
  }
  const value = run.tool_selection_accuracy * 100;
  const met = value >= TARGET;
  card.append(el("div", "big", pct(run.tool_selection_accuracy)));
  card.append(el("p", "", `${run.passed_cases} / ${run.total_cases} test cases passed`));
  const bar = el("div", "bar");
  bar.setAttribute("role", "img");
  bar.setAttribute("aria-label", `${pct(run.tool_selection_accuracy)} accuracy, target ${TARGET}%`);
  const fill = el("div", met ? "bar-fill ok" : "bar-fill bad");
  fill.style.width = `${Math.min(value, 100)}%`;
  const mark = el("div", "bar-target");
  mark.style.left = `${TARGET}%`;
  bar.append(fill, mark);
  card.append(bar);
  const status = el("p", met ? "status ok" : "status bad");
  status.append(el("span", "", met ? "✓" : "✗"), ` Target ≥ ${TARGET}%: ${met ? "met" : "not met"}`);
  card.append(status);
  card.append(el("p", "formula", `${run.passed_cases} / ${run.total_cases} × 100 = ${pct(run.tool_selection_accuracy)}`));
  card.append(el("p", "muted small", `${run.total_cases - run.passed_cases} failed. A case passes only when the executed tool categories exactly equal the expected set; a missing or an extra category fails it.`));
  return card;
}

function groundednessCard(g) {
  const card = el("section", "card metric");
  card.append(el("h3", "", "Groundedness (manual review)"));
  if (!g || !g.available) {
    card.append(el("p", "", "No groundedness review recorded yet."));
    card.append(el("p", "muted small", "The rubric asks a reviewer to score at least 10 answers 1 or 0 against the tool output. No review file exists, so no result is shown. See evaluation/README.md for the file format."));
    return card;
  }
  card.append(el("div", "big", `${g.passed} / ${g.reviewed}`));
  card.append(el("p", "", "answers passed the rubric"));
  card.append(el("p", "formula", `${g.passed} / ${g.reviewed} × 100 = ${pct(g.rate)}`));
  card.append(el("p", "muted small", `${g.failed} failed · rubric v${g.rubric_version} · reviewed by ${g.reviewer} on ${g.review_date}`));
  const fails = g.reviews.filter((r) => r.score === 0);
  if (fails.length) {
    const list = el("ul", "plain");
    for (const r of fails) list.append(el("li", "", `${r.case_id}: ${r.explanation || "no explanation recorded"}`));
    card.append(list);
  }
  return card;
}

function caseTable(run) {
  const wrap = el("div", "table-wrap");
  const table = el("table");
  const head = el("tr");
  for (const h of ["Case", "Category", "Question", "Expected", "Actual", "Result"]) head.append(el("th", "", h));
  const thead = el("thead");
  thead.append(head);
  table.append(thead);
  const body = el("tbody");
  for (const r of run.results) {
    const tr = el("tr", r.passed ? "" : "fail-row");
    tr.append(el("td", "", r.case_key), el("td", "", r.category), el("td", "q", r.question));
    tr.append(el("td", "", r.expected_tools.join(", ") || "none"), el("td", "", r.actual_tools.join(", ") || "none"));
    tr.append(el("td", r.passed ? "ok" : "bad", r.passed ? "✓ Pass" : "✗ Fail"));
    body.append(tr);
  }
  table.append(body);
  wrap.append(table);
  return wrap;
}

export async function mountEvaluation(root) {
  root.replaceChildren(el("p", "muted", "Loading evaluation results…"));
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
  head.append(el("h2", "", "Evaluation"));
  const runBtn = el("button", "secondary", "Run evaluation");
  runBtn.type = "button";
  const status = el("p", "muted small");
  status.setAttribute("role", "status");
  runBtn.addEventListener("click", async () => {
    runBtn.disabled = true; // one run at a time
    status.textContent = "Running the deterministic evaluation…";
    try {
      const fresh = await api.runEvaluation();
      await loadSummary();
      await render(root, await api.listEvaluations(), fresh, null);
    } catch (err) {
      status.textContent = err.code === "EVALUATION_BUSY"
        ? "An evaluation is already running or has just finished. Try again in a minute."
        : `The evaluation failed: ${err.message}`;
      runBtn.disabled = false;
    }
  });
  head.append(runBtn);
  const intro = el("p", "muted", "Evaluation measures the agent against a fixed dataset. The two metrics below are separate and neither is a score for an individual chat answer.");
  const children = [head, status, intro];

  if (loadError) children.push(el("p", "error-inline", `Could not load evaluation results: ${loadError}`));
  else if (!detail) children.push(el("p", "empty-eval", "No evaluation results available yet. Select “Run evaluation” to create the first run."));
  else {
    if (runs.length > 1) {
      const label = el("label", "run-picker", "Run ");
      const select = el("select");
      for (const r of runs) {
        const option = el("option", "", `${formatDateTime(r.started_at)} · ${r.mode} · ${r.tool_selection_accuracy === null ? r.status : pct(r.tool_selection_accuracy)}`);
        option.value = r.id;
        option.selected = r.id === detail.id;
        select.append(option);
      }
      select.addEventListener("change", async () => render(root, runs, await api.getEvaluation(select.value), null));
      label.append(select);
      children.push(label);
    }
    if (detail.mode !== "live") {
      children.push(el("p", "notice", "Deterministic run: model decisions are recorded fixtures and tool execution is mocked. It validates the metric, the category mapping and persistence. It does not measure a live model."));
    }
    const meta = el("dl", "kvs meta");
    meta.append(row("Run time", formatDateTime(detail.completed_at ?? detail.started_at) ?? "unknown"));
    meta.append(row("Dataset", detail.dataset), row("Test cases", String(detail.total_cases)));
    meta.append(row("Status", detail.status), row("Duration", durationText(detail)), row("Mode", `${modeLabel(detail)} · ${detail.model_name}`));
    children.push(meta);
    const grid = el("div", "metrics");
    grid.append(accuracyCard(detail), groundednessCard(summary.groundedness));
    children.push(grid);
    children.push(el("h3", "", "Per-case results"), caseTable(detail));
  }
  root.replaceChildren(...children);
}
