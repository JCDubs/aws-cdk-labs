// AWS CDK Labs desktop app: a setup screen that installs missing tools, then
// the lab server (the repo's Python app) in a window of its own.
"use strict";

const { app, BrowserWindow, Menu, dialog, ipcMain, net, session, shell } = require("electron");
const fs = require("node:fs");
const path = require("node:path");
const tools = require("./lib/tools");
const awsConfig = require("./lib/aws-config");
const server = require("./lib/server");
const content = require("./lib/content");
const PACKAGE = require("./package.json");

// In development the repo itself is the lab; in the installed app it's a copy
// in the app's resources (read-only).
const LABS_DIR = app.isPackaged ? path.join(process.resourcesPath, "labs") : path.resolve(__dirname, "..");
const DATA_DIR = process.env.CDK_LABS_DATA_DIR || app.getPath("userData");
const TOOLS_DIR = path.join(DATA_DIR, "tools");
const SETTINGS_FILE = path.join(DATA_DIR, "settings.json");

let setupWindow = null;
let labWindow = null;
let running = null; // { url, port, stop }
let lessons = null; // { status, dir, sha }: the lesson content in use
let logText = "";

function log(text) {
  logText = (logText + text).slice(-200000);
  if (setupWindow && !setupWindow.isDestroyed()) {
    setupWindow.webContents.send("labs:log", text);
  }
}

function readSettings() {
  try {
    return JSON.parse(fs.readFileSync(SETTINGS_FILE, "utf8"));
  } catch {
    return {};
  }
}

function writeSettings(settings) {
  fs.mkdirSync(DATA_DIR, { recursive: true });
  fs.writeFileSync(SETTINGS_FILE, JSON.stringify(settings, null, 2));
}

function cdkVersion() {
  const pkg = JSON.parse(
    fs.readFileSync(path.join(LABS_DIR, "package.json"), "utf8"),
  );
  return (pkg.dependencies && pkg.dependencies["aws-cdk"]) ||
    (pkg.devDependencies && pkg.devDependencies["aws-cdk"]) ||
    "latest";
}

// The lab's Python packages match the installed app's uv.lock. Keyed on the lock
// file, not the app version, so an update that doesn't change them skips setup.
function serverStamp() {
  const lock = fs.readFileSync(path.join(LABS_DIR, "uv.lock"));
  return require("node:crypto").createHash("sha256").update(lock).digest("hex");
}

function serverReady(settings) {
  return settings.serverFor === serverStamp() &&
    fs.existsSync(path.join(DATA_DIR, "python-env"));
}

function environment(settings) {
  const env = server.serverEnv({
    base: process.env,
    PATH: tools.toolPath(TOOLS_DIR),
    dataDir: DATA_DIR,
    settings,
  });
  if (lessons && lessons.dir) env.LABS_CONTENT_DIR = lessons.dir;
  return env;
}

// The installed app checks GitHub for new lesson content each time it starts. In
// development the repo's own lessons are used, unless CDK_LABS_UPDATE_LESSONS=1.
function lessonUpdatesOn(settings) {
  if (settings.updateLessons === false) return false;
  return app.isPackaged || process.env.CDK_LABS_UPDATE_LESSONS === "1";
}

async function refreshLessons(settings) {
  if (!lessonUpdatesOn(settings)) {
    lessons = { status: "off", dir: null, sha: null };
    return lessons;
  }
  const { repo, format } = PACKAGE.labsContent;
  // A branch override for trying out lesson changes before they reach main.
  const branch = process.env.CDK_LABS_CONTENT_BRANCH || PACKAGE.labsContent.branch;
  lessons = await content.update({
    dataDir: DATA_DIR,
    repo,
    branch,
    format,
    fetchFn: (url, init) => net.fetch(url, init),
    log,
  });
  return lessons;
}

async function checkForNewLessons() {
  const settings = readSettings();
  if (!lessonUpdatesOn(settings)) {
    dialog.showMessageBox({
      message: "Lesson updates are off",
      detail: "This copy uses the lessons it was installed with.",
    });
    return;
  }
  const before = lessons && lessons.sha;
  const result = await refreshLessons(settings);
  if (result.status === "updated" && result.sha !== before) {
    await launch();
    dialog.showMessageBox({
      message: "New lessons downloaded",
      detail: "The lab has reloaded with the latest lessons.",
    });
  } else if (result.status === "needs-new-app") {
    dialog.showMessageBox({
      message: "A newer version of the app is needed",
      detail: "The latest lessons need a newer AWS CDK Labs. Download it from the project's releases page.",
    });
  } else if (result.status === "offline") {
    dialog.showMessageBox({
      message: "Couldn't reach GitHub",
      detail: "You're using the lessons you already have.",
    });
  } else {
    dialog.showMessageBox({ message: "You have the latest lessons" });
  }
}

const SAFE_WEB_PREFERENCES = {
  contextIsolation: true,
  nodeIntegration: false,
  sandbox: true,
};

