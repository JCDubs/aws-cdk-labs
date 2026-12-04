# AWS CDK Labs

AWS publishes excellent hands-on labs and workshops, but most of them are console click-throughs. This repo redoes them as code. Each lesson reaches the same result as an AWS lab using the **AWS CDK**, with the habits you'd want in a real project: tests, cdk-nag guardrails, an automated **lab check** that proves the result, and a CI pipeline that deploys without stored keys.

Every lesson is a Jupyter notebook in **Python** and in **TypeScript**, so you learn in the language you'll use. A single command opens a local web page that lists the lessons and lets you pick a language.

![The lessons home page](docs/images/home.png)

## Before you start

You need:

- **Node.js 22 or later** ([nodejs.org](https://nodejs.org/)). The CDK runs on Node, whichever language you write in.
- **uv** ([install guide](https://docs.astral.sh/uv/getting-started/installation/)). It installs the right Python and JupyterLab for you.
- **The AWS CLI v2** ([install guide](https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html)), to sign in.
- **An AWS account you can experiment in.** A sandbox account in an AWS Organization is ideal. Don't use production.

You don't need to install Python, Deno, JupyterLab or the CDK CLI yourself. The start script installs pinned versions inside the repo.

## Quick start

```bash
git clone https://github.com/JCDubs/aws-cdk-labs.git
cd aws-cdk-labs
aws sso login --profile my-sandbox
./start.sh --profile my-sandbox --region eu-west-2
```

On Windows, use `.\start.ps1` with the same flags, or run `./start.sh` in WSL.

The first run installs dependencies (a minute or two). Then your browser opens the home page. Choose a lesson, then **Python** or **TypeScript**, and the notebook opens in JupyterLab. Press Ctrl+C in the terminal to stop.

| Lesson page | Notebook |
| --- | --- |
| ![A lesson page with the Python and TypeScript choices](docs/images/lesson.png) | ![The TypeScript notebook open in JupyterLab](docs/images/notebook.png) |

## AWS credentials

The lessons never ask for access keys, and you should never paste keys into a notebook. Every notebook uses the AWS SDKs' default credential chain, so it picks up whatever the server was started with.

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
    lesson.json        # title, track, difficulty, source labs: shown on the web pages
    python.ipynb       # the lesson in Python
    typescript.ipynb   # the same lesson in TypeScript (Deno kernel)
labkit/                # small helpers both languages share: whoami, run the CDK CLI, read outputs
portal/                # the local web pages (a JupyterLab server extension) and the launcher
scripts/               # run notebooks headless, check lesson structure
docs/lesson-standard.md
start.sh / start.ps1
```

### Why Jupyter, and why this set-up

- **JupyterLab** runs real code against your account: the lessons deploy, test and destroy stacks, so they need a live kernel, a terminal and files. In-browser options such as JupyterLite can't run the CDK CLI or reach AWS, and Voilà hides the code, which is the point of the lessons.
- **The home and lesson pages are a small JupyterLab server extension**, so there's one server, one port and one login token. The pages link straight into JupyterLab with the right notebook and kernel.
- **TypeScript runs on [Deno's Jupyter kernel](https://docs.deno.com/runtime/reference/cli/jupyter/).** It runs TypeScript without a build step and imports `aws-cdk-lib` from the repo's pinned `node_modules`. Deno itself is an npm dependency, so there's nothing extra to install.
- **Python runs on the standard IPython kernel**, with `aws-cdk-lib` from PyPI, pinned in `uv.lock`.

### Cell tags

Cells that call AWS are tagged `needs-aws`. Cells that should only run on your machine (bootstrapping, creating the CI deploy role) are also tagged `local-only`. CI uses the tags:

- `ci` workflow, on every pull request: runs every notebook with the `needs-aws` cells skipped. Tests, cdk-nag and synthesis run with no AWS account.
- `lab-check` workflow, on demand: runs the notebooks fully (deploy, lab check, destroy) through OIDC, skipping only `local-only` cells. It runs only where the `aws-sandbox` environment has an `AWS_DEPLOY_ROLE_ARN` variable.

Run them yourself:

```bash
uv run python scripts/run_notebooks.py                       # offline, every lesson
uv run python scripts/run_notebooks.py --mode full lessons/00-console-to-code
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
