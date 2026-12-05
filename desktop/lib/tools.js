// The tools a learner needs, how to find them and how to install the missing ones.
//
// Everything installs into the app's own tools folder: no admin rights, and
// nothing the learner already has is changed. Plain Node (no Electron), so it can
// be tested on its own.
"use strict";

const fs = require("node:fs");
const fsp = require("node:fs/promises");
const os = require("node:os");
const path = require("node:path");
const { execFile, spawn } = require("node:child_process");

const IS_WIN = process.platform === "win32";
const MIN = {
  node: [22, 0],
  python: [3, 12],
  aws: [2, 0],
  cdk: [2, 0],
  uv: [0, 0],
};
const PYTHON_VERSION = "3.13";

// Folders GUI apps often miss from PATH (Finder-launched apps get a bare PATH on macOS).
function extraSystemDirs(home = os.homedir()) {
  if (IS_WIN) return [];
  return [
    "/opt/homebrew/bin",
    "/usr/local/bin",
    path.join(home, ".local", "bin"),
    path.join(home, ".cargo", "bin"),
  ];
}

// Where each tool lives once the app has installed it.
function layout(toolsDir) {
  return {
    uv: path.join(toolsDir, "uv"),
    python: path.join(toolsDir, "python"),
    node: path.join(toolsDir, "node"),
    npm: path.join(toolsDir, "npm-global"),
    aws: path.join(toolsDir, "aws-cli"),
    bin: path.join(toolsDir, "bin"),
  };
}

// The app's tool folders, first on PATH, in the order they should win.
function appBinDirs(toolsDir) {
  const dirs = layout(toolsDir);
  return [
    dirs.bin,
    dirs.uv,
    IS_WIN ? dirs.npm : path.join(dirs.npm, "bin"),
    IS_WIN ? dirs.node : path.join(dirs.node, "bin"),
    IS_WIN
      ? path.join(dirs.aws, "Amazon", "AWSCLIV2")
      : path.join(dirs.aws, "bin"),
  ];
}

function toolPath(toolsDir, base = process.env.PATH || "") {
  return [
    ...appBinDirs(toolsDir),
    ...base.split(path.delimiter),
    ...extraSystemDirs(),
  ]
    .filter((dir, i, all) => dir && all.indexOf(dir) === i)
    .join(path.delimiter);
}

function parseVersion(text) {
  const match = /(\d+)\.(\d+)(?:\.(\d+))?/.exec(text || "");
  return match ? match.slice(1).map((n) => Number(n || 0)) : null;
}

function atLeast(version, min) {
  for (let i = 0; i < min.length; i++) {
    if ((version[i] || 0) !== min[i]) return (version[i] || 0) > min[i];
  }
  return true;
}

function run(command, args, { env, cwd, timeout = 20000 } = {}) {
  return new Promise((resolve) => {
    execFile(
      command,
      args,
      {
        env,
        cwd,
        timeout,
        windowsHide: true,
        shell: IS_WIN && /\.(cmd|bat)$/i.test(command),
      },
      (error, stdout, stderr) =>
        resolve({ ok: !error, out: `${stdout}${stderr}`.trim() }),
    );
  });
}

// Find a command on a PATH string, like `which`.
function which(name, pathString) {
  const exts = IS_WIN
    ? (process.env.PATHEXT || ".EXE;.CMD;.BAT").split(";")
    : [""];
  for (const dir of pathString.split(path.delimiter)) {
    if (!dir) continue;
    for (const ext of exts) {
      const candidate = path.join(dir, name + ext.toLowerCase());
      const upper = path.join(dir, name + ext);
      for (const file of [candidate, upper]) {
        try {
          if (fs.statSync(file).isFile()) return file;
        } catch {
          // not here
        }
      }
    }
  }
  return null;
}

const TOOLS = [
  {
    id: "uv",
    name: "uv",
    why: "Runs the lab and installs Python",
    commands: ["uv"],
    args: ["--version"],
  },
  {
    id: "python",
    name: "Python",
    why: "For Python lessons and the lab's checks",
    commands: IS_WIN ? ["python"] : ["python3"],
    args: ["--version"],
  },
  {
    id: "node",
    name: "Node.js",
    why: "Runs the CDK CLI and TypeScript lessons",
    commands: ["node"],
    args: ["--version"],
  },
  {
    id: "cdk",
    name: "AWS CDK CLI",
    why: "cdk init, synth, deploy",
    commands: ["cdk"],
    args: ["--version"],
  },
  {
    id: "aws",
    name: "AWS CLI",
    why: "Signs you in to AWS (aws sso login)",
    commands: ["aws"],
    args: ["--version"],
  },
];

