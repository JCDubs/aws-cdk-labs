// The lab page: tasks on the left, instructions and a code editor on the right.
// Plain JavaScript, no build step. Monaco (the VS Code editor) is served from node_modules.
"use strict";

const LAB = globalThis.LAB;
const RESULT = "##LABS-RESULT##";
const EXIT = "##LABS-EXIT##";
const $ = (id) => document.getElementById(id);

const state = {
  language: null,
  tasks: [],
  files: [],
  current: null,
  activeFile: null,
  models: new Map(), // path -> monaco model
  dirty: new Set(),
  busy: false,
  editor: null,
  monaco: null,
  syncing: false,
  terminal: null,
  socket: null,
  fit: null,
};

const storageKey = (name) => `labs:${LAB.lesson}:${name}`;

// API

function api(path, options = {}) {
  const url = `/api/lessons/${LAB.lesson}${path}${path.includes("?") ? "&" : "?"}language=${state.language}`;
  return fetch(url, { credentials: "same-origin", ...options });
}

async function json(path, options) {
  const response = await api(path, options);
  const body = await response.json();
  if (!response.ok) throw new Error(body.error || response.statusText);
  return body;
}

// Console

function log(text, cls) {
  const consoleEl = $("console");
  const span = document.createElement("span");
  if (cls) span.className = cls;
  span.textContent = text;
  consoleEl.appendChild(span);
  consoleEl.scrollTop = consoleEl.scrollHeight;
}

async function streamCommand(path) {
  await saveAll();
  setBusy(true);
  let result = null;
  let exitCode = null;
  try {
    const response = await api(path, { method: "POST" });
    if (!response.ok) {
      log(`${await response.text()}\n`, "fail");
      return { result, exitCode };
    }
    const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
    let buffer = "";
    for (;;) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += value;
      const lines = buffer.split("\n");
      buffer = lines.pop();
      for (const line of lines) {
        if (line.startsWith(RESULT)) result = JSON.parse(line.slice(RESULT.length));
        else if (line.startsWith(EXIT)) exitCode = Number(line.slice(EXIT.length));
        else log(`${line}\n`, line.startsWith("$ ") || line.startsWith("Checking your") ? "cmd" : undefined);
      }
    }
  } catch (error) {
    log(`\n${error}\n`, "fail");
  } finally {
    setBusy(false);
  }
  return { result, exitCode };
}

function setBusy(busy) {
  state.busy = busy;
  $("running").hidden = !busy;
  $("check").disabled = busy;
  document.querySelectorAll(".task-actions button, #reset").forEach((b) => (b.disabled = busy));
}

// Tasks

function renderTasks() {
  const list = $("tasks");
  list.innerHTML = "";
  state.tasks.forEach((task, index) => {
    const li = document.createElement("li");
    li.className = "task";
    if (task.done) li.classList.add("done");
    if (task.failed) li.classList.add("failed");
    if (state.current && task.id === state.current.id) li.classList.add("current");
    const button = document.createElement("button");
    button.type = "button";
    button.innerHTML = `<span class="mark" aria-hidden="true"></span><span class="title"></span>`;
    button.querySelector(".mark").textContent = task.done ? "✓" : String(index + 1);
    button.querySelector(".title").textContent = task.title;
    button.setAttribute("aria-label", `Task ${index + 1}: ${task.title}${task.done ? " (done)" : ""}`);
    if (task.optional || task.localOnly) {
      const tag = document.createElement("span");
      tag.className = "tag";
      tag.textContent = task.optional ? "Optional" : "Your machine";
      button.appendChild(tag);
    }
    button.addEventListener("click", () => selectTask(task.id));
    li.appendChild(button);
    list.appendChild(li);
  });
  const done = state.tasks.filter((t) => t.done).length;
  $("task-progress").textContent = `${done}/${state.tasks.length}`;
}

async function selectTask(taskId) {
  const task = state.tasks.find((t) => t.id === taskId) || state.tasks[0];
  state.current = task;
  localStorage.setItem(storageKey(`task:${state.language}`), task.id);
  renderTasks();
  setStatus("", "");
  const index = state.tasks.indexOf(task);
  $("task-label").textContent = `Task ${index + 1} of ${state.tasks.length}`;
  $("task-kind").textContent = { code: "Write code", aws: "Use AWS", read: "Read" }[task.kind] || "";
  const { html } = await json(`/tasks/${task.id}`);
  const article = $("instructions");
  article.innerHTML = html;
  article.scrollTop = 0;
  article.querySelectorAll("a[href^='http']").forEach((a) => {
    a.target = "_blank";
    a.rel = "noopener";
  });
  if (state.monaco) colorize(article);
  renderActions(task);
  if (task.files.length) {
    await openFile(task.files[0]);
  }
  renderTabs();
}

