// Read the learner's AWS profiles (names and regions only, never secrets).
"use strict";

const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");

function sections(text) {
  const found = new Map();
  let current = null;
  for (const raw of text.split(/\r?\n/)) {
    const line = raw.trim();
    const header = /^\[([^\]]+)\]$/.exec(line);
    if (header) {
      current = header[1].trim();
      if (!found.has(current)) found.set(current, {});
      continue;
    }
    const pair = /^([A-Za-z0-9_]+)\s*=\s*(.*)$/.exec(line);
    if (current && pair) {
      found.get(current)[pair[1].toLowerCase()] = pair[2].trim();
    }
  }
  return found;
}

function read(file) {
  try {
    return fs.readFileSync(file, "utf8");
  } catch {
    return "";
  }
}

// [{ name, region, sso }] from ~/.aws/config and ~/.aws/credentials.
function profiles(env = process.env, home = os.homedir()) {
  const configFile = env.AWS_CONFIG_FILE || path.join(home, ".aws", "config");
  const credentialsFile = env.AWS_SHARED_CREDENTIALS_FILE ||
    path.join(home, ".aws", "credentials");
  const result = new Map();
  for (const [section, values] of sections(read(configFile))) {
    let name = null;
    if (section === "default") name = "default";
    else if (section.startsWith("profile ")) name = section.slice(8).trim();
    if (!name) continue; // sso-session and services sections
    result.set(name, {
      name,
      region: values.region || null,
      sso: Boolean(values.sso_session || values.sso_start_url),
    });
  }
  for (const [section] of sections(read(credentialsFile))) {
    if (!result.has(section)) {
      result.set(section, { name: section, region: null, sso: false });
    }
  }
  return [...result.values()].sort((a, b) => a.name.localeCompare(b.name));
}

module.exports = { profiles, sections };
