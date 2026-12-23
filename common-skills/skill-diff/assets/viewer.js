"use strict";
const el = (id) => document.getElementById(id);
const all = (s) => Array.from(document.querySelectorAll(s));
const esc = (s) =>
  String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
const db = JSON.parse(el("report").textContent);
const root = el("root"),
  last = db.labels.length - 1,
  current = db.proposal ? last - 1 : last;
const labels = db.labels.map(esc),
  filename = db.path.split("/").pop();
const counts = db.text.map((s) => Array.from(s).length);
const differs = (c) => c.parts[base].text !== c.parts[last].text;
const proposed = (c) => c.parts[current].text !== c.parts[last].text;
const pending = db.cards.filter(proposed).length;
const stateNames = { todo: "待讨论", done: "已改动", same: "保留" };
let base = db.base,
  view = "review",
  filter = "change",
  showMarks = true,
  cur = "",
  frame = 0,
  tid;

function icon(key) {
  return `<svg aria-hidden="true"><use href="#${key}"/></svg>`;
}
function opts(active, entries) {
  return entries
    .map(
      ([id, label]) => `<option value="${id}" ${id === active ? "selected" : ""}>${esc(label)}</option>`,
    )
    .join("");
}
el("path").textContent = db.path;
el("status").textContent = db.proposal ? "建议稿未应用" : "实际版本对照";
el("saveLabel").textContent = db.proposal ? "下载建议稿" : "下载目标文件";
document.querySelector('[data-view="draft"]').textContent = db.proposal ? "建议稿全文" : "目标全文";
const choices = db.labels.slice(0, last).map((label, i) => [i, label]);
el("baselines").innerHTML =
  choices.length > 3 || choices.some(([, name]) => name.length > 20)
    ? `<select aria-label="选择原文版本" id="base-select">${opts(base, choices)}</select>`
    : choices.map(([i]) => `<button data-base="${i}">${labels[i]}</button>`).join("");