function renderActions(task) {
  const bar = $("task-actions");
  bar.innerHTML = "";
  if (task.hasSolution) {
    const spacer = document.createElement("span");
    spacer.className = "spacer";
    bar.appendChild(spacer);
    const show = document.createElement("button");
    show.type = "button";
    show.className = "secondary";
    show.textContent = "Show solution";
    show.addEventListener("click", () => confirmSolution(task, show));
    bar.appendChild(show);
  }
}

function confirmSolution(task, button) {
  const box = document.createElement("span");
  box.className = "confirm";
  box.innerHTML = `<span>Replace your code with the solution?</span>`;
  const yes = document.createElement("button");
  yes.className = "secondary small";
  yes.textContent = "Yes, show me";
  const no = document.createElement("button");
  no.className = "secondary small";
  no.textContent = "Cancel";
  box.append(yes, no);
  button.replaceWith(box);
  no.addEventListener("click", () => box.replaceWith(button));
  yes.addEventListener("click", async () => {
    const { files } = await json(`/tasks/${task.id}/solution`);
    for (const [path, content] of Object.entries(files)) {
      await json(`/file?path=${encodeURIComponent(path)}`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ content }),
      });
      const model = state.models.get(path);
      if (model) model.setValue(content);
      state.dirty.delete(path);
    }
    await refreshFiles();
    if (Object.keys(files).length) await openFile(Object.keys(files)[0]);
    box.replaceWith(button);
    setStatus("The solution is in the editor. Read it through, then press Check.", "busy");
  });
}

function setStatus(message, cls) {
  const el = $("check-status");
  el.className = `check-status ${cls}`;
  el.textContent = message;
}

async function runCheck() {
  const task = state.current;
  setStatus("Checking…", "busy");
  showPanel("output");
  log(`\n▶ Check: ${task.title}\n`, "cmd");
  const { result } = await streamCommand(`/tasks/${task.id}/check`);
  if (!result) {
    setStatus("The check didn't finish. See the output below.", "fail");
    return;
  }
  task.done = result.passed;
  task.failed = !result.passed;
  log(`${result.passed ? "✓" : "✗"} ${result.message}\n`, result.passed ? "pass" : "fail");
  setStatus(result.message, result.passed ? "pass" : "fail");
  renderTasks();
  if (result.passed) {
    const next = state.tasks[state.tasks.indexOf(task) + 1];
    if (next) {
      const button = document.createElement("button");
      button.className = "primary next";
      button.textContent = `Next: ${next.title} →`;
      button.addEventListener("click", () => selectTask(next.id));
      $("check-status").appendChild(document.createElement("br"));
      $("check-status").appendChild(button);
    } else {
      $("check-status").append(" That's every task. Well done!");
    }
  }
}

// Files and editor

async function refreshFiles() {
  const data = await json("/state");
  state.files = data.files;
  renderTabs();
}

function renderTabs() {
  const tabs = $("file-tabs");
  tabs.innerHTML = "";
  const primary = new Set(state.current ? state.current.files : []);
  const ordered = [...primary].filter((f) => state.files.includes(f) || state.models.has(f));
  ordered.push(...state.files.filter((f) => !primary.has(f)));
  for (const path of ordered) {
    const tab = document.createElement("button");
    tab.type = "button";
    tab.role = "tab";
    tab.className = "tab";
    if (primary.has(path)) tab.classList.add("primary-file");
    if (path === state.activeFile) tab.classList.add("active");
    tab.textContent = path;
    tab.title = primary.has(path) ? "You'll edit this file in this task" : path;
    tab.addEventListener("click", () => openFile(path).then(renderTabs));
    tabs.appendChild(tab);
  }
}

function languageFor(path) {
  if (path.endsWith(".py")) return "python";
  if (path.endsWith(".ts")) return "typescript";
  if (path.endsWith(".json")) return "json";
  if (path.endsWith(".md")) return "markdown";
  return "plaintext";
}

async function openFile(path) {
  if (!state.editor) return;
  let model = state.models.get(path);
  if (!model) {
    const { content } = await json(`/file?path=${encodeURIComponent(path)}`);
    const uri = state.monaco.Uri.parse(`file:///${state.language}/${path}`);
    model = state.monaco.editor.getModel(uri) || state.monaco.editor.createModel(content, languageFor(path), uri);
    model.setValue(content);
    model.onDidChangeContent(() => {
      if (state.syncing) return;
      state.dirty.add(path);
      scheduleSave();
    });
    state.models.set(path, model);
  }
  state.activeFile = path;
  state.editor.setModel(model);
}

