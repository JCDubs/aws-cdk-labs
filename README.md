# AWS CDK Labs

AWS publishes excellent hands-on labs and workshops, but most of them are console click-throughs. This repo redoes them as code. Each lesson reaches the same result as an AWS lab using the **AWS CDK**, with the habits you'd want in a real project: tests, cdk-nag guardrails, an automated **lab check** that proves the result, and a CI pipeline that deploys without stored keys.

Every lesson is a hands-on lab in **Python** or **TypeScript**: you pick the language. Run the labs as a **desktop app** for Windows, macOS or Linux, or from a clone of this repo with one command. Each lab page has its tasks along the top, the lesson on the left, and your project on the right: a file explorer, a code editor and a terminal. You write the code, press **Check**, and each task gets a green tick when it's done.

![The lessons home page](docs/images/home.png)

## The desktop app

The desktop app is the easiest way to do the labs. It runs on Windows, macOS and Linux and sets itself up: you don't install Node.js, Python or the CDK yourself.

### How it works

1. **First launch: setup.** The app looks for the tools the labs use: uv, Python 3.12 or later, Node.js 22 or later, the AWS CDK CLI and the AWS CLI v2. Anything missing or too old is downloaded into the app's own data folder. You don't need admin rights, and the tools you already have aren't changed.
2. **Choose your AWS account.** Pick an AWS profile (the app reads the names from `~/.aws/config`; it never reads or asks for access keys) and a Region. You can skip this at first: lesson 0 shows you how to create a profile with `aws configure sso` in the lab's terminal.
3. **The labs open in the app's window.** The home page lists the lessons. Each lab page has its tasks along the top, the lesson on the left, and your project on the right: a file explorer, a code editor and a terminal. The terminal uses the app's tools, so `cdk`, `aws`, `node` and `python3` just work there.
4. **Lessons update themselves.** Each time the app starts, it downloads any new or fixed lessons from this repo, so you only reinstall for a new version of the app itself. Offline, it uses the lessons it already has. **Labs › Check for new lessons** checks straight away.

The **Labs** menu also has **Settings and tools** (change your profile or Region, or install any tool that has gone missing), **Open your projects folder** and **Show the lab server's log**.

![The setup screen: the tools the app found or will download, and your AWS profile](docs/images/desktop-setup.png)

### Install the latest version

