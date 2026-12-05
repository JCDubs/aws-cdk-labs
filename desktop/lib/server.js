// Start and stop the lab server (the repo's Python app) behind the window.
"use strict";

const { spawn, execFile } = require("node:child_process");
const net = require("node:net");
const path = require("node:path");
const { which } = require("./tools");

// Resolve once something accepts connections on the port.
async function waitForPort(port, timeoutMs) {
  const deadline = Date.now() + timeoutMs;
  while (Date.now() < deadline) {
    const open = await new Promise((resolve) => {
      const socket = net.connect(port, "127.0.0.1");
      socket.once("connect", () => {
        socket.destroy();
        resolve(true);
      });
      socket.once("error", () => resolve(false));
    });
    if (open) return;
    await new Promise((r) => setTimeout(r, 150));
  }
  throw new Error(`The lab server didn't open port ${port}`);
}

function freePort() {
  return new Promise((resolve, reject) => {
    const server = net.createServer();
    server.unref();
    server.on("error", reject);
    server.listen(0, "127.0.0.1", () => {
      const { port } = server.address();
      server.close(() => resolve(port));
    });
  });
}

// The environment the server, and so the lab's terminal, runs with.
function serverEnv({ base, PATH, dataDir, settings }) {
  const env = {
    ...base,
    PATH,
    LABS_APP: "desktop",
    LABS_WORKSPACES: path.join(dataDir, "workspace"),
    UV_PROJECT_ENVIRONMENT: path.join(dataDir, "python-env"),
    UV_PYTHON_INSTALL_DIR: path.join(dataDir, "tools", "python"),
    PYTHONDONTWRITEBYTECODE: "1",
    CDK_DISABLE_CLI_TELEMETRY: "true",
  };
  // The app's settings decide the account; don't let a stray shell variable win.
  delete env.AWS_PROFILE;
  delete env.AWS_REGION;
  delete env.AWS_DEFAULT_REGION;
  if (settings.profile) env.AWS_PROFILE = settings.profile;
  if (settings.region) {
    env.AWS_REGION = settings.region;
    env.AWS_DEFAULT_REGION = settings.region;
  }
  return env;
}

// Install the server's Python packages (first run, or after an update).
function syncArgs(labsDir) {
  return ["sync", "--frozen", "--no-dev", "--project", labsDir];
}

function runArgs(labsDir, port) {
  return [
    "run",
    "--frozen",
    "--no-dev",
    "--no-sync",
    "--project",
    labsDir,
    "labs",
    "--no-browser",
    "--skip-aws-check",
    "--port",
    String(port),
  ];
}

// Resolves with { url, stop } once the server prints its login link.
async function start({ labsDir, env, onLog = () => {}, timeoutMs = 120000 }) {
  const uv = which("uv", env.PATH);
  if (!uv) {
    throw new Error("uv wasn't found. Open Settings and tools to install it.");
  }
  const port = await freePort();
  const child = spawn(uv, runArgs(labsDir, port), {
    env,
    cwd: labsDir,
    windowsHide: true,
    detached: process.platform !== "win32", // its own process group, so stop() gets every child
  });
  let stopped = false;
  const stop = () => {
    if (stopped || child.exitCode !== null) return;
    stopped = true;
    if (process.platform === "win32") {
      execFile("taskkill", ["/pid", String(child.pid), "/T", "/F"], () => {});
    } else {
      try {
        process.kill(-child.pid, "SIGTERM");
      } catch {
        child.kill("SIGTERM");
      }
    }
  };
  const url = await new Promise((resolve, reject) => {
    let output = "";
    const timer = setTimeout(() => {
      stop();
      reject(
        new Error(
          `The lab server didn't start within ${
            timeoutMs / 1000
          } seconds.\n${output}`,
        ),
      );
    }, timeoutMs);
    const read = (chunk) => {
      const text = chunk.toString();
      output = (output + text).slice(-8000);
      onLog(text);
      const match = /(http:\/\/127\.0\.0\.1:\d+\/\?token=[\w-]+)/.exec(output);
      if (match) {
        clearTimeout(timer);
        resolve(match[1]);
      }
    };
    child.stdout.on("data", read);
    child.stderr.on("data", read);
    child.on("error", (error) => {
      clearTimeout(timer);
      reject(error);
    });
    child.on("exit", (code) => {
      clearTimeout(timer);
      reject(new Error(`The lab server stopped (exit ${code}).\n${output}`));
    });
  });
  // The login link is printed just before the server starts listening.
  await waitForPort(port, 30000).catch((error) => {
    stop();
    throw error;
  });
  return { url, port, stop, child };
}

module.exports = { waitForPort, freePort, runArgs, serverEnv, start, syncArgs };