let saveTimer = null;
function scheduleSave() {
  clearTimeout(saveTimer);
  saveTimer = setTimeout(saveAll, 700);
}

async function saveAll() {
  clearTimeout(saveTimer);
  for (const path of [...state.dirty]) {
    const model = state.models.get(path);
    state.dirty.delete(path);
    await json(`/file?path=${encodeURIComponent(path)}`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ content: model.getValue() }),
    });
  }
}

function colorize(root) {
  root.querySelectorAll("pre code").forEach((code) => {
    const match = /language-(\w+)/.exec(code.className);
    if (!match) return;
    code.setAttribute("data-lang", match[1] === "ts" ? "typescript" : match[1]);
    code.textContent = code.textContent.replace(/\n+$/, ""); // no empty last line
    state.monaco.editor.colorizeElement(code, { theme: "vs" });
  });
}

// Bottom panel: the terminal and the check output

function showPanel(name) {
  const terminal = name === "terminal";
  $("terminal").hidden = !terminal;
  $("console").hidden = terminal;
  $("clear-console").hidden = terminal;
  $("tab-terminal").classList.toggle("active", terminal);
  $("tab-output").classList.toggle("active", !terminal);
  $("tab-terminal").setAttribute("aria-selected", String(terminal));
  $("tab-output").setAttribute("aria-selected", String(!terminal));
  if (terminal) {
    fitTerminal();
    state.terminal && state.terminal.focus();
  }
}

function initTerminal() {
  const term = new globalThis.Terminal({
    cursorBlink: true,
    fontFamily: getComputedStyle(document.documentElement).getPropertyValue("--mono") || "monospace",
    fontSize: 13,
    scrollback: 5000,
    theme: { background: "#0f1720", foreground: "#d6e2ec", cursor: "#5eead4" },
  });
  const fit = new globalThis.FitAddon.FitAddon();
  term.loadAddon(fit);
  term.open($("terminal"));
  term.onData((data) => send({ type: "input", data }));
  term.onResize(({ cols, rows }) => send({ type: "resize", cols, rows }));
  new ResizeObserver(() => fitTerminal()).observe($("terminal"));
  state.terminal = term;
  state.fit = fit;
}

function fitTerminal() {
  if (!state.fit || $("terminal").hidden) return;
  try {
    state.fit.fit();
  } catch {
    // not visible yet
  }
}

function send(message) {
  if (state.socket && state.socket.readyState === WebSocket.OPEN) state.socket.send(JSON.stringify(message));
}

let syncTimer = null;
function connectTerminal() {
  if (state.socket) {
    state.socket.onclose = null;
    state.socket.close();
  }
  const term = state.terminal;
  term.reset();
  fitTerminal();
  const scheme = location.protocol === "https:" ? "wss" : "ws";
  const url = `${scheme}://${location.host}/api/lessons/${LAB.lesson}/terminal?language=${state.language}` +
    `&cols=${term.cols}&rows=${term.rows}`;
  const socket = new WebSocket(url);
  state.socket = socket;
  const status = $("terminal-status");
  status.className = "terminal-status";
  status.textContent = `${LAB.languages[state.language]} project`;
  socket.onmessage = (event) => {
    term.write(event.data);
    // Commands can create or change files: pick that up once the terminal goes quiet.
    clearTimeout(syncTimer);
    syncTimer = setTimeout(syncFromDisk, 600);
  };
  socket.onclose = () => {
    status.className = "terminal-status down";
    status.textContent = "Terminal closed. Click here to start a new one.";
    status.onclick = () => {
      status.onclick = null;
      connectTerminal();
    };
  };
}

async function syncFromDisk() {
  const data = await json("/state");
  const added = data.files.some((f) => !state.files.includes(f));
  const removed = state.files.some((f) => !data.files.includes(f));
  state.files = data.files;
  for (const [path, model] of state.models) {
    if (state.dirty.has(path) || !data.files.includes(path)) continue;
    const { content } = await json(`/file?path=${encodeURIComponent(path)}`);
    if (content !== model.getValue()) {
      state.syncing = true;
      model.pushEditOperations([], [{ range: model.getFullModelRange(), text: content }], () => null);
      state.syncing = false;
    }
  }
  if (added || removed) renderTabs();
}

// Loading and switching language

