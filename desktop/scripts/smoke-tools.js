// CI smoke test: install every tool into a scratch folder, as the app does for a
// learner with nothing installed, then run each one from the app's PATH.
//   node scripts/smoke-tools.js
"use strict";

const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const tools = require("../lib/tools");

(async () => {
  const toolsDir = fs.mkdtempSync(path.join(os.tmpdir(), "cdk-labs-tools-"));
  const cdkVersion = require("../../package.json").dependencies["aws-cdk"];
  await tools.install(tools.TOOLS.map((t) => t.id), {
    toolsDir,
    cdkVersion,
    onStatus: (id, status) =>
      status.state !== "installing" &&
      console.log(`${id}: ${status.state} ${status.error || ""}`),
    log: () => {},
  });
  // Only the app's own folders, so nothing on the runner can stand in for them.
  const appOnly = tools.appBinDirs(toolsDir).join(path.delimiter) +
    path.delimiter +
    (process.platform === "win32"
      ? `${process.env.SystemRoot}\\System32`
      : "/usr/bin:/bin");
  const found = await tools.detect(toolsDir, appOnly);
  let failed = false;
  for (const tool of found) {
    const ok = tool.ready && tool.found.fromApp;
    failed ||= !ok;
    console.log(
      `${ok ? "ok  " : "FAIL"} ${tool.name}: ${
        tool.found ? `${tool.found.version} at ${tool.found.path}` : "not found"
      }`,
    );
  }
  process.exit(failed ? 1 : 0);
})().catch((error) => {
  console.error(error);
  process.exit(1);
});
