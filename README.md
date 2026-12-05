# AWS CDK Labs

AWS publishes excellent hands-on labs and workshops, but most of them are console click-throughs. This repo redoes them as code. Each lesson reaches the same result as an AWS lab using the **AWS CDK**, with the habits you'd want in a real project: tests, cdk-nag guardrails, an automated **lab check** that proves the result, and a CI pipeline that deploys without stored keys.

Every lesson is a hands-on lab in **Python** or **TypeScript**: you pick the language. Run the labs as a **desktop app** for Windows, macOS or Linux, or from a clone of this repo with one command. Each lab page has its tasks along the top, the lesson on the left, and your project on the right: a file explorer, a code editor and a terminal. You write the code, press **Check**, and each task gets a green tick when it's done.

![The lessons home page](docs/images/home.png)

## The desktop app

The easiest way in. Download the installer for your computer from the [latest release](https://github.com/JCDubs/aws-cdk-labs/releases) and open it.

On first launch, the app looks for the tools the labs use: Node.js, the AWS CDK CLI, Python, uv and the AWS CLI. Anything missing or too old is downloaded into the app's own folder, so you don't need admin rights and nothing else on your computer changes. Then choose your AWS profile and Region, and the labs open. Change them later in **Labs › Settings and tools**. Each time it starts, the app downloads any new or fixed lessons from this repo, so you only reinstall for a new version of the app itself.

The installers aren't code-signed yet, so your computer warns you the first time:

- **macOS:** open the app once and dismiss the warning, then go to **System Settings › Privacy & Security** and click **Open Anyway**. If macOS says the app is damaged, run `xattr -dr com.apple.quarantine "/Applications/AWS CDK Labs.app"` in Terminal, then open it again.
- **Windows:** on the SmartScreen warning, choose **More info**, then **Run anyway**.

Your projects are kept in the app's data folder (**Labs › Open your projects folder**). To build the app yourself, see [desktop/README.md](desktop/README.md).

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
- **Write the code** in the editor on the right, opening files from the explorer beside it. It's a real CDK project on your disk, in `workspace/<lesson>/<language>/` (git ignores it), and it saves as you type.
- **A terminal** sits under the editor: a real shell in your project folder, with the CDK CLI, Node.js and Python ready. You type every command yourself (`cdk synth`, your tests, `cdk deploy`, `cdk destroy`) and answer its prompts, as you would on a real project.
- **Check** runs that task's check. Code tasks check the CloudFormation your app synthesises (and your tests); AWS tasks check what's deployed, and the lab check calls it. Pass, and the task gets a green tick.
- **Stuck?** Each code task has a **Show solution** button. **Start again** empties your lesson folder so you can begin again.

Your progress is saved, so you can stop the server and carry on later.

## AWS credentials

The lessons never ask for access keys, and you should never paste keys into your code. The CDK CLI and the checks use the AWS SDKs' default credential chain, so it picks up whatever the server was started with.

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

More are on the way. Each one follows the [lesson standard](docs/lesson-standard.md).

## Contributing

Issues and pull requests are welcome. New lessons must follow [docs/lesson-standard.md](docs/lesson-standard.md); `uv run python scripts/check_lessons.py` checks the structure.

## Licence

[MIT](LICENSE). This project isn't affiliated with or endorsed by Amazon Web Services. AWS lab and workshop content belongs to AWS; lessons link to it rather than copy it.
