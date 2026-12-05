// Lesson content from GitHub: the app downloads the latest lessons/ and labkit/
// from the repo's main branch, so lesson fixes arrive without reinstalling.
//
// Content lives in <dataDir>/content/<commit>/, and content/current.json names the
// one in use. A download only becomes current once it's complete and checked, so
// a failed or partial download never breaks the lab. With no network, the app
// uses the content it already has, or the copy it was installed with.
"use strict";

const fs = require("node:fs");
const fsp = require("node:fs/promises");
const os = require("node:os");
const path = require("node:path");

const PARTS = ["lessons", "labkit"];

function contentRoot(dataDir) {
  return path.join(dataDir, "content");
}

function readCurrent(dataDir) {
  try {
    const current = JSON.parse(fs.readFileSync(path.join(contentRoot(dataDir), "current.json"), "utf8"));
    const dir = path.join(contentRoot(dataDir), current.sha);
    return fs.existsSync(path.join(dir, "lessons")) ? { ...current, dir } : null;
  } catch {
    return null;
  }
}

async function withTimeout(promise, ms, what) {
  let timer;
  try {
    return await Promise.race([
      promise,
      new Promise((_, reject) => {
        timer = setTimeout(() => reject(new Error(`${what} took longer than ${ms / 1000} seconds`)), ms);
      }),
    ]);
  } finally {
    clearTimeout(timer);
  }
}

// The newest commit on the branch, as a 40-character SHA. This reads the refs
// list Git itself uses, not the REST API: the API allows 60 requests an hour per
// IP address, which a classroom or office behind one address would soon use up.
async function latestCommit(fetchFn, repo, branch) {
  const response = await fetchFn(`https://github.com/${repo}.git/info/refs?service=git-upload-pack`, {
    headers: { "User-Agent": "git/2.0 (aws-cdk-labs-desktop)" },
  });
  if (!response.ok) throw new Error(`GitHub answered ${response.status}`);
  const refs = await response.text();
  const escaped = branch.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const match = new RegExp(`([0-9a-f]{40}) refs/heads/${escaped}(?:\\0|\\n)`).exec(refs);
  if (!match) throw new Error(`GitHub has no branch called ${branch}`);
  return match[1];
}

// The downloaded content must suit this version of the app: the repo's
// desktop/package.json says which content format its lessons use.
function contentFormat(repoDir) {
  try {
    return JSON.parse(fs.readFileSync(path.join(repoDir, "desktop", "package.json"), "utf8")).labsContent.format;
  } catch {
    return null;
  }
}

function validate(dir) {
  const lessonsDir = path.join(dir, "lessons");
  const lessons = fs.readdirSync(lessonsDir).filter((name) =>
    fs.existsSync(path.join(lessonsDir, name, "lesson.json"))
  );
  if (!lessons.length) throw new Error("the download has no lessons");
  for (const name of lessons) JSON.parse(fs.readFileSync(path.join(lessonsDir, name, "lesson.json"), "utf8"));
  if (!fs.existsSync(path.join(dir, "labkit", "checks.py"))) throw new Error("the download has no labkit");
  return lessons.length;
}

// Remove downloaded versions other than the ones named.
async function prune(dataDir, keep) {
  const root = contentRoot(dataDir);
  for (const entry of await fsp.readdir(root, { withFileTypes: true })) {
    if (entry.isDirectory() && /^[0-9a-f]{40}$/.test(entry.name) && !keep.includes(entry.name)) {
      await fsp.rm(path.join(root, entry.name), { recursive: true, force: true });
    }
  }
}

// Check GitHub and download new content if there is any. Never throws: returns
// what happened, and the content folder to use (null means the installed copy).
async function update(
  { dataDir, repo, branch, format, fetchFn = globalThis.fetch, timeoutMs = 20000, log = () => {} },
) {
  const current = readCurrent(dataDir);
  try {
    const sha = await withTimeout(latestCommit(fetchFn, repo, branch), Math.min(timeoutMs, 8000), "Checking GitHub");
    if (current && current.sha === sha) return { status: "current", dir: current.dir, sha };

    const root = contentRoot(dataDir);
    await fsp.mkdir(root, { recursive: true });
    const temp = await fsp.mkdtemp(path.join(os.tmpdir(), "cdk-labs-content-"));
    try {
      const zip = path.join(temp, "repo.zip");
      const response = await withTimeout(
        fetchFn(`https://codeload.github.com/${repo}/zip/${sha}`, {
          headers: { "User-Agent": "aws-cdk-labs-desktop" },
        }),
        timeoutMs,
        "Downloading lessons",
      );
      if (!response.ok) throw new Error(`the download answered ${response.status}`);
      await fsp.writeFile(
        zip,
        Buffer.from(await withTimeout(response.arrayBuffer(), timeoutMs, "Downloading lessons")),
      );
      const unpacked = path.join(temp, "repo");
      await require("extract-zip")(zip, { dir: unpacked });
      const [top] = await fsp.readdir(unpacked);
      const repoDir = path.join(unpacked, top);

      const theirs = contentFormat(repoDir);
      if (theirs !== format) {
        log(
          `The lessons on GitHub (${repo}@${branch}) don't match this version of the app ` +
            `(content format ${theirs ?? "missing"}, app reads ${format}). Keeping the lessons you have.\n`,
        );
        return { status: "needs-new-app", dir: current ? current.dir : null, sha: current ? current.sha : null };
      }

      const staging = path.join(root, `.incoming-${sha}`);
      await fsp.rm(staging, { recursive: true, force: true });
      await fsp.mkdir(staging, { recursive: true });
      for (const part of PARTS) await fsp.cp(path.join(repoDir, part), path.join(staging, part), { recursive: true });
      const count = validate(staging);
      const dir = path.join(root, sha);
      await fsp.rm(dir, { recursive: true, force: true });
      await fsp.rename(staging, dir);
      await fsp.writeFile(
        path.join(root, "current.json"),
        JSON.stringify({ sha, repo, branch, downloadedAt: new Date().toISOString() }, null, 2),
      );
      // Keep the previous version too, in case the new one needs rolling back by hand.
      await prune(dataDir, [sha, ...(current ? [current.sha] : [])]).catch(() => {});
      log(`Downloaded the latest lessons (${count}) from ${repo}@${sha.slice(0, 7)}.\n`);
      return { status: "updated", dir, sha };
    } finally {
      await fsp.rm(temp, { recursive: true, force: true }).catch(() => {});
    }
  } catch (error) {
    log(`Couldn't check for new lessons (${error.message}). Using the lessons you have.\n`);
    return { status: "offline", dir: current ? current.dir : null, sha: current ? current.sha : null };
  }
}

module.exports = { readCurrent, update, latestCommit, validate };
