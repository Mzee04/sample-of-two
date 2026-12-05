"use strict";

const state = {summary: null, notes: {}, id: null, panel: "cases", chart: "ab", logScale: true};
const $ = (selector) => document.querySelector(selector);
const fmt = (value, digits = 1) => value == null ? "—" : `${(value * 100).toFixed(digits)}%`;
const number = (value) => value == null ? "—" : value.toLocaleString("en-US");
const interval = (values) => values?.map((value) => fmt(value)).join(" to ") ?? "—";

function element(tag, text, className) {
  const node = document.createElement(tag);
  if (text != null) node.textContent = text;
  if (className) node.className = className;
  return node;
}

function link(text, href, className) {
  const node = element("a", text, className);
  node.href = href;
  return node;
}

function action(text, className, handler, active) {
  const button = element("button", text, className);
  button.type = "button";
  button.setAttribute("aria-pressed", String(active));
  button.addEventListener("click", handler);
  return button;
}

function metric(label, value, note) {
  const box = element("div", null, "metric");
  box.append(element("div", label, "metric-label"), element("div", value, "metric-value"));
  if (note) box.append(element("div", note, "metric-note"));
  return box;
}

function badge(verdict) {
  return element("span", verdict.replaceAll("_", " "), `verdict ${verdict.toLowerCase()}`);
}

async function json(path) {
  const response = await fetch(path, {cache: "no-cache"});
  if (!response.ok) throw new Error("Evidence could not be loaded");
  return response.json();
}

function overview() {
  const {measured_count: measured, case_count: total, two_run: two, pairs, routing_eval: routing} =
    state.summary;
  $("#overview").replaceChildren(
    metric("Audited PRs", `${measured} / ${total}`, state.summary.live_audit_count ? `${state.summary.live_audit_count} live SIE audits` : "Reviewed benchmark workloads"),
    metric("Two-pair verdict flips", fmt(two?.flip_rate), two
      ? `Equal-weight average over ${two.case_count} PRs · Conditional 95% CI ${interval(two.flip_ci95)}`
      : "Pending measurement"),
    metric("Adaptive A/B pairs", `${number(pairs.used)} / ${number(pairs.fixed)}`, "Used vs. fixed budget"),
    metric("Strict SIE Hit@1", routing?.sie ? fmt(routing.sie.hit_at_1) : "Unmeasured", `BM25 ${fmt(routing?.keyword?.hit_at_1)}`),
  );
  if (two?.cases_with_flips?.length) {
    const flipped = two.cases_with_flips;
    const cases = new Intl.ListFormat("en").format(flipped.map((pr) => `#${pr}`));
    $("#flip-note").textContent = `${cases} drove the flip rate. ${two.case_count - flipped.length} of ${two.case_count} cases had zero flips.`;
    $("#flip-note").hidden = false;
  }
}

