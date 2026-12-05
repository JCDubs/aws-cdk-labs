"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const tools = require("../lib/tools");
const { profiles } = require("../lib/aws-config");
const { serverEnv, runArgs } = require("../lib/server");

test("versions parse and compare", () => {
  assert.deepEqual(tools.parseVersion("v24.11.1"), [24, 11, 1]);
  assert.deepEqual(tools.parseVersion("aws-cli/2.31.0 Python/3.13.7 Linux"), [
    2,
    31,
    0,
  ]);
  assert.deepEqual(tools.parseVersion("Python 3.12"), [3, 12, 0]);
  assert.equal(
    tools.parseVersion("Python was not found; run without arguments"),
    null,
  );
  assert.ok(tools.atLeast([22, 1, 0], [22, 0]));
  assert.ok(!tools.atLeast([20, 9, 0], [22, 0]));
  assert.ok(tools.atLeast([3, 13], [3, 12]));
  assert.ok(!tools.atLeast([3, 11, 9], [3, 12]));
});

test("download URLs for each platform", () => {
  assert.equal(
    tools.uvAsset("darwin", "arm64"),
    "https://github.com/astral-sh/uv/releases/latest/download/uv-aarch64-apple-darwin.tar.gz",
  );
  assert.match(
    tools.uvAsset("win32", "x64"),
    /uv-x86_64-pc-windows-msvc\.zip$/,
  );
  assert.equal(
    tools.nodeAsset("v24.1.0", "win32", "x64"),
    "https://nodejs.org/dist/v24.1.0/node-v24.1.0-win-x64.zip",
  );
  assert.match(
    tools.nodeAsset("v24.1.0", "linux", "arm64"),
    /node-v24\.1\.0-linux-arm64\.tar\.gz$/,
  );
  assert.equal(
    tools.awsAsset("darwin"),
    "https://awscli.amazonaws.com/AWSCLIV2.pkg",
  );
  assert.equal(
    tools.awsAsset("win32"),
    "https://awscli.amazonaws.com/AWSCLIV2.msi",
  );
  assert.match(
    tools.awsAsset("linux", "arm64"),
    /awscli-exe-linux-aarch64\.zip$/,
  );
});

test("the newest LTS is picked from nodejs.org's index", async () => {
  const index = [
    { version: "v25.2.0", lts: false },
    { version: "v24.11.1", lts: "Krypton" },
    { version: "v22.20.0", lts: "Jod" },
  ];
  const fetchFn = () =>
    Promise.resolve({ ok: true, json: () => Promise.resolve(index) });
  assert.equal(await tools.latestNodeLts(fetchFn), "v24.11.1");
});

test("downloads retry after a network error", async () => {
  let calls = 0;
  const index = [{ version: "v24.11.1", lts: "Krypton" }];
  const fetchFn = () => {
    calls++;
    if (calls === 1) return Promise.reject(new TypeError("fetch failed"));
    return Promise.resolve({
      ok: true,
      status: 200,
      json: () => Promise.resolve(index),
    });
  };
  assert.equal(await tools.latestNodeLts(fetchFn), "v24.11.1");
  assert.equal(calls, 2);
});

test("the app's tool folders come first on PATH, without duplicates", () => {
  const toolsDir = path.join(os.tmpdir(), "labs-tools");
  const parts = tools.toolPath(
    toolsDir,
    ["/usr/bin", "/usr/bin"].join(path.delimiter),
  ).split(path.delimiter);
  assert.equal(parts[0], path.join(toolsDir, "bin"));
  assert.equal(parts.filter((p) => p === "/usr/bin").length, 1);
});

test("detect reports missing tools on an empty PATH", async () => {
  const empty = fs.mkdtempSync(path.join(os.tmpdir(), "labs-empty-"));
  const found = await tools.detect(path.join(empty, "tools"), empty);
  assert.deepEqual(found.map((t) => t.id), [
    "uv",
    "python",
    "node",
    "cdk",
    "aws",
  ]);
  assert.ok(found.find((t) => t.id === "node")); // node may exist in an extra system dir
});

test("AWS profiles: names, regions and SSO, never secrets", () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "labs-aws-"));
  fs.writeFileSync(
    path.join(dir, "config"),
    "[default]\nregion = eu-west-2\n\n[profile sandbox]\nsso_session = mine\nregion=eu-west-1\n\n[sso-session mine]\nsso_start_url = https://example.awsapps.com/start\n",
  );
  fs.writeFileSync(
    path.join(dir, "credentials"),
    "[old-keys]\naws_access_key_id = AKIAEXAMPLE\n",
  );
  const env = {
    AWS_CONFIG_FILE: path.join(dir, "config"),
    AWS_SHARED_CREDENTIALS_FILE: path.join(dir, "credentials"),
  };
  const found = profiles(env, dir);
  assert.deepEqual(found, [
    { name: "default", region: "eu-west-2", sso: false },
    { name: "old-keys", region: null, sso: false },
    { name: "sandbox", region: "eu-west-1", sso: true },
  ]);
  assert.ok(!JSON.stringify(found).includes("AKIA"));
});

test("the server's environment follows the app's settings", () => {
  const env = serverEnv({
    base: { AWS_PROFILE: "stray", AWS_REGION: "us-east-1", HOME: "/home/x" },
    PATH: "/tools/bin",
    dataDir: "/data",
    settings: { profile: "sandbox", region: "" },
  });
  assert.equal(env.AWS_PROFILE, "sandbox");
  assert.equal(env.AWS_REGION, undefined);
  assert.equal(env.LABS_APP, "desktop");
  assert.equal(env.LABS_WORKSPACES, path.join("/data", "workspace"));
  assert.ok(runArgs("/labs", 9000).includes("--no-browser"));
});