// What's installed, where, and whether it's new enough.
async function detect(toolsDir, base = process.env.PATH) {
  const PATH = toolPath(toolsDir, base);
  const env = { ...process.env, PATH };
  const appDirs = appBinDirs(toolsDir);
  const results = [];
  for (const tool of TOOLS) {
    let found = null;
    for (const command of tool.commands) {
      const file = which(command, PATH);
      if (!file) continue;
      const { ok, out } = await run(file, tool.args, { env });
      const version = ok ? parseVersion(out) : null;
      if (!version) continue; // e.g. the Microsoft Store's python stub
      found = {
        path: file,
        version: version.join("."),
        fromApp: appDirs.some((dir) => file.startsWith(dir + path.sep)),
        ok: atLeast(version, MIN[tool.id]),
      };
      break;
    }
    results.push({
      id: tool.id,
      name: tool.name,
      why: tool.why,
      minimum: MIN[tool.id].join("."),
      found,
      ready: Boolean(found && found.ok),
    });
  }
  return results;
}

// Download URLs

function arch() {
  return process.arch === "arm64" ? "arm64" : "x64";
}

function uvAsset(platform = process.platform, cpu = arch()) {
  const machine = cpu === "arm64" ? "aarch64" : "x86_64";
  const triple = {
    darwin: `${machine}-apple-darwin`,
    linux: `${machine}-unknown-linux-gnu`,
    win32: `${machine}-pc-windows-msvc`,
  }[platform];
  const ext = platform === "win32" ? "zip" : "tar.gz";
  return `https://github.com/astral-sh/uv/releases/latest/download/uv-${triple}.${ext}`;
}

function nodeAsset(version, platform = process.platform, cpu = arch()) {
  const osName = { darwin: "darwin", linux: "linux", win32: "win" }[platform];
  const ext = platform === "win32" ? "zip" : "tar.gz";
  return `https://nodejs.org/dist/${version}/node-${version}-${osName}-${cpu}.${ext}`;
}

function awsAsset(platform = process.platform, cpu = arch()) {
  if (platform === "darwin") return "https://awscli.amazonaws.com/AWSCLIV2.pkg";
  if (platform === "win32") return "https://awscli.amazonaws.com/AWSCLIV2.msi";
  return `https://awscli.amazonaws.com/awscli-exe-linux-${
    cpu === "arm64" ? "aarch64" : "x86_64"
  }.zip`;
}

// The newest Node.js LTS release, from nodejs.org's index.
async function latestNodeLts(fetchFn) {
  const response = await fetchWithRetry(
    fetchFn,
    "https://nodejs.org/dist/index.json",
  );
  if (!response.ok) throw new Error(`nodejs.org answered ${response.status}`);
  const releases = await response.json();
  const lts = releases.find((r) =>
    r.lts && atLeast(parseVersion(r.version), MIN.node)
  );
  if (!lts) throw new Error("Couldn't find a Node.js LTS release");
  return lts.version;
}

// Installing

// Retry network errors a few times: home Wi-Fi and CI runners both drop requests.
async function fetchWithRetry(fetchFn, url, attempts = 4) {
  for (let attempt = 1;; attempt++) {
    try {
      const response = await fetchFn(url);
      if (!(response.status >= 500) || attempt === attempts) return response;
    } catch (error) {
      if (attempt === attempts) {
        throw new Error(
          `Couldn't download ${url}: ${error.cause?.message || error.message}`,
        );
      }
    }
    await new Promise((r) => setTimeout(r, 1000 * 2 ** attempt));
  }
}

