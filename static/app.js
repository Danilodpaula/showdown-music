const $ = (id) => document.getElementById(id);
const form = $("form");
const status = $("status");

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
    status.textContent = "";
  } catch (error) {
    status.className = "error";
    status.textContent = error.message;
  } finally {
    $("find").disabled = false;
  }
});
