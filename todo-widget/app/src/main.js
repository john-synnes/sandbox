const T = window.__TAURI__;
const invoke = T ? T.core.invoke : async () => { throw new Error("not running in the app"); };
const $ = (id) => document.getElementById(id);

const REFRESH_MS = 30 * 60 * 1000;
let data = null;

const doneKey = () => `done:${data?.date || ""}`;
const doneIds = () => new Set(JSON.parse(localStorage.getItem(doneKey()) || "[]"));
function rememberDone(id) {
  const s = doneIds(); s.add(id);
  localStorage.setItem(doneKey(), JSON.stringify([...s]));
}
function forgetDone(id) {
  const s = doneIds(); s.delete(id);
  localStorage.setItem(doneKey(), JSON.stringify([...s]));
}

function toast(msg) {
  const t = $("toast");
  t.textContent = msg; t.hidden = false;
  clearTimeout(toast.timer);
  toast.timer = setTimeout(() => (t.hidden = true), 4200);
}

function splitName(name) {
  const m = name.match(/^([^:]{2,40}):\s*(.+)$/);
  return m ? [m[1], m[2]] : [null, name];
}

function boardId(item) {
  if (item.board_id) return String(item.board_id);
  const m = (item.url || "").match(/boards\/(\d+)\/pulses/);
  return m ? m[1] : "";
}

function renderItem(item, i) {
  const li = document.createElement("li");
  li.className = "item";
  li.style.setProperty("--i", i);

  const check = document.createElement("button");
  check.className = "check";
  check.setAttribute("aria-label", "Mark done");
  check.addEventListener("click", () => complete(item, li));

  const body = document.createElement("div");
  const [client, rest] = splitName(item.name);
  if (client) {
    const c = document.createElement("span");
    c.className = "client"; c.textContent = client; body.append(c);
  }
  const title = document.createElement("span");
  title.className = "title"; title.textContent = rest;
  title.addEventListener("click", () => item.url && T?.opener.openUrl(item.url));
  body.append(title);
  if (item.why) {
    const w = document.createElement("span");
    w.className = "why" + (/overdue/.test(item.why) ? " hot" : "");
    w.textContent = item.why; body.append(w);
  }
  li.append(check, body);
  return li;
}

function fill(listId, items, emptyText) {
  const ol = $(listId);
  ol.replaceChildren();
  if (!items.length && emptyText) {
    const p = document.createElement("li");
    p.className = "empty"; p.textContent = emptyText; ol.append(p);
  }
  items.forEach((it, i) => ol.append(renderItem(it, i)));
}

async function complete(item, li) {
  li.classList.add("done");
  rememberDone(item.id);
  try {
    await invoke("mark_done", { itemId: String(item.id), boardId: boardId(item) });
    setTimeout(() => { li.classList.add("leaving"); setTimeout(render, 420); }, 650);
  } catch (e) {
    forgetDone(item.id);
    li.classList.remove("done");
    toast(String(e).includes("missing_monday_token") ? "Add your Monday token in Settings to tick tasks off." : `Couldn't update Monday: ${e}`);
  }
}

function render() {
  if (!data) return;
  const done = doneIds();
  const keep = (xs) => (xs || []).filter((x) => !done.has(String(x.id)));
  const today = keep(data.today), overflow = keep(data.today_overflow), week = keep(data.week), admin = keep(data.admin);

  const d = new Date(data.date + "T12:00:00");
  $("weekday").textContent = d.toLocaleDateString("en-GB", { weekday: "long" });
  $("date").textContent = d.toLocaleDateString("en-GB", { day: "numeric", month: "long" });

  const todayStr = new Date().toLocaleDateString("sv-SE");
  const note = $("note");
  const ch = data.changes;
  if (data.date !== todayStr) {
    note.textContent = "Today's list isn't in yet. Showing the last one.";
    note.className = "note warn"; note.hidden = false;
  } else if (ch && (ch.completed.length || ch.new.length)) {
    note.textContent = `Since last run: ${ch.completed.length} done, ${ch.new.length} new.`;
    note.className = "note"; note.hidden = false;
  } else note.hidden = true;

  $("today-count").textContent = today.length + overflow.length || "";
  fill("today", today, "Nothing due today.");
  const ob = $("overflow-btn");
  ob.hidden = overflow.length === 0;
  ob.textContent = `+${overflow.length} more due today`;
  fill("overflow", overflow);

  $("week-count").textContent = week.length || "";
  fill("week", week, "Nothing pressing this week.");

  const ab = $("admin-btn");
  ab.innerHTML = `<span>Admin</span><span class="count">${admin.length} due</span>`;
  ab.parentElement.hidden = admin.length === 0;
  fill("admin", admin);

  $("parked").textContent = `${data.parked_count} parked`;
}

async function refresh() {
  const btn = $("refresh-btn");
  btn.classList.add("spin");
  try {
    data = await invoke("fetch_today");
    render();
  } catch (e) {
    if (String(e).includes("missing_github_token")) openSettings();
    else toast(`Couldn't load the list: ${e}`);
  } finally {
    btn.classList.remove("spin");
  }
}

async function openSettings() {
  const s = await invoke("get_settings").catch(() => ({}));
  ["github_token", "monday_token", "data_repo"].forEach((k) => ($(k).value = s[k] || ""));
  $("list").hidden = true; $("settings").hidden = false;
}
function closeSettings() { $("settings").hidden = true; $("list").hidden = false; }

$("settings").addEventListener("submit", async (e) => {
  e.preventDefault();
  const settings = Object.fromEntries(["github_token", "monday_token", "data_repo"].map((k) => [k, $(k).value.trim()]));
  try {
    await invoke("save_settings", { settings });
    closeSettings(); refresh();
  } catch (err) { toast(`Couldn't save: ${err}`); }
});
$("settings-cancel").addEventListener("click", closeSettings);
$("settings-btn").addEventListener("click", openSettings);
$("refresh-btn").addEventListener("click", refresh);
$("overflow-btn").addEventListener("click", () => ($("overflow").hidden = !$("overflow").hidden));
$("admin-btn").addEventListener("click", (e) => {
  const open = $("admin").hidden;
  $("admin").hidden = !open;
  e.currentTarget.setAttribute("aria-expanded", String(open));
});

if (T) {
  T.event.listen("refresh", refresh);
  T.event.listen("open-settings", openSettings);
}
window.addEventListener("focus", () => data && new Date().toLocaleDateString("sv-SE") !== data.date && refresh());
setInterval(refresh, REFRESH_MS);

// Preview outside the app: load a sample file if one sits next to index.html.
if (!T) fetch("today.sample.json").then((r) => r.json()).then((j) => { data = j; render(); }).catch(() => {});
else refresh();
