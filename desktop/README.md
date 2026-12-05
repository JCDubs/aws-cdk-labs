# AWS CDK Labs desktop app

The labs as an app for Windows, macOS and Linux, built with
[Electron](https://www.electronjs.org/). It doesn't reimplement the labs: it
runs the same Python server as `./start.sh` and shows it in a window of its own.

## What it does

1. **Setup screen** (first launch, and **Labs › Settings and tools**). It looks
   for uv, Python 3.12+, Node.js 22+, the AWS CDK CLI and the AWS CLI v2.
   Anything missing or too old is downloaded into the app's data folder, without
   admin rights:
   - uv from its GitHub releases; Python through `uv python install`;
   - Node.js, the newest LTS release, from nodejs.org;
   - the CDK CLI with npm, at the version pinned in the repo's `package.json`;
   - the AWS CLI from AWS: the Linux zip's installer, a per-user install of the
     macOS package, or an administrative (unpack-only) install of the Windows
     MSI.

   The learner also picks an AWS profile (read from `~/.aws/config`; only names
   and Regions, never keys) and a Region. Then `uv sync` installs the server's
   Python packages into the data folder.
2. **The lab window.** The app starts `uv run labs --no-browser` on a free port
   on 127.0.0.1 and opens its one-time login link. The app's tool folders come
   first on PATH, so the lab's terminal uses them too. Links to other sites open
   in the learner's browser; the window can't navigate anywhere else.

The app's data folder holds `tools/`, `python-env/` (the server's packages),
`workspace/` (the learner's projects) and `settings.json`. The installed app
itself is read-only: the lab's files are shipped as `resources/labs`, staged by
`scripts/stage.mjs`.

## Develop

From the repo root, after `npm ci`:

```bash
cd desktop
npm ci
npm start          # runs the app against the repo itself
npm test           # unit tests
node scripts/smoke-tools.js   # downloads and installs every tool into a scratch folder
```

Set `CDK_LABS_DATA_DIR` to use a scratch data folder instead of your real one.

## Build installers

```bash
npm run dist       # stages the lab, then builds for this OS
```

CI (`.github/workflows/desktop.yml`) runs the tests and the smoke test on
Windows, macOS (Apple silicon and Intel) and Linux, then builds a `.exe`
installer, `.dmg` and `.zip` files, an AppImage and a `.deb`. Pushing a tag such
as `v0.1.0` attaches them to a draft GitHub release.

## Not done yet

- **Code signing.** The installers are unsigned, so macOS Gatekeeper and Windows
  SmartScreen warn on first launch. Signing needs an Apple Developer ID
  certificate (and notarisation) and a Windows code-signing certificate, added
  to CI as secrets.
- **Automatic updates** and an app icon.
