const $ = (id) => document.getElementById(id);
const form = $("form");
const status = $("status");
const HISTORY_KEY = "showdown-music:history";
const HISTORY_MAX = 8;
const NOTE_ICON = '<svg aria-hidden="true" viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M9 18V5l11-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="17" cy="16" r="3"/></svg>';

function loadHistory() {
  try {
    const items = JSON.parse(localStorage.getItem(HISTORY_KEY) || "[]");
    return Array.isArray(items)
      ? items.filter((item) => item && typeof item.link === "string" && typeof item.name === "string").slice(0, HISTORY_MAX)
      : [];
  } catch {
    return [];
  }
}

function saveHistory(items) {
  try {
    localStorage.setItem(HISTORY_KEY, JSON.stringify(items));
  } catch {
    // Storage can be full or disabled (private mode); history is optional.
  }
}

function renderHistory() {
  const items = loadHistory();
  const list = $("history-list");
  list.replaceChildren(
    ...items.map((item) => {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "history-item";
      button.title = item.link;
      button.innerHTML = NOTE_ICON;
      const name = document.createElement("span");
      name.className = "name";
      name.textContent = item.name;
      const meta = document.createElement("span");
      meta.className = "meta";
      meta.textContent = "#" + item.number;
      button.append(name, meta);
      button.addEventListener("click", () => {
        $("link").value = item.link;
        form.requestSubmit();
      });
      const li = document.createElement("li");
      li.append(button);
      return li;
    }),
  );
  $("history").hidden = items.length === 0;
}

function remember(link, data) {
  const items = loadHistory().filter((item) => item.number !== data.battle_number);
  items.unshift({ link, name: data.name, number: data.battle_number });
  saveHistory(items.slice(0, HISTORY_MAX));
  renderHistory();
}

$("clear-history").addEventListener("click", () => {
  saveHistory([]);
  renderHistory();
});
renderHistory();

function show(id, text) {
  $(id).hidden = !text;
  const label = $(id + "-label");
  if (label) label.hidden = !text;
  if (text) $(id).textContent = text;
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const link = $("link").value.trim();
  if (!link) return;

  $("find").disabled = true;
  $("result").hidden = true;
  status.className = "";
  status.textContent = $("use-replay").checked ? "Checking the battle and its public replay…" : "Checking the battle…";

  try {
    const query = new URLSearchParams({ link, replay: $("use-replay").checked ? "1" : "0" });
    const response = await fetch("/api/music?" + query);
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "Something went wrong.");

    $("track").textContent = data.name;
    $("player").src = data.audio_url;
    $("number").textContent = data.battle_number;
    $("formula").textContent = data.formula;
    show("reason", data.reason);
    show("replay-info", data.replay_id ? data.replay : "");
    show("dogars", data.dogars ? `A Koffing nicknamed "Dogars" switches the music to ${data.dogars_track} while it is active on the near side.` : "");
    $("source").href = data.source;
    $("result").hidden = false;
    remember(link, data);
    status.textContent = "";
  } catch (error) {
    status.className = "error";
    status.textContent = error.message;
  } finally {
    $("find").disabled = false;
  }
});
