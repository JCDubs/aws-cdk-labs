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

3. **Lesson updates.** Each time it starts, the installed app checks the repo's
   `main` branch for a new commit. It reads Git's refs list, so GitHub's API rate
   limit doesn't apply. If there is one, it downloads that commit's `lessons/`
   and `labkit/` into `content/<commit>/` and the server uses them, so lesson
   fixes arrive without a reinstall. **Labs › Check for new lessons** does the
   same on demand and reloads the lab.
   - A download is only used once it's complete and its lessons parse; the
     previous version is kept.
   - With no network, the app uses the lessons it last downloaded, or the ones
     it was installed with.
   - `labsContent.format` in `desktop/package.json` says which lesson format
     the app reads. Lessons on GitHub with a different format are skipped until
     the learner installs a newer app, so bump it whenever lessons start needing
     a newer server or app.
   - In development (`npm start`) the repo's own lessons are used. Set
     `CDK_LABS_UPDATE_LESSONS=1` to try updates, and `CDK_LABS_CONTENT_BRANCH`
     to download another branch. Learners can turn updates off with
     `"updateLessons": false` in `settings.json`.

The app's data folder holds `tools/`, `content/` (downloaded lessons),
`python-env/` (the server's packages), `workspace/` (the learner's projects)
and `settings.json`. The installed app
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
installer, `.dmg` and `.zip` files, an AppImage and a `.deb`. Every merge to `main`
also publishes a GitHub release with them, versioned
`<major>.<minor>.<commits on main>` (major and minor come from
`desktop/package.json`; bump them there for a bigger release).

## Not done yet

- **Code signing.** The installers are unsigned, so macOS Gatekeeper and Windows
  SmartScreen warn on first launch. Signing needs an Apple Developer ID
  certificate (and notarisation) and a Windows code-signing certificate, added
  to CI as secrets.
- **Automatic updates of the app itself** (lessons already update) and an app
  icon.
