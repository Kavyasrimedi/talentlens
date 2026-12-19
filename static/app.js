// TalentLens dashboard. Plain JavaScript, no libraries.
// All text is inserted with textContent (never innerHTML), so uploaded data cannot inject markup.

const $ = (id) => document.getElementById(id);
const COMPONENTS = [["title", "Title"], ["skills", "Skills"], ["experience", "Experience"], ["company", "Company history"]];
let maxPoints = {};
let state = { results: [], csv: "" };

// Small DOM helper: el("div", "class-name", "text")
function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}
const fmt = (n, d = 1) => Number(n).toFixed(d);

/* ---------- Role summary ---------- */
async function loadRole() {
  const { jd, max_points } = await (await fetch("/api/jd")).json();
  maxPoints = max_points;
  const box = $("role");
  box.replaceChildren(el("h2", null, "Role"), el("p", "role-title", jd.title), el("p", "muted", jd.focus));

  const dl = el("dl");
  [["Experience", jd.experience], ["Location", jd.location]].forEach(([k, v]) => {
    dl.append(el("dt", null, k), el("dd", null, v));
  });
  box.append(dl);

  const lists = el("div", "lists");
  [["Must have", jd.must_have], ["Nice to have", jd.nice_to_have], ["Red flags", jd.red_flags]].forEach(([name, items]) => {
    const col = el("div");
    const ul = el("ul");
    items.forEach((t) => ul.append(el("li", null, t)));
    col.append(el("h3", null, name), ul);
    lists.append(col);
  });
  box.append(lists);
}

/* ---------- Running the ranking ---------- */
function setStatus(message, kind) {
  const s = $("status");
  s.className = kind || "";
  s.replaceChildren();
  if (kind === "busy") s.append(el("span", "spinner"));
  s.append(document.createTextNode(message));
}

document.querySelectorAll("input[name=source]").forEach((radio) =>
  radio.addEventListener("click", () => {
    if (radio.value === "upload") $("file").click();    // click (not change) so it can be reopened
  }));
$("file").addEventListener("change", () => {
  if ($("file").files.length) setStatus("Selected: " + $("file").files[0].name);
});

$("run-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const source = document.querySelector("input[name=source]:checked").value;
  const form = new FormData();
  form.append("source", source);
  if (source === "upload") {
    if (!$("file").files.length) return setStatus("Choose a .json or .jsonl file first.", "error");
    form.append("file", $("file").files[0]);
  }
  $("run").disabled = true;
  setStatus(source === "upload" ? "Uploading and ranking. Large files can take a minute..." : "Ranking...", "busy");
  try {
    const response = await fetch("/api/rank", { method: "POST", body: form });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "Ranking failed.");
    state = { results: data.results, csv: data.csv };
    renderResults(data.summary);
    setStatus(`Done in ${data.summary.seconds}s.`);
  } catch (err) {
    setStatus(err.message, "error");
  } finally {
    $("run").disabled = false;
  }
});

/* ---------- Results ---------- */
function renderResults(summary) {
  $("results").hidden = false;
  const cells = [
    [summary.total.toLocaleString(), "profiles read" + (summary.invalid ? ` (${summary.invalid} unreadable)` : "")],
    [summary.removed_by_filters.toLocaleString(), "removed by filters"],
    [summary.excluded_inconsistent.toLocaleString(), "excluded as inconsistent"],
    [summary.scored.toLocaleString(), "profiles scored"],
    [fmt(summary.top_score), "top score"],
    [fmt(summary.average_score), `average of top ${summary.returned}`],
  ];
  $("metrics").replaceChildren(...cells.map(([value, label]) => {
    const cell = el("div", "metric");
    cell.append(el("b", null, value), el("span", null, label));
    return cell;
  }));

  $("empty").hidden = state.results.length > 0;
  $("download").disabled = state.results.length === 0;
  const rows = $("rows");
  rows.replaceChildren(...state.results.map(buildRow));
  if (state.results.length) selectRow(0, false);
  else $("detail").replaceChildren();
}