function showList() {
  const filter = $("#filter").value.trim().toLowerCase();
  const rows = state.summary.cases.filter(({case: c, decision: d}) => {
    const index = `${c.pr} ${c.title} ${c.benchmark} ${d?.verdict ?? "pending"}`.toLowerCase();
    return filter.split(/\s+/).every((term) => index.includes(term.replace(/^#/, "")));
  });
  $("#case-count").textContent = `${rows.length} shown`;
  const children = rows.map(({case: c, decision: d}) => {
    const button = action(null, "case-button", () => navigate("cases", c.pr), c.pr === state.id);
    if (c.pr === state.id) button.classList.add("current");
    button.dataset.pr = c.pr;
    const row = element("span", null, "case-top");
    row.append(element("span", `#${c.pr}`, "case-id"), badge(d?.verdict ?? "Pending"));
    button.append(row, element("span", c.benchmark || c.title, "case-title"));
    return button;
  });
  $("#case-list").replaceChildren(...children);
  if (!children.length) $("#case-list").append(element("p", "No matching pull requests.", "empty"));
}

function svg(tag, attributes, label) {
  const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
  Object.entries(attributes).forEach(([key, value]) => node.setAttribute(key, value));
  if (label != null) node.textContent = label;
  return node;
}

function chartFor(points) {
  const chart = svg("svg", {viewBox: "0 0 720 164", role: "img",
    "aria-label": state.chart === "ab" ? "Paired base and head timing distributions" : "Two base timing distributions for the A/A control"});
  if (!points.length) return chart;
  const project = (value) => state.logScale ? Math.log10(value) : value;
  const invert = (value) => state.logScale ? 10 ** value : value;
  const flat = points.flat().map((value) => project(value * 1000));
  const min = Math.min(...flat);
  const max = Math.max(...flat);
  const padding = Math.max((max - min) * 0.045, 0.000001);
  const left = min - padding;
  const right = max + padding;
  const scale = (value) => 102 + (value - left) / (right - left) * 576;

  for (let i = 0; i <= 4; i += 1) {
    const val = left + (right - left) * i / 4;
    const x = scale(val);
    chart.append(svg("line", {x1: x, x2: x, y1: 25, y2: 123, class: "grid"}));
    const ms = Math.max(0, invert(val));
    const label = ms < 0.01 ? ms.toPrecision(2) : Number(ms.toPrecision(3)).toString();
    chart.append(svg("text", {x, y: 145, "text-anchor": "middle", class: "tick"}, label));
  }
  chart.append(svg("text", {x: 405, y: 162, "text-anchor": "middle", class: "tick"},
    state.logScale ? "elapsed time · ms (log scale)" : "elapsed time · ms"));
  for (let arm = 0; arm < 2; arm += 1) {
    const y = 52 + arm * 49;
    const color = arm ? "headline" : "baseline";
    const label = state.chart === "aa" ? `Base ${arm ? "B" : "A"}` : arm ? "Head" : "Base";
    chart.append(svg("text", {x: 10, y: y + 4, class: `lane ${color}`}, label));
    chart.append(svg("line", {x1: 102, x2: 678, y1: y, y2: y, class: "grid"}));
    points.forEach((pair, i) => {
      const ms = pair[arm] * 1000;
      const offset = ((i * 17) % 15) - 7;
      const point = svg("circle", {cx: scale(project(ms)), cy: y + offset, r: 3.1,
        opacity: 0.62, class: color});
      point.append(svg("title", {}, `${label}, pair ${i + 1}: ${ms.toPrecision(5)} ms`));
      chart.append(point);
    });
  }
  return chart;
}

function detail(label, text) {
  const box = element("div");
  box.append(element("h4", label));
  if (text instanceof Node) box.append(text);
  else box.append(element("p", text));
  return box;
}

async function showAudit() {
  const selected = state.summary.cases.find((row) => row.case.pr === state.id);
  const panel = $("#audit");
  panel.replaceChildren();
  if (!selected) return;
  const {case: c, decision: d} = selected;
  const top = element("div", null, "audit-top");
  top.append(badge(d?.verdict ?? "Pending"), link(`NetworkX #${c.pr} ↗`,
    `https://github.com/networkx/networkx/pull/${c.pr}`, "audit-link"));
  panel.append(top, element("h2", c.title), element("p", c.workload, "audit-desc"));
  if (!d) return;
  const values = element("div", null, "audit-numbers");
  values.append(metric("Author claim", fmt(c.claimed_effect), c.magnitude),
    metric("Measured reduction", fmt(d.effect)),
    metric("Nominal 95% interval", interval(d.ci95)),
    metric("Adjusted decision interval", interval(d.decision_ci)));
  const precision = d.precision_met == null ? "unavailable" : d.precision_met ? "met" : "missed";
  panel.append(values, element("p",
    `Verdicts use the decision interval, adjusted for sequential looks. Five-point precision target: ${precision}.`,
    "interval-note"));
  const chart = element("div", null, "chart");
  const controls = element("div", null, "chart-controls");
  const heading = element("div", null, "chart-top");
  heading.append(element("h3", "Timing distributions"), controls);
  chart.append(heading);
  const plot = element("div", "Loading paired samples…", "loading");
  chart.append(plot);
  panel.append(chart);

  if (d.verdict === "NOT_DETECTABLE") {
    const extra = d.extra_pairs == null ? "The current sample cannot estimate a useful extension." :
      `Estimated additional pairs: ${number(d.extra_pairs)} (${number(d.extra_ab_pairs)} A/B and ${number(d.extra_aa_pairs)} A/A).`;
    panel.append(element("p", `I'm not sure. ${d.reason[0].toUpperCase()}${d.reason.slice(1)}. ${extra}`, "notice"));
  }
  if (d.verdict === "MAGNITUDE_UNRESOLVED" || (d.verdict === "REGRESSION" && !d.precision_met)) {
    panel.append(element("p", d.reason[0].toUpperCase() + d.reason.slice(1) + ".", "notice"));
  }
  const caseNotes = state.notes.cases?.[c.pr] ?? [];
  for (const paragraph of caseNotes) {
    panel.append(element("p", paragraph, "audit-desc"));
  }
  if (selected.author_method) {
    const local = selected.author_method;
    const readings = link("Trial timings", `data/${c.pr}-author-method.json`);
    const outcome = element("p", `Local author-method check: ${local.base_seconds.toFixed(3)} s base, ${local.head_seconds.toFixed(3)} s head, ${fmt(local.effect)} elapsed-time reduction. `, "audit-desc");
    outcome.append(readings);
    panel.append(outcome);
  }
  const details = element("div", null, "audit-details");
  details.append(detail("Reviewed benchmark", c.benchmark),
    detail("Sampling", `${selected.pairs} A/B pairs · ${selected.control_pairs} A/A pairs`),
    detail("A/A noise floor", fmt(d.aa_noise_floor)),
    detail("Estimated detectable effect", fmt(d.min_detectable_effect)),
    detail("Output check", d.matching_workload_output == null ? "Pending" :
      d.matching_workload_output ? "Output fingerprints match across revisions" : "Output fingerprints differ"),
    detail("Source", selected.source === "live" ? "Live SIE audit" : "Reviewed local benchmark"));
  if (!caseNotes.length) details.append(detail("Reproduction", c.reproduction));
  details.append(detail("Raw timings", link("Download paired samples", `data/${c.pr}.json`)));
  if (selected.route?.length) {
    details.append(detail("SIE top-ranked workload", selected.route[0].id));
  }
  if (selected.routing_status === "reviewed_fallback") {
    details.append(detail("Routing outcome", "SIE missed the reviewed workload. The audit used its registered fallback."));
  }
  panel.append(details);

  try {
    const data = await json(`data/${c.pr}.json`);
    function redraw() {
      controls.replaceChildren(
        action("A/B", "small-button", () => { state.chart = "ab"; redraw(); controls.children[0].focus(); }, state.chart === "ab"),
        action("A/A", "small-button", () => { state.chart = "aa"; redraw(); controls.children[1].focus(); }, state.chart === "aa"),
        action("Log scale", "small-button", () => { state.logScale = !state.logScale; redraw(); controls.children[2].focus(); }, state.logScale));
      plot.className = "";
      plot.replaceChildren(chartFor(data[state.chart]));
    }
    redraw();
  } catch (error) {
    plot.textContent = "Paired samples are unavailable.";
  }
}

function grid(headers, rows) {
  const wrap = element("div", null, "table-wrap");
  const table = element("table");
  const head = element("thead");
  const heading = element("tr");
  headers.forEach((header) => {
    const cell = element("th", header);
    cell.scope = "col";
    heading.append(cell);
  });
  head.append(heading);
  const body = element("tbody");
  rows.forEach((values) => {
    const row = element("tr");
    values.forEach((value) => {
      const cell = element("td");
      cell.append(value);
      row.append(cell);
    });
    body.append(row);
  });
  table.append(head, body);
  wrap.append(table);
  return wrap;
}

function showRouting() {
  const evaluation = state.summary.routing_eval || {};
  const notes = state.notes.routing;
  const panel = $("#routing-panel");
  panel.replaceChildren(element("h2", "Benchmark routing"),
    grid(["Method", "Strict Hit@1", "Hit@3", "Credits debited"], [
      ["BM25", fmt(evaluation.keyword?.hit_at_1), fmt(evaluation.keyword?.hit_at_3), "—"],
      ["SIE", fmt(evaluation.sie?.hit_at_1), fmt(evaluation.sie?.hit_at_3),
        evaluation.sie?.credits_debited ?? "Unmeasured"],
    ]));
  const diagnostic = state.summary.magnitude_diagnostic;
  if (diagnostic) {
    const scores = element("div", null, "routing-numbers");
    const points = (value) => value == null ? "—" : `${(100 * value).toFixed(1)} pp`;
    const extracted = `Across ${diagnostic.extracted} extracted values`;
    scores.append(metric("Missing", `${diagnostic.missing} / ${diagnostic.case_count}`),
      metric("Within 5 percentage points", `${diagnostic.within_five_points} / ${diagnostic.case_count}`),
      metric("Mean absolute error", points(diagnostic.mean_absolute_error), extracted),
      metric("Median absolute error", points(diagnostic.median_absolute_error), extracted));
    panel.append(element("h3", "SIE magnitude extraction"), scores);
    if (notes?.magnitude) panel.append(element("p", notes.magnitude));
  }
  if (evaluation.sie && notes) {
    for (const paragraph of [...notes.framing, notes.cache]) {
      panel.append(element("p", paragraph));
    }
  }
  if (!evaluation.sie) panel.append(element("p", "Live SIE routing evidence is pending.", "notice"));
  if (evaluation.sie && state.summary.reviewed_fallback_count) {
    const count = state.summary.reviewed_fallback_count;
    const noun = count === 1 ? "audit" : "audits";
    panel.append(element("p", `${count} live ${noun} used a reviewed fallback when SIE missed the registered workload. The comparison scores the original rankings.`));
  }
  if (evaluation.rows?.length) {
    if (notes) panel.append(element("p", notes.equivalence_scope));
    panel.append(grid(["PR", "Gold workload", "BM25 first", "SIE first",
      "Functionally equivalent hit (post hoc)"],
    evaluation.rows.map((row) => {
      const review = notes?.asv?.[row.pr];
      const methods = [["SIE", row.sie], ["BM25", row.keyword]]
        .filter(([, method]) => review && method?.ranking[0] === review.candidate
          && method.ranking[1] === row.gold)
        .map(([name]) => name);
      const equivalent = methods.length ? link(methods.join(" and "), review.source) : "—";
      if (methods.length) equivalent.title = review.detail.replaceAll("`", "");
      return [`#${row.pr}`, row.gold, row.keyword?.ranking?.[0] ?? "—",
        row.sie?.ranking?.[0] ?? "—", equivalent];
    })));
  }
}

async function showActions() {
  const panel = $("#actions-panel");
  const injection = state.summary.injection;
  panel.replaceChildren(element("h2", "Action log"),
    element("p", "Tool attempts are recorded in a SHA-256 chain. The published checkpoint uses Ed25519."));
  if (injection) {
    const flags = injection.denylist && injection.sie === "unsafe"
      ? "Both the deterministic denylist and the SIE guard flagged it."
      : `Deterministic denylist: ${injection.denylist ? "flagged" : "clear"}. SIE guard: ${injection.sie}.`;
    panel.append(element("h3", "Synthetic injection demo"), element("pre", injection.text, "payload"),
      element("p", `${flags} Policy ${injection.blocked ? "blocked" : "allowed"} the action.`, "notice"));
  }
  try {
    const data = await json("data/actions.json");
    panel.append(element("p", `${number(data.entries.length)} chain entries · ${number(data.signed_entries)} signed entries`),
      grid(["Entry", "UTC", "Action", "Status", "Record hash"], data.entries.slice().reverse().map(
        (row) => [row.seq, row.utc.slice(0, 19).replace("T", " "), row.action, row.status, row.hash.slice(0, 16)])));
    if (data.signature) panel.append(element("p", `Signer ${data.signature.public_key}`, "key"));
    panel.append(link("Download action log and checkpoint", "data/actions.json"));
  } catch (error) {
    panel.append(element("p", "Action log unavailable.", "notice"));
  }
}

function navigate(panel, id, replace = false) {
  const fragment = panel === "cases" && id ? `audit-${id}` : panel;
  if (replace) history.replaceState(null, "", `#${fragment}`);
  else if (location.hash !== `#${fragment}`) history.pushState(null, "", `#${fragment}`);
  render();
  if (!replace && panel === "cases" && id) {
    const selected = document.querySelector(`[data-pr="${Number(id)}"]`);
    selected?.focus({preventScroll: true});
  }
}

function render() {
  const hash = location.hash.slice(1);
  state.panel = ["routing", "actions"].includes(hash) ? hash : "cases";
  const candidate = Number(/^audit-(\d+)$/.exec(hash)?.[1]);
  const defaultId = state.summary.heroes[0] ?? state.summary.cases[0]?.case.pr;
  state.id = state.summary.cases.some((row) => row.case.pr === candidate) ? candidate : defaultId;
  document.querySelectorAll(".nav").forEach((button) => {
    const selected = button.dataset.panel === state.panel;
    button.setAttribute("aria-pressed", String(selected));
    button.classList.toggle("active", selected);
    $(`#${button.dataset.panel}-panel`).hidden = !selected;
  });
  if (state.panel === "cases") { showList(); showAudit(); }
  if (state.panel === "routing") showRouting();
  if (state.panel === "actions") showActions();
}

async function start() {
  try {
    [state.summary, state.notes] = await Promise.all([
      json("data/summary.json"), json("data/evidence-notes.json").catch(() => ({})),
    ]);
  } catch (error) {
    $("#load-status").textContent = "Could not load the evidence. Reload to try again.";
    return;
  }
  $("#load-status").hidden = true;
  $("#overview").hidden = false;
  $("#filter").addEventListener("input", showList);
  document.querySelectorAll(".nav").forEach((button) =>
    button.addEventListener("click", () => navigate(button.dataset.panel, state.id)));
  addEventListener("popstate", render);
  overview();
  render();
}

start();