async function download(fetchFn, url, dest, onProgress) {
  const response = await fetchWithRetry(fetchFn, url);
  if (!response.ok || !response.body) {
    throw new Error(`Download failed (${response.status}): ${url}`);
  }
  const total = Number(response.headers.get("content-length")) || 0;
  let received = 0;
  await fsp.mkdir(path.dirname(dest), { recursive: true });
  const file = fs.createWriteStream(dest);
  const reader = response.body.getReader();
  try {
    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      received += value.length;
      if (!file.write(value)) await new Promise((r) => file.once("drain", r));
      if (onProgress && total) onProgress(received / total);
    }
  } finally {
    await new Promise((resolve, reject) =>
      file.end((error) => (error ? reject(error) : resolve()))
    );
  }
  return dest;
}

function spawnChecked(command, args, { env, cwd, log } = {}) {
  return new Promise((resolve, reject) => {
    const child = spawn(command, args, {
      env,
      cwd,
      windowsHide: true,
      shell: IS_WIN && /\.(cmd|bat)$/i.test(command),
    });
    let tail = "";
    const collect = (chunk) => {
      const text = chunk.toString();
      tail = (tail + text).slice(-4000);
      if (log) log(text);
    };
    child.stdout.on("data", collect);
    child.stderr.on("data", collect);
    child.on("error", reject);
    child.on("close", (code) => {
      if (code === 0) resolve(tail);
      else {reject(
          new Error(
            `${path.basename(command)} ${
              args.join(" ")
            } failed (exit ${code}):\n${tail.trim()}`,
          ),
        );}
    });
  });
}

async function extract(archive, dest) {
  await fsp.rm(dest, { recursive: true, force: true });
  await fsp.mkdir(dest, { recursive: true });
  if (archive.endsWith(".zip")) {
    const extractZip = require("extract-zip");
    await extractZip(archive, { dir: path.resolve(dest) });
  } else {
    await spawnChecked("tar", ["-xzf", archive, "-C", dest]);
  }
}

// Move the single folder an archive unpacked into up to `dest` itself.
async function flatten(dest) {
  const entries = await fsp.readdir(dest, { withFileTypes: true });
  if (entries.length !== 1 || !entries[0].isDirectory()) return;
  const inner = path.join(dest, entries[0].name);
  for (const name of await fsp.readdir(inner)) {
    await fsp.rename(path.join(inner, name), path.join(dest, name));
  }
  await fsp.rmdir(inner);
}

async function link(target, linkPath) {
  await fsp.mkdir(path.dirname(linkPath), { recursive: true });
  await fsp.rm(linkPath, { force: true });
  await fsp.symlink(target, linkPath);
}