function buildRow(r, index) {
  const tr = el("tr");
  tr.tabIndex = 0;
  tr.addEventListener("click", () => selectRow(index, true));
  tr.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); selectRow(index, true); } });

  const who = el("td");
  who.append(el("div", "id", r.candidate_id), el("div", "sub", r.current_title));

  // Stacked bar: each segment is that component's points out of 100.
  const bar = el("div", "bar");
  bar.title = COMPONENTS.map(([k, label]) => `${label} ${fmt(r.components[k])}`).join(", ");
  COMPONENTS.forEach(([k]) => {
    const seg = el("i", k);
    seg.style.width = r.components[k] + "%";
    bar.append(seg);
  });
  const barCell = el("td");
  barCell.append(bar);

  tr.append(el("td", null, String(r.rank)), who, el("td", "hide-sm", fmt(r.years_of_experience) + " yrs"),
            barCell, el("td", "num score", fmt(r.final_score)));
  return tr;
}

function selectRow(index, scroll) {
  [...$("rows").children].forEach((tr, i) => tr.setAttribute("aria-selected", i === index ? "true" : "false"));
  renderDetail(state.results[index]);
  if (scroll && window.matchMedia("(max-width: 900px)").matches) $("detail").scrollIntoView({ behavior: "smooth", block: "start" });
}

function barRow(label, value, max, valueText, extraClass, colourClass) {
  const row = el("div", "part " + (extraClass || ""));
  const track = el("div", "track");
  const fill = el("i", colourClass || "");
  fill.style.width = Math.min(100, (value / max) * 100) + "%";
  track.append(fill);
  row.append(el("span", null, label), track, el("span", "val", valueText));
  return row;
}

function renderDetail(r) {
  const box = $("detail");
  const head = el("header");
  const left = el("div");
  left.append(el("h2", null, `#${r.rank} ${r.candidate_id}`), el("small", null, `${r.current_title}, ${r.location}`));
  head.append(left, el("div", "big", fmt(r.final_score)));

  const reasoning = el("p", "reason", r.reasoning);
  const formula = el("div", "formula",
    `Fit ${fmt(r.raw_score)} × consistency ${fmt(1 - r.consistency_penalty, 2)} × behaviour ${fmt(r.behaviour_multiplier, 2)} = ${fmt(r.final_score)}`);

  const parts = el("section");
  parts.append(el("h3", null, "Fit score breakdown"));
  COMPONENTS.forEach(([k, label]) =>
    parts.append(barRow(label, r.components[k], maxPoints[k], `${fmt(r.components[k])} / ${maxPoints[k]}`, "", k)));

  const skills = el("section");
  skills.append(el("h3", null, "Matched skills"));
  const chips = el("div", "chips");
  if (r.matched_skills.length) r.matched_skills.forEach((s) => chips.append(el("span", null, s)));
  else chips.append(el("small", null, "None of the role's skill areas appear on this profile."));
  skills.append(chips);

  const signals = el("section");
  signals.append(el("h3", null, "Behaviour signals (0-100%)"));
  Object.entries(r.signal_scores).forEach(([name, v]) =>
    signals.append(barRow(name.replace(/_/g, " "), v, 1, Math.round(v * 100) + "%", "signal")));

  box.replaceChildren(head, reasoning, formula, parts, skills, signals);
}

$("download").addEventListener("click", () => {
  // "\ufeff" lets Excel open the file as UTF-8.
  const blob = new Blob(["\ufeff" + state.csv], { type: "text/csv;charset=utf-8" });
  const link = el("a");
  link.href = URL.createObjectURL(blob);
  link.download = "talentlens_ranked_candidates.csv";
  link.click();
  URL.revokeObjectURL(link.href);
});

loadRole().catch(() => setStatus("Could not load the role summary. Is the server running?", "error"));