function stats() {
  let s = `${labels[last]} <b>${counts[last].toLocaleString()}</b> 字符`;
  if (view !== "draft") {
    const delta = counts[last] - counts[base];
    s = `${labels[base]} <b>${counts[base].toLocaleString()}</b> → ` + s;
    if (delta && counts[base])
      s += ` · <strong>${delta < 0 ? "精简" : "增加"} ${Math.abs((delta * 100) / counts[base]).toFixed(1)}%</strong>`;
  }
  if (pending) s += `<span class="suffix"> · ${pending} 项待讨论</span>`;
  el("stats").innerHTML = s;
}
function typeOf(card) {
  if (proposed(card)) return "todo";
  return differs(card) ? "done" : "same";
}
function pane(card, right) {
  const n = right ? last : base,
    p = card.parts[n],
    changed = differs(card);
  const cls = !p.line ? "empty" : changed ? (right ? "new" : "old") : "";
  const position = p.line ? "L" + p.line + (p.end === p.line ? "" : "–" + p.end) : "";
  const sign = p.line && changed ? (right ? "＋" : "−") : "";
  const content = p.line
    ? `<div class="text">${card.diff[base][Number(right)]}</div>`
    : `<div class="gone"><span>${right ? "移除此段" : "此版本没有对应内容"}</span></div>`;
  const eol = (s) => (s.endsWith("\r\n") ? "CRLF" : s.endsWith("\n") ? "LF" : "无末尾换行");
  const hint =
    card.parts[base].line &&
    card.parts[last].line &&
    eol(card.parts[base].text) !== eol(card.parts[last].text)
      ? `<div class="eol">${eol(p.text)}</div>`
      : "";
  return `<div class="pane ${cls}"><div class="versions"><b><span class="sign">${sign}</span>${labels[n]}</b><code>${position}</code></div>${content}${hint}</div>`;
}
function cardHtml(c) {
  const t = typeOf(c),
    a = c.parts[base],
    b = c.parts[last];
  const action =
    t === "same" ? "" : !differs(c) ? "恢复 · " : !a.line ? "新增 · " : !b.line ? "删除 · " : "修改 · ";
  const mid = c.parts[current].text;
  const history =
    mid !== a.text && mid !== b.text
      ? `<details ${!differs(c) ? "open" : ""}><summary>查看中间版本 · ${labels[current]}</summary><div class="middle">${esc(mid) || "此版本没有对应内容"}</div></details>`
      : "";
  return `<article class="card ${t}" id="r${c.id}">
    <div class="cardhead"><span class="no">${c.id}</span><h3>${esc(c.title)}</h3>
    <span class="state ${t}"><span class="dot"></span>${action}${stateNames[t]}</span></div>
    <div class="grid">${pane(c, false)}${pane(c, true)}</div>
    <div class="comment"><span class="mark">${icon("note")}</span><div class="copy"><p><b>批注</b>${esc(c.why)}</p>
      ${c.note ? `<p>${esc(c.note)}</p>` : ""}${history}</div></div>
    </article>`;
}
function annotated() {
  const available = db.cards.filter(
    (c) => c.parts[base].line || c.parts[last].line || c.parts[current].line,
  );
  const filters = [["change", `只看差异 · ${available.filter(differs).length}`]];
  if (pending) filters.push(["todo", `仅待讨论 · ${pending}`]);
  filters.push(["all", `全部批注 · ${available.length}`]);
  const select = opts(filter, filters);
  const visible = available.filter(
    (c) => filter === "all" || (filter === "change" ? differs(c) : proposed(c)),
  );
  let nav = "",
    articles = "",
    lastGroup;
  for (const c of visible) {
    if (lastGroup !== c.group) {
      nav += `<div class="navgroup">${esc(c.group)}</div>`;
      if (lastGroup) articles += "</section>";
      articles += `<section class="section"><h2>${esc(c.group)}</h2>`;
      lastGroup = c.group;
    }
    nav += `<a class="navlink ${typeOf(c)}" href="#r${c.id}" data-go="${c.id}"><span class="i">${c.id}</span><span class="short">${esc(c.title)}</span><span class="dot"></span></a>`;
    articles += cardHtml(c);
  }
  articles += lastGroup ? "</section>" : '<p class="foot">这两个版本没有差异。</p>';
  const jump = opts("", [["", "跳转到条目"], ...visible.map((c) => [c.id, c.id + "  " + c.title])]);
  const legend = Object.entries(stateNames)
    .map(([k, name]) => {
      const n = visible.filter((c) => typeOf(c) === k).length;
      return n ? `<span class="match"><i class="dot ${k}"></i>${name} ${n}</span>` : "";
    })
    .join("");
  return `<div class="content">
    <aside><div class="navtitle">对照目录</div><select id="mega" aria-label="筛选条目" data-filter>${select}</select>
    <nav>${nav}</nav><a href="#top" class="toplink">↑ 回到顶部</a></aside>
    <main class="mainarea"><div class="meta"><div class="legend">${legend}</div>
      <label class="check"><input type="checkbox" id="marks" ${showMarks ? "checked" : ""}>高亮改动词</label></div>
    <div id="mobileNav"><select aria-label="筛选条目" data-filter>${select}</select><select id="jump" aria-label="跳转到条目">${jump}</select></div>
    ${articles}<p class="foot">批注按文件顺序排列。${db.proposal ? `待讨论项以「${labels[current]}」和「${labels[last]}」的差异为准。` : ""}字符数含文件头和空白。 <a href="#top">↑ 顶部</a></p>
    </main></div>`;
}
function fileView() {
  const patch = view === "patch";
  const content = patch
    ? db.patch[base]
        .split("\n")
        .map((line, i) => {
          const cls =
            i < 2
              ? ""
              : line.startsWith("@@")
                ? "range"
                : line[0] === "+"
                  ? "plus"
                  : line[0] === "-"
                    ? "minus"
                    : "";
          return `<span class="${cls}">${esc(line)}</span>`;
        })
        .join("")
    : esc(db.text[last]);
  return `<section class="sheet"><div class="sheethead"><h2>${patch ? labels[base] + " → " + labels[last] : esc(filename) + " · " + labels[last]}</h2>
    <div class="tools"><button class="act" data-action="copy">${icon("copy")}复制${patch ? " diff" : "全文"}</button>
    <button class="act main" data-action="${patch ? "patch" : "save"}">${icon("download")}下载</button></div></div>
    <div id="fulltext" class="raw ${patch ? "diff" : ""}">${content}</div></section>`;
}
function measure() {
  document.documentElement.style.setProperty(
    "--height",
    Math.ceil(el("toolbar").getBoundingClientRect().height) + "px",
  );
}
function active() {
  frame = 0;
  if (view !== "review") return;
  const list = all(".card");
  if (!list.length) return;
  let now = list[0];
  const top = el("toolbar").getBoundingClientRect().bottom + 90;
  for (const row of list) {
    if (row.getBoundingClientRect().top <= top) now = row;
    else break;
  }
  if (innerHeight + scrollY >= document.documentElement.scrollHeight - 2) now = list[list.length - 1];
  cur = now.id.slice(1);
  all(".navlink").forEach((a) => {
    const selected = a.dataset.go === cur;
    a.classList.toggle("now", selected);
    if (selected) a.setAttribute("aria-current", "location");
    else a.removeAttribute("aria-current");
  });
  const link = document.querySelector(".navlink.now"),
    aside = document.querySelector("aside");
  if (link && aside.clientHeight && aside.scrollHeight > aside.clientHeight) {
    const b = link.getBoundingClientRect(),
      a = aside.getBoundingClientRect();
    if (b.bottom > a.bottom) aside.scrollTop += b.bottom - a.bottom + 15;
    if (b.top < a.top) aside.scrollTop -= a.top - b.top + 15;
  }
}
function render(keep = "") {
  el("groupBase").hidden = view === "draft";
  all("[data-base]").forEach((b) => b.setAttribute("aria-pressed", String(+b.dataset.base === base)));
  all("[data-view]").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.view === view)));
  el("toolbar").querySelector(".controls").style.justifyContent = view === "draft" ? "flex-end" : "";
  document.querySelector("header .tools").hidden = view !== "review";
  root.classList.toggle("clean", !showMarks);
  stats();
  root.innerHTML = view === "review" ? annotated() : fileView();
  measure();
  if (keep && el("r" + keep)) el("r" + keep).scrollIntoView({ block: "start" });
  else window.scrollTo(0, 0);
  active();
}
function notify(msg) {
  el("notice").textContent = msg;
  el("notice").hidden = false;
  clearTimeout(tid);
  tid = setTimeout(() => {
    el("notice").hidden = true;
  }, 2100);
}
function save(text, name) {
  const a = document.createElement("a");
  const url = URL.createObjectURL(new Blob([text], { type: "text/plain;charset=utf-8" }));
  a.href = url;
  a.download = name;
  document.body.append(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 3000);
}
async function copyText(text) {
  try {
    await navigator.clipboard.writeText(text);
    notify("已复制");
    return;
  } catch {}
  const area = document.createElement("textarea");
  area.value = text;
  area.style.cssText = "position:fixed;left:-5000px";
  document.body.append(area);
  area.select();
  let ok = false;
  try {
    ok = document.execCommand("copy");
  } catch {}
  area.remove();
  notify(ok ? "已复制" : "请选中文本后手动复制");
}
document.addEventListener("click", (e) => {
  const b = e.target.closest("button,a[data-go]");
  if (!b) return;
  if ("base" in b.dataset) {
    const keep = scrollY > 170 && view === "review" ? cur : "";
    base = Number(b.dataset.base);
    render(keep);
  }
  if ("view" in b.dataset) {
    view = b.dataset.view;
    render();
  }
  if ("go" in b.dataset) {
    e.preventDefault();
    el("r" + b.dataset.go).scrollIntoView({ block: "start" });
    active();
  }
  if (b.dataset.action === "save") save(db.text[last], (db.proposal ? "proposed-" : "") + filename);
  if (b.dataset.action === "patch") save(db.patch[base], filename + ".diff");
  if (b.dataset.action === "copy") copyText(view === "draft" ? db.text[last] : db.patch[base]);
});
document.addEventListener("change", (e) => {
  const target = e.target;
  if (target.id === "base-select") {
    base = Number(target.value);
    render(cur);
  }
  if ("filter" in target.dataset) {
    filter = target.value;
    render();
  }
  if (target.id === "marks") {
    showMarks = target.checked;
    root.classList.toggle("clean", !showMarks);
  }
  if (target.id === "jump" && target.value) {
    el("r" + target.value).scrollIntoView({ block: "start" });
    target.value = "";
    active();
  }
});
window.addEventListener("resize", () => {
  measure();
  active();
});
window.addEventListener(
  "scroll",
  () => {
    if (!frame) frame = requestAnimationFrame(active);
  },
  { passive: true },
);
if ("ResizeObserver" in window) new ResizeObserver(measure).observe(el("toolbar"));
render();
