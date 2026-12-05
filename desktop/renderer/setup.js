"use strict";

const $ = (id) => document.getElementById(id);
const bridge = globalThis.labs; // from preload.js
let state = null;

function toolRow(id, name, why) {
  const li = document.createElement("li");
  li.id = `tool-${id}`;
  li.innerHTML = `<span class="dot" aria-hidden="true"></span>
    <span class="name"></span><span class="why"></span><span class="status"></span>
    <span class="bar" hidden><span></span></span>`;
  li.querySelector(".name").textContent = name;
  li.querySelector(".why").textContent = why;
  return li;
}

function setRow(id, cls, text) {
  const li = $(`tool-${id}`);
  if (!li) return;
  li.className = cls;
  li.querySelector(".status").textContent = text;
}

function render() {
  const list = $("tools");
  list.innerHTML = "";
  for (const tool of state.tools) {
    const li = toolRow(tool.id, tool.name, tool.why);
    list.appendChild(li);
    if (tool.ready) {
      setRow(
        tool.id,
        "ready",
        `${tool.found.version}${
          tool.found.fromApp ? " (installed by the app)" : ""
        }`,
      );
    } else if (tool.found) {
      setRow(
        tool.id,
        "todo",
        `${tool.found.version} is too old; the app will download ${tool.minimum} or later`,
      );
    } else {
      setRow(tool.id, "todo", "Will be downloaded");
    }
  }
  list.appendChild(
    toolRow("server", "Lab server", "The lab's own Python packages"),
  );
  setRow(
    "server",
    state.serverReady ? "ready" : "todo",
    state.serverReady ? "Installed" : "Will be installed",
  );

  const select = $("profile");
  select.innerHTML = "";
  const none = document.createElement("option");
  none.value = "";
  none.textContent = state.profiles.length
    ? "Choose a profile…"
    : "No profiles found";
  select.appendChild(none);
  for (const profile of state.profiles) {
    const option = document.createElement("option");
    option.value = profile.name;
    option.textContent = `${profile.name}${profile.sso ? " (SSO)" : ""}${
      profile.region ? `, ${profile.region}` : ""
    }`;
    select.appendChild(option);
  }
  select.value = state.settings.profile;
  $("region").value = state.settings.region;
  $("no-profiles").hidden = state.profiles.length > 0;
  $("data-dir").textContent = state.dataDir;

  const toDo = state.tools.filter((t) => !t.ready).length +
    (state.serverReady ? 0 : 1);
  $("go").textContent = toDo
    ? "Set up and open the labs"
    : "Save and open the labs";
  $("go").disabled = false;
  $("message").textContent = toDo
    ? "The first set-up downloads a few hundred megabytes and takes a few minutes."
    : "Everything's ready.";
}

bridge.onStatus((id, status) => {
  const li = $(`tool-${id}`);
  if (!li) return;
  const bar = li.querySelector(".bar");
  if (status.state === "installing") {
    setRow(
      id,
      "busy",
      status.progress
        ? `Downloading… ${Math.round(status.progress * 100)}%`
        : "Installing…",
    );
    bar.hidden = !status.progress;
    bar.firstElementChild.style.width = `${
      Math.round((status.progress || 0) * 100)
    }%`;
  } else if (status.state === "installed") {
    bar.hidden = true;
    setRow(id, "ready", "Installed");
  } else if (status.state === "failed") {
    bar.hidden = true;
    setRow(id, "failed", "Failed: see Details below");
  }
});

bridge.onLog((text) => {
  const pre = $("log");
  pre.textContent = (pre.textContent + text).slice(-60000);
  pre.scrollTop = pre.scrollHeight;
});

$("profile").addEventListener("change", () => {
  const profile = state.profiles.find((p) => p.name === $("profile").value);
  $("region").placeholder = profile && profile.region
    ? `${profile.region} (from your profile)`
    : "For example eu-west-2";
});

$("go").addEventListener("click", async () => {
  $("go").disabled = true;
  $("profile").disabled = true;
  $("region").disabled = true;
  $("message").className = "message";
  $("message").textContent = "Setting up… you can leave this window open.";
  try {
    await bridge.setup({
      profile: $("profile").value,
      region: $("region").value,
    });
  } catch (error) {
    $("message").className = "message fail";
    $("message").textContent = `Set-up stopped: ${
      String(error.message || error).split("\n")[0]
    }`;
    $("log-box").open = true;
    $("go").disabled = false;
    $("go").textContent = "Try again";
    $("profile").disabled = false;
    $("region").disabled = false;
  }
});

$("data-dir").addEventListener("click", (event) => {
  event.preventDefault();
  bridge.openDataFolder();
});

bridge.state().then((s) => {
  state = s;
  render();
});
