// Copy the parts of the repo the desktop app runs into desktop/build/labs, which
// electron-builder ships as the app's resources. Tests, scripts and the dev-only
// Node packages stay behind.
import { cp, mkdir, rm } from "node:fs/promises";
import { existsSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const desktop = path.dirname(path.dirname(fileURLToPath(import.meta.url)));
const repo = path.dirname(desktop);
const out = path.join(desktop, "build", "labs");

const COPY = [
  "portal",
  "labkit",
  "lessons",
  "pyproject.toml",
  "uv.lock",
  "package.json",
  "README.md",
  "LICENSE",
];
// The lab page's editor and terminal. electron-builder drops folders called
// node_modules from resources, so they go in vendor/ (the server looks there first).
const VENDOR = [["monaco-editor", "min"], ["@xterm", "xterm"], [
  "@xterm",
  "addon-fit",
]];
const SKIP = new Set([
  "__pycache__",
  ".pytest_cache",
  ".ruff_cache",
  "node_modules",
  "cdk.out",
  ".DS_Store",
]);

await rm(out, { recursive: true, force: true });
await mkdir(out, { recursive: true });
const filter = (src) => !SKIP.has(path.basename(src));
for (const item of COPY) {
  await cp(path.join(repo, item), path.join(out, item), {
    recursive: true,
    filter,
  });
}
for (const parts of VENDOR) {
  const from = path.join(repo, "node_modules", ...parts);
  if (!existsSync(from)) {
    throw new Error(`${from} is missing: run npm ci in the repo root first`);
  }
  await cp(from, path.join(out, "vendor", ...parts), { recursive: true });
}
console.log(`Staged the lab into ${path.relative(repo, out)}`);