function guardWindow(win, allowedOrigin) {
  win.webContents.setWindowOpenHandler(({ url }) => {
    if (/^https?:\/\//.test(url) && !url.startsWith(allowedOrigin || "\0")) {
      shell.openExternal(url);
    }
    return { action: "deny" };
  });
  win.webContents.on("will-navigate", (event, url) => {
    if (allowedOrigin && url.startsWith(allowedOrigin)) return;
    event.preventDefault();
    if (/^https?:\/\//.test(url)) shell.openExternal(url);
  });
}

function openSetup() {
  if (setupWindow && !setupWindow.isDestroyed()) {
    setupWindow.focus();
    return;
  }
  setupWindow = new BrowserWindow({
    width: 760,
    height: 780,
    title: "AWS CDK Labs: Settings and tools",
    backgroundColor: "#f6f4ef",
    webPreferences: {
      ...SAFE_WEB_PREFERENCES,
      preload: path.join(__dirname, "preload.js"),
    },
  });
  guardWindow(setupWindow, null);
  setupWindow.loadFile(path.join(__dirname, "renderer", "setup.html"));
  setupWindow.on("closed", () => {
    setupWindow = null;
    if (!labWindow) app.quit();
  });
}

async function launch() {
  const settings = readSettings();
  if (running) running.stop();
  running = null;
  if (!lessons) await refreshLessons(settings);
  log("\nStarting the lab server...\n");
  running = await server.start({
    labsDir: LABS_DIR,
    env: environment(settings),
    onLog: log,
  });
  running.child.on("exit", () => {
    if (labWindow && !labWindow.isDestroyed() && !app.isQuitting) {
      dialog.showErrorBox("The lab server stopped", logText.slice(-3000));
    }
  });
  const origin = `http://127.0.0.1:${running.port}/`;
  if (!labWindow || labWindow.isDestroyed()) {
    labWindow = new BrowserWindow({
      width: 1440,
      height: 900,
      minWidth: 960,
      minHeight: 600,
      title: "AWS CDK Labs",
      backgroundColor: "#f6f4ef",
      webPreferences: SAFE_WEB_PREFERENCES,
    });
    labWindow.on("closed", () => {
      labWindow = null;
      if (!setupWindow) app.quit();
    });
  }
  guardWindow(labWindow, origin);
  await labWindow.loadURL(running.url);
}

// IPC from the setup screen

ipcMain.handle("labs:state", async () => {
  const settings = readSettings();
  return {
    platform: process.platform,
    version: app.getVersion(),
    tools: await tools.detect(TOOLS_DIR),
    serverReady: serverReady(settings),
    profiles: awsConfig.profiles(),
    settings: {
      profile: settings.profile || "",
      region: settings.region || "",
    },
    dataDir: DATA_DIR,
  };
});

ipcMain.handle("labs:setup", async (_event, choice) => {
  const send = (id, status) => setupWindow && setupWindow.webContents.send("labs:status", id, status);
  const settings = {
    ...readSettings(),
    profile: choice.profile || "",
    region: (choice.region || "").trim(),
  };
  writeSettings(settings);
  const missing = (await tools.detect(TOOLS_DIR)).filter((t) => !t.ready).map((
    t,
  ) => t.id);
  await tools.install(missing, {
    toolsDir: TOOLS_DIR,
    fetchFn: (url) => net.fetch(url),
    cdkVersion: cdkVersion(),
    onStatus: send,
    log: (_id, text) => log(text),
  });
  if (!serverReady(settings)) {
    send("server", { state: "installing" });
    try {
      const env = environment(settings);
      await tools.spawnChecked(
        tools.which("uv", env.PATH),
        server.syncArgs(LABS_DIR),
        { env, cwd: LABS_DIR, log },
      );
      settings.serverFor = serverStamp();
      writeSettings(settings);
      send("server", { state: "installed" });
    } catch (error) {
      send("server", {
        state: "failed",
        error: String(error.message || error),
      });
      throw error;
    }
  }
  settings.setupDone = true;
  writeSettings(settings);
  await launch();
  if (setupWindow) setupWindow.close();
  return true;
});

ipcMain.handle("labs:open-data", () => shell.openPath(DATA_DIR));

function buildMenu() {
  const isMac = process.platform === "darwin";
  const template = [
    ...(isMac ? [{ role: "appMenu" }] : []),
    {
      label: "Labs",
      submenu: [
        {
          label: "All lessons",
          accelerator: "CmdOrCtrl+Shift+H",
          click: () =>
            running && labWindow &&
            labWindow.loadURL(`http://127.0.0.1:${running.port}/`),
        },
        {
          label: "Settings and tools…",
          accelerator: "CmdOrCtrl+,",
          click: openSetup,
        },
        { label: "Check for new lessons", click: checkForNewLessons },
        { type: "separator" },
        {
          label: "Open your projects folder",
          click: () => shell.openPath(path.join(DATA_DIR, "workspace")),
        },
        {
          label: "Show the lab server's log",
          click: () =>
            dialog.showMessageBox({
              message: "Lab server log",
              detail: logText.slice(-6000) || "(empty)",
            }),
        },
        ...(isMac ? [] : [{ type: "separator" }, { role: "quit" }]),
      ],
    },
    { role: "editMenu" },
    { role: "viewMenu" },
    { role: "windowMenu" },
  ];
  Menu.setApplicationMenu(Menu.buildFromTemplate(template));
}

if (!app.requestSingleInstanceLock()) {
  app.quit();
} else {
  app.on("second-instance", () => {
    const win = labWindow || setupWindow;
    if (win) {
      if (win.isMinimized()) win.restore();
      win.focus();
    }
  });

  app.whenReady().then(async () => {
    // The lab never needs the camera, location or notifications.
    session.defaultSession.setPermissionRequestHandler((
      _wc,
      _permission,
      callback,
    ) => callback(false));
    buildMenu();
    const settings = readSettings();
    const allReady = (await tools.detect(TOOLS_DIR)).every((t) => t.ready);
    if (settings.setupDone && allReady && serverReady(settings)) {
      try {
        await launch();
        return;
      } catch (error) {
        log(`\n${error.message}\n`);
      }
    }
    openSetup();
  });

  app.on("before-quit", () => {
    app.isQuitting = true;
    if (running) running.stop();
  });
  app.on("window-all-closed", () => app.quit());
}