async function loadLanguage(language) {
  await saveAll();
  state.language = language;
  localStorage.setItem(storageKey("language"), language);
  $("language").value = language;
  for (const model of state.models.values()) model.dispose();
  state.models.clear();
  state.activeFile = null;
  connectTerminal();
  const data = await json("/state");
  state.tasks = data.tasks;
  state.files = data.files;
  const remembered = localStorage.getItem(storageKey(`task:${language}`));
  const firstOpen = state.tasks.find((t) => !t.done && !t.optional) || state.tasks[0];
  await selectTask(remembered && state.tasks.some((t) => t.id === remembered) ? remembered : firstOpen.id);
}

function initResizers() {
  const lab = $("lab");
  const right = $("right");
  const drag = (gutter, onMove) => {
    gutter.addEventListener("pointerdown", (event) => {
      gutter.setPointerCapture(event.pointerId);
      gutter.classList.add("dragging");
      const move = (e) => onMove(e);
      const up = () => {
        gutter.classList.remove("dragging");
        gutter.removeEventListener("pointermove", move);
        gutter.removeEventListener("pointerup", up);
        state.editor && state.editor.layout();
      };
      gutter.addEventListener("pointermove", move);
      gutter.addEventListener("pointerup", up);
    });
  };
  drag($("gutter-v"), (e) => {
    const rect = lab.getBoundingClientRect();
    const pct = Math.min(55, Math.max(20, ((e.clientX - rect.left) / rect.width) * 100));
    document.documentElement.style.setProperty("--left", `${pct}%`);
  });
  drag($("gutter-panel"), (e) => {
    const rect = $("workbench").getBoundingClientRect();
    const pct = Math.min(80, Math.max(15, ((rect.bottom - e.clientY) / rect.height) * 100));
    document.documentElement.style.setProperty("--panel", `${pct}%`);
    fitTerminal();
  });
  drag($("gutter-h"), (e) => {
    const rect = right.getBoundingClientRect();
    const pct = Math.min(75, Math.max(20, ((e.clientY - rect.top) / rect.height) * 100));
    document.documentElement.style.setProperty("--top", `${pct}%`);
  });
}

function initMonaco() {
  return new Promise((resolve) => {
    globalThis.require.config({ paths: { vs: "/vendor/monaco/vs" } });
    globalThis.require(["vs/editor/editor.main"], () => {
      const monaco = globalThis.monaco;
      // Without aws-cdk-lib's type definitions every import would be flagged, so
      // keep syntax errors but switch off type checking.
      for (const defaults of [monaco.languages.typescript.typescriptDefaults]) {
        defaults.setDiagnosticsOptions({ noSemanticValidation: true, noSyntaxValidation: false });
        defaults.setCompilerOptions({
          target: monaco.languages.typescript.ScriptTarget.ES2022,
          allowNonTsExtensions: true,
        });
      }
      state.monaco = monaco;
      state.editor = monaco.editor.create($("editor"), {
        theme: "vs-dark",
        automaticLayout: true,
        fontSize: 14,
        minimap: { enabled: false },
        scrollBeyondLastLine: false,
        tabSize: 4,
        renderWhitespace: "boundary",
      });
      state.editor.addCommand(monaco.KeyMod.CtrlCmd | monaco.KeyCode.KeyS, () => saveAll());
      resolve();
    });
  });
}

async function main() {
  initResizers();
  $("check").addEventListener("click", runCheck);
  $("clear-console").addEventListener("click", () => ($("console").textContent = ""));
  $("language").addEventListener("change", (e) => loadLanguage(e.target.value));
  $("reset").addEventListener("click", async () => {
    const button = $("reset");
    if (button.dataset.confirm !== "yes") {
      button.dataset.confirm = "yes";
      button.textContent = "Click again to wipe your code";
      setTimeout(() => {
        button.dataset.confirm = "";
        button.textContent = "Start again";
      }, 4000);
      return;
    }
    button.dataset.confirm = "";
    button.textContent = "Start again";
    if (state.socket) {
      state.socket.onclose = null;
      state.socket.close(); // the shell's folder is about to be replaced
    }
    await json("/reset", { method: "POST" });
    localStorage.removeItem(storageKey(`task:${state.language}`));
    log("\nStarted again from the starter project.\n", "cmd");
    await loadLanguage(state.language);
  });
  globalThis.addEventListener("beforeunload", () => saveAll());
  $("tab-terminal").addEventListener("click", () => showPanel("terminal"));
  $("tab-output").addEventListener("click", () => showPanel("output"));
  initTerminal();
  await initMonaco();
  const params = new URLSearchParams(location.search);
  const language = params.get("language") || localStorage.getItem(storageKey("language")) || "python";
  await loadLanguage(LAB.languages[language] ? language : "python");
}

main().catch((error) => {
  setStatus(`Something went wrong loading the lesson: ${error.message}`, "fail");
  console.error(error);
});