const INSTALLERS = {
  async uv({ toolsDir, fetchFn, temp, progress }) {
    const url = uvAsset();
    const archive = await download(
      fetchFn,
      url,
      path.join(temp, path.basename(url)),
      progress,
    );
    const dest = layout(toolsDir).uv;
    await extract(archive, dest);
    await flatten(dest);
    if (!IS_WIN) {
      for (const name of ["uv", "uvx"]) {
        await fsp.chmod(path.join(dest, name), 0o755).catch(() => {});
      }
    }
  },

  async python({ toolsDir, env, log }) {
    const dirs = layout(toolsDir);
    const uv = which("uv", env.PATH);
    const pyEnv = {
      ...env,
      UV_PYTHON_INSTALL_DIR: dirs.python,
      UV_PYTHON_PREFERENCE: "only-managed",
    };
    await spawnChecked(uv, ["python", "install", PYTHON_VERSION], {
      env: pyEnv,
      log,
    });
    const found = (await spawnChecked(uv, ["python", "find", PYTHON_VERSION], {
      env: pyEnv,
    })).trim().split(/\r?\n/)
      .pop();
    // Put `python3` and `python` on the app's PATH, pointing at uv's managed Python.
    if (IS_WIN) {
      const shim = path.join(dirs.bin, "python.cmd");
      await fsp.mkdir(dirs.bin, { recursive: true });
      await fsp.writeFile(shim, `@"${found}" %*\r\n`);
      await fsp.writeFile(
        path.join(dirs.bin, "python3.cmd"),
        `@"${found}" %*\r\n`,
      );
    } else {
      await link(found, path.join(dirs.bin, "python3"));
      await link(found, path.join(dirs.bin, "python"));
    }
  },

  async node({ toolsDir, fetchFn, temp, progress }) {
    const version = await latestNodeLts(fetchFn);
    const url = nodeAsset(version);
    const archive = await download(
      fetchFn,
      url,
      path.join(temp, path.basename(url)),
      progress,
    );
    const dest = layout(toolsDir).node;
    await extract(archive, dest);
    await flatten(dest);
  },

  async cdk({ toolsDir, env, log, cdkVersion }) {
    const npm = which("npm", env.PATH);
    if (!npm) throw new Error("npm wasn't found: install Node.js first");
    const prefix = layout(toolsDir).npm;
    await spawnChecked(npm, [
      "install",
      "--global",
      "--prefix",
      prefix,
      "--no-audit",
      "--no-fund",
      `aws-cdk@${cdkVersion}`,
    ], {
      env,
      log,
    });
  },

  async aws({ toolsDir, fetchFn, temp, progress, env, log }) {
    const url = awsAsset();
    const file = await download(
      fetchFn,
      url,
      path.join(temp, path.basename(url)),
      progress,
    );
    const dest = layout(toolsDir).aws;
    await fsp.rm(dest, { recursive: true, force: true });
    if (process.platform === "linux") {
      const unpacked = path.join(temp, "awscli");
      await extract(file, unpacked);
      await spawnChecked(
        path.join(unpacked, "aws", "install"),
        [
          "--install-dir",
          path.join(dest, "v2"),
          "--bin-dir",
          path.join(dest, "bin"),
          "--update",
        ],
        { env, log },
      );
    } else if (process.platform === "darwin") {
      // A per-user install into our folder, as AWS documents for non-admin users.
      const choices = path.join(temp, "aws-choices.xml");
      await fsp.writeFile(
        choices,
        `<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><array><dict>
<key>choiceAttribute</key><string>customLocation</string>
<key>attributeSetting</key><string>${dest}</string>
<key>choiceIdentifier</key><string>default</string>
</dict></array></plist>
`,
      );
      await fsp.mkdir(dest, { recursive: true });
      await spawnChecked(
        "/usr/sbin/installer",
        [
          "-pkg",
          file,
          "-target",
          "CurrentUserHomeDirectory",
          "-applyChoiceChangesXML",
          choices,
        ],
        { env, log },
      );
      await link(
        path.join(dest, "aws-cli", "aws"),
        path.join(dest, "bin", "aws"),
      );
      await link(
        path.join(dest, "aws-cli", "aws_completer"),
        path.join(dest, "bin", "aws_completer"),
      );
    } else {
      // An administrative install unpacks the MSI into a folder without admin rights.
      await fsp.mkdir(dest, { recursive: true });
      await spawnChecked("msiexec.exe", [
        "/a",
        file,
        "/qn",
        `TARGETDIR=${dest}`,
      ], { env, log });
    }
  },
};

// Install every tool in `ids` that isn't ready, in dependency order.
async function install(
  ids,
  {
    toolsDir,
    fetchFn = globalThis.fetch,
    cdkVersion,
    onStatus = () => {},
    log = () => {},
  },
) {
  const temp = await fsp.mkdtemp(path.join(os.tmpdir(), "cdk-labs-"));
  try {
    for (const tool of TOOLS) {
      if (!ids.includes(tool.id)) continue;
      onStatus(tool.id, { state: "installing", progress: 0 });
      const env = { ...process.env, PATH: toolPath(toolsDir) };
      try {
        await INSTALLERS[tool.id]({
          toolsDir,
          fetchFn,
          temp,
          env,
          cdkVersion,
          log: (text) => log(tool.id, text),
          progress: (fraction) =>
            onStatus(tool.id, { state: "installing", progress: fraction }),
        });
        onStatus(tool.id, { state: "installed" });
      } catch (error) {
        onStatus(tool.id, {
          state: "failed",
          error: String(error.message || error),
        });
        throw error;
      }
    }
  } finally {
    await fsp.rm(temp, { recursive: true, force: true }).catch(() => {});
  }
}

module.exports = {
  TOOLS,
  MIN,
  appBinDirs,
  atLeast,
  awsAsset,
  detect,
  install,
  latestNodeLts,
  layout,
  nodeAsset,
  parseVersion,
  spawnChecked,
  toolPath,
  uvAsset,
  which,
};