Go to the [latest release](https://github.com/JCDubs/aws-cdk-labs/releases/latest) and download the file for your computer:

| Computer | Download | Then |
| --- | --- | --- |
| Mac with Apple silicon (M1 or later) | the file ending `-mac-arm64.dmg` | Open it and drag **AWS CDK Labs** into **Applications** |
| Mac with an Intel processor | the file ending `-mac-x64.dmg` | Open it and drag **AWS CDK Labs** into **Applications** |
| Windows 10 or 11 (64-bit) | the file ending `-win-x64.exe` | Run it and follow the steps. It installs for your user by default, so it doesn't need admin rights |
| Ubuntu or Debian | the file ending `.deb` | `sudo apt install ./aws-cdk-labs-*.deb` |
| Other Linux | the file ending `.AppImage` | `chmod +x aws-cdk-labs-*.AppImage`, then run it |

Not sure which Mac you have? Open the Apple menu and choose **About This Mac**: it says **Chip: Apple M…** or **Processor: Intel…**.

The first launch downloads a few hundred megabytes of tools and takes a few minutes. Later launches start in seconds.

A new release is published every time a change is merged into `main`, so the latest release is always the newest app.

**Development builds.** Pull requests build installers too. If you're signed in to GitHub, open a successful run of the [desktop workflow](https://github.com/JCDubs/aws-cdk-labs/actions/workflows/desktop.yml?query=is%3Asuccess) and download from **Artifacts** at the bottom: `installer-macos-latest` (Apple silicon), `installer-macos-15-intel`, `installer-windows-latest` or `installer-ubuntu-latest`. Each is a zip with the installers inside.

### Opening the app for the first time

The installers aren't code-signed yet (signing needs a paid Apple developer account and a Windows code-signing certificate). Your computer warns you about apps it can't verify, so the first launch needs one extra step.

**macOS**

1. Open **AWS CDK Labs** from **Applications**. macOS says it can't check the app; click **Done** (or **Cancel**).
2. Open **System Settings › Privacy & Security**, scroll down to **Security** and click **Open Anyway** next to AWS CDK Labs. Confirm with your password or Touch ID.

If macOS says **"AWS CDK Labs" is damaged and can't be opened**, the app isn't damaged: that's how macOS describes a downloaded app it can't verify. Click **Cancel** (not **Move to Bin**), then run this once in **Terminal** and open the app again:

```bash
xattr -dr com.apple.quarantine "/Applications/AWS CDK Labs.app"
```

It removes the "downloaded from the internet" flag from the app, so macOS stops blocking it.

**Windows**

If **Windows protected your PC** appears, click **More info**, then **Run anyway**. Some antivirus tools scan the app on its first run, which can make the first launch slow.

**Linux**

- The `.deb` is the simplest on Ubuntu and Debian: `apt` sets up everything the app needs.
- The AppImage needs FUSE 2. If it won't start, install it (`sudo apt install libfuse2t64` on Ubuntu 24.04, `libfuse2` on older releases) or use the `.deb`.

### Updating

- **Lessons** update by themselves when the app starts.
- **The app itself:** download the latest version as above and install it over the old one. On a Mac, quit the app first, then drag the new one into **Applications** and choose **Replace**; you may need the first-launch steps again.

Your projects, progress, settings and downloaded tools are kept, so you carry on where you left off.

### Where your files are

The app keeps everything in its data folder:

| System | Data folder |
| --- | --- |
| macOS | `~/Library/Application Support/AWS CDK Labs` |
| Windows | `%APPDATA%\AWS CDK Labs` |
| Linux | `~/.config/AWS CDK Labs` |

Inside it: `workspace/` (your projects, one folder per lesson and language), `tools/` (the tools the app downloaded), `content/` (downloaded lessons), `python-env/` and `settings.json`.

To uninstall, delete the app (drag it to the Bin on a Mac; **Settings › Apps** on Windows; `sudo apt remove aws-cdk-labs-desktop` for the `.deb`), then delete the data folder.

### Building the app yourself

See [desktop/README.md](desktop/README.md): how the app works inside, how to run it from a clone, and how CI builds the installers.

## Run it from the repo

### Before you start

You need:

- **Node.js 22 or later** ([nodejs.org](https://nodejs.org/)). The CDK runs on Node, whichever language you write in.
- **uv** ([install guide](https://docs.astral.sh/uv/getting-started/installation/)). It installs the right Python for you.
- **The AWS CLI v2** ([install guide](https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html)), to sign in.
- **An AWS account you can experiment in.** A sandbox account in an AWS Organization is ideal. Don't use production.

You don't need to install Python or the CDK CLI yourself. The start script installs pinned versions inside the repo.

### Quick start

```bash
git clone https://github.com/JCDubs/aws-cdk-labs.git
cd aws-cdk-labs
aws sso login --profile my-sandbox
./start.sh --profile my-sandbox --region eu-west-2
```

On Windows, use `.\start.ps1` with the same flags, or run `./start.sh` in WSL.

The first run installs dependencies (a minute or two). Then your browser opens the home page. Choose a lesson, pick **Python** or **TypeScript** at the top of the lab page, read the overview and press **Start**. Press Ctrl+C in the terminal to stop.

![The lab page: tasks along the top, instructions on the left, and the explorer, editor and terminal on the right](docs/images/lab.png)

## How a lab works

- **Tasks** run along the top, with a green tick on each one you've finished. The lesson opens on an overview; press **Start** for the first task.
- **The left pane** shows the current task's instructions: what to build and why.
- **Write the code** in the editor on the right, opening files from the explorer beside it. It's a real CDK project on your disk (in the desktop app's data folder, or in `workspace/<lesson>/<language>/` when you run from the repo, where git ignores it), and it saves as you type.
- **A terminal** sits under the editor: a real shell in your project folder, with the CDK CLI, Node.js and Python ready. You type every command yourself (`cdk synth`, your tests, `cdk deploy`, `cdk destroy`) and answer its prompts, as you would on a real project.
- **Check** runs that task's check. Code tasks check the CloudFormation your app synthesises (and your tests); AWS tasks check what's deployed, and the lab check calls it. Pass, and the task gets a green tick.
- **Stuck?** Each code task has a **Show solution** button. **Start again** empties your lesson folder so you can begin again.

Your progress is saved, so you can close the app (or stop the server) and carry on later.

## AWS credentials

The lessons never ask for access keys, and you should never paste keys into your code. The CDK CLI and the checks use the AWS SDKs' default credential chain, so they pick up the profile the lab was started with.

**In the desktop app**, choose the profile and Region in **Labs › Settings and tools**. When your SSO session expires, run `aws sso login --profile <name>` in the lab's terminal; there's no need to restart the app.

**From the repo**, pass them to the start script, as below.

**Recommended: IAM Identity Center (SSO) profiles.** Short-lived credentials, nothing secret on disk.

```bash
aws configure sso                      # once: creates the profile
aws sso login --profile my-sandbox     # each day, or when the session expires
./start.sh --profile my-sandbox --region eu-west-2
```

If your session expires while you're working, run `aws sso login` again in another terminal. There's no need to restart the server.

**To avoid typing the flags**, copy `.env.example` to `.env` (git ignores it) and set `AWS_PROFILE` and `AWS_REGION`. The start script refuses to run if `.env` contains access keys.

**Also supported:** tools that put short-lived credentials in your environment, such as [aws-vault](https://github.com/99designs/aws-vault) or [Granted](https://docs.commonfate.io/granted/introduction), or `eval "$(aws configure export-credentials --profile my-sandbox --format env)"`. Run them before `./start.sh`.

**In CI**, GitHub Actions gets temporary credentials through OpenID Connect. Lesson 0 creates the deploy role.

The start script and the home page tell you which credentials are in use and warn about risky set-ups, such as long-term IAM user keys (`AKIA...`) or the root user.

## How the repo is organised

```text
lessons/
  00-console-to-code/
    README.md          # what the lesson covers, how it's laid out, cost, clean-up
    lesson.json        # title, track, source labs; "projectFolder": the folder `cdk init` runs in
    tasks/
      03-define-the-function/
        task.json        # title, kind (code / aws), the files to edit, the commands to type
        instructions.md  # what to write and why; ::: python / ::: typescript blocks
        check.py         # what Check runs
        solution/        # the finished files, per language
labkit/checks.py       # helpers for checks: synthesise, read templates, call AWS
portal/                # the local web app (Starlette) and the launcher
desktop/               # the desktop app (Electron): tool setup, then the same web app in a window
scripts/               # run every lesson's checks, check lesson structure, scaffold a lesson
docs/lesson-standard.md
start.sh / start.ps1
```

### Why it's built this way

- **You write real code and type real commands.** The editor ([Monaco](https://microsoft.github.io/monaco-editor/), the editor from VS Code) edits files on your disk, and the terminal ([xterm.js](https://xtermjs.org/)) is a real shell on your machine, so nothing is hidden behind a button. You can also open the workspace in your own editor.
- **Checks are language-neutral.** They look at what your app synthesises and what's deployed, not at how you wrote it, so one check works for Python and TypeScript, and any correct answer passes.
- **Every project starts with `cdk init`.** Each lesson begins with an empty folder and the learner creates the project the way AWS's own tutorials do: Python with a virtual environment and pytest, TypeScript with npm and Jest. Nothing about the project is special to this repo.
- **The server is local only.** It listens on 127.0.0.1, and the link the start script prints sets a session cookie, so other websites and other people on your network can't use it.

### Checks in CI

- `ci` workflow, on every pull request: lints, runs the unit tests and runs every lesson's checks against its own solutions, offline. Each code check must fail before its solution and pass with it. The runner types each task's commands, `cdk init` included. Checks stop before their first AWS call.
- `lab-check` workflow, on demand: runs each lesson fully (deploy, lab check, destroy) through OIDC, skipping tasks marked `localOnly`. It runs only where the `aws-sandbox` environment has an `AWS_DEPLOY_ROLE_ARN` variable.

Run them yourself:

```bash
uv run python scripts/run_lessons.py                                   # offline, every lesson
uv run python scripts/run_lessons.py --mode full --lesson 00-console-to-code
```

## Lessons

| # | Lesson | Track | Level |
| --- | --- | --- | --- |
| 0 | [From Console to Code: Your First CDK App and Pipeline](lessons/00-console-to-code/README.md) | Foundations | Beginner |
| 1 | [Wild Rydes, Rebuilt in CDK: A Serverless Web App](lessons/01-wild-rydes/README.md) | Serverless | Beginner |
| 2 | [Your First Serverless API Without SAM: Lambda, API Gateway and DynamoDB](lessons/02-serverless-api-without-sam/README.md) | Serverless | Beginner |
| 3 | [Serverless Patterns in CDK: Asynchronous APIs with SQS and EventBridge](lessons/03-serverless-patterns/README.md) | Serverless | Intermediate |
| 4 | [Step Functions Workshop, Code First](lessons/04-step-functions-workshop/README.md) | Serverless | Intermediate |

More are on the way. Each one follows the [lesson standard](docs/lesson-standard.md).

## Contributing

Issues and pull requests are welcome. New lessons must follow [docs/lesson-standard.md](docs/lesson-standard.md); `uv run python scripts/check_lessons.py` checks the structure.

## Licence

[MIT](LICENSE). This project isn't affiliated with or endorsed by Amazon Web Services. AWS lab and workshop content belongs to AWS; lessons link to it rather than copy it.
