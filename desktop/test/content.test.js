"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const zlib = require("node:zlib");
const content = require("../lib/content");

// A minimal zip writer (stored, no compression), enough to fake GitHub's download.
function makeZip(files) {
  const locals = [];
  const centrals = [];
  let offset = 0;
  for (const [name, text] of Object.entries(files)) {
    const data = Buffer.from(text);
    const nameBuf = Buffer.from(name);
    const crc = zlib.crc32(data);
    const local = Buffer.alloc(30);
    local.writeUInt32LE(0x04034b50, 0);
    local.writeUInt16LE(20, 4);
    local.writeUInt32LE(crc, 14);
    local.writeUInt32LE(data.length, 18);
    local.writeUInt32LE(data.length, 22);
    local.writeUInt16LE(nameBuf.length, 26);
    locals.push(local, nameBuf, data);
    const central = Buffer.alloc(46);
    central.writeUInt32LE(0x02014b50, 0);
    central.writeUInt16LE(20, 4);
    central.writeUInt16LE(20, 6);
    central.writeUInt32LE(crc, 16);
    central.writeUInt32LE(data.length, 20);
    central.writeUInt32LE(data.length, 24);
    central.writeUInt16LE(nameBuf.length, 28);
    central.writeUInt32LE(offset, 42);
    centrals.push(central, nameBuf);
    offset += 30 + nameBuf.length + data.length;
  }
  const centralSize = centrals.reduce((n, b) => n + b.length, 0);
  const end = Buffer.alloc(22);
  end.writeUInt32LE(0x06054b50, 0);
  end.writeUInt16LE(Object.keys(files).length, 8);
  end.writeUInt16LE(Object.keys(files).length, 10);
  end.writeUInt32LE(centralSize, 12);
  end.writeUInt32LE(offset, 16);
  return Buffer.concat([...locals, ...centrals, end]);
}

function repoZip(sha, format, lessonTitle = "Lesson zero") {
  const top = `aws-cdk-labs-${sha}/`;
  return makeZip({
    [`${top}desktop/package.json`]: JSON.stringify({ labsContent: { format } }),
    [`${top}lessons/00-first/lesson.json`]: JSON.stringify({ title: lessonTitle }),
    [`${top}lessons/00-first/README.md`]: "# Lesson\n",
    [`${top}labkit/checks.py`]: "# checks\n",
    [`${top}portal/server.py`]: "# not copied\n",
  });
}

function fakeGitHub(state) {
  return (url) => {
    state.calls.push(url);
    if (state.offline) return Promise.reject(new TypeError("fetch failed"));
    if (url.includes("/info/refs")) {
      const refs = `001e# service=git-upload-pack\n0000015b${"c".repeat(40)} HEAD\0multi_ack thin-pack\n` +
        `003f${"d".repeat(40)} refs/heads/feature\n003f${state.sha} refs/heads/main\n0000`;
      return Promise.resolve({ ok: true, status: 200, text: () => Promise.resolve(refs) });
    }
    const zip = repoZip(state.sha, state.format, state.title);
    return Promise.resolve({
      ok: true,
      status: 200,
      arrayBuffer: () => Promise.resolve(zip.buffer.slice(zip.byteOffset, zip.byteOffset + zip.length)),
    });
  };
}

const SHA1 = "a".repeat(40);
const SHA2 = "b".repeat(40);
const options = (dataDir, state) => ({
  dataDir,
  repo: "JCDubs/aws-cdk-labs",
  branch: "main",
  format: 1,
  fetchFn: fakeGitHub(state),
});

test("downloads new lessons, then skips the download when nothing changed", async () => {
  const dataDir = fs.mkdtempSync(path.join(os.tmpdir(), "labs-content-"));
  const state = { sha: SHA1, format: 1, calls: [] };
  const first = await content.update(options(dataDir, state));
  assert.equal(first.status, "updated");
  assert.ok(fs.existsSync(path.join(first.dir, "lessons", "00-first", "lesson.json")));
  assert.ok(fs.existsSync(path.join(first.dir, "labkit", "checks.py")));
  assert.ok(!fs.existsSync(path.join(first.dir, "portal")), "only lessons/ and labkit/ are taken");

  state.calls = [];
  const second = await content.update(options(dataDir, state));
  assert.equal(second.status, "current");
  assert.equal(state.calls.length, 1, "only the commit check, no download");
});

test("a new commit replaces the lessons and keeps one previous version", async () => {
  const dataDir = fs.mkdtempSync(path.join(os.tmpdir(), "labs-content-"));
  const state = { sha: SHA1, format: 1, calls: [] };
  await content.update(options(dataDir, state));
  state.sha = SHA2;
  state.title = "Lesson zero, fixed";
  const result = await content.update(options(dataDir, state));
  assert.equal(result.status, "updated");
  assert.equal(content.readCurrent(dataDir).sha, SHA2);
  const lesson = JSON.parse(fs.readFileSync(path.join(result.dir, "lessons", "00-first", "lesson.json"), "utf8"));
  assert.equal(lesson.title, "Lesson zero, fixed");
  assert.ok(fs.existsSync(path.join(dataDir, "content", SHA1)), "the previous version is kept");
});

test("offline: keeps the lessons already downloaded, or the installed ones", async () => {
  const dataDir = fs.mkdtempSync(path.join(os.tmpdir(), "labs-content-"));
  const state = { sha: SHA1, format: 1, calls: [], offline: true };
  const none = await content.update(options(dataDir, state));
  assert.deepEqual([none.status, none.dir], ["offline", null]);

  state.offline = false;
  const got = await content.update(options(dataDir, state));
  state.offline = true;
  const after = await content.update(options(dataDir, state));
  assert.deepEqual([after.status, after.dir], ["offline", got.dir]);
});

test("lessons for a newer app aren't used", async () => {
  const dataDir = fs.mkdtempSync(path.join(os.tmpdir(), "labs-content-"));
  const state = { sha: SHA1, format: 2, calls: [] };
  const result = await content.update(options(dataDir, state));
  assert.deepEqual([result.status, result.dir], ["needs-new-app", null]);
  assert.equal(content.readCurrent(dataDir), null);
});
