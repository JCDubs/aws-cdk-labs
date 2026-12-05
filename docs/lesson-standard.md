# The lesson standard

Every lesson in this repo follows these rules. They keep the lessons consistent for learners, make them checkable in CI, and let a later lesson assume what an earlier one taught. Lesson 0 is the reference implementation: copy its shape.

## 1. A lesson mirrors a real AWS lab

- Name the AWS lab, workshop or tutorial it mirrors in `lesson.json` (`sourceLabs`, with URLs) and in the first task's instructions.
- Re-read the source lab before writing. The lesson must reach **the same end result** the lab asks learners to verify, and say clearly where it differs and why.
- Link to AWS content; never copy it.

## 2. Files

```text
lessons/<NN>-<slug>/
  lesson.json              # required, see below
  README.md                # required, see section 3
  tasks/
    <NN>-<slug>/
      task.json            # required, see section 4
      instructions.md      # required
      check.py             # required
      solution/python/     # required for code tasks: finished files, paths as in the project
      solution/typescript/
  images/                  # optional, referenced from README.md
```

- Start a lesson with `uv run python scripts/new_lesson.py <number> <slug> --title "..." --track "..."`. It creates this layout with a create-the-project, code, deploy, lab check and clean-up task.
- **The learner creates the project.** Each lesson's workspace starts empty, and the first code task has the learner make a folder and run `cdk init app --language <language>` in it (lesson 0 explains it in full; later lessons can be brief). `projectFolder` in `lesson.json` names that folder, usually the lesson's slug: `cdk init` names the stack class and files after it. The learner then renames the stack's construct ID to `<Prefix>-Python` / `<Prefix>-TypeScript`. Paths in `files` and `solution/` include the folder (`hello-cdk/app.py`). Projects are plain `cdk init` projects: Python with `.venv`, `requirements.txt` and pytest; TypeScript with npm, `package.json` and Jest. Libraries such as cdk-nag are installed by the learner (`pip install` / `npm install`).
- (Optional) `project/<language>/`: a starter project copied into the workspace instead, for a lesson that shouldn't start from `cdk init`.
- `NN` is the backlog number, zero-padded (`07-eventbridge-in-cdk`); tasks are numbered from `01` in the order the learner does them. Slugs are lower-case words joined by hyphens.
- The learner's copy lives in `workspace/<lesson>/<language>/` (git ignores it). Never commit generated files (`cdk.out/`, `__pycache__/`).

`lesson.json`:

```json
{
  "number": 0,
  "emoji": "🧰",
  "title": "Title in Title Case",
  "track": "Foundations | Serverless | Event-driven | AI on AWS",
  "difficulty": "Beginner | Intermediate | Advanced",
  "duration": "60-90 min",
  "summary": "One or two sentences for the lesson card.",
  "outcomes": ["What the learner can do afterwards", "..."],
  "services": ["AWS services and the main CDK constructs"],
  "sourceLabs": [{ "title": "...", "url": "https://..." }],
  "prerequisites": ["00-console-to-code"],
  "status": "draft | ready",
  "projectFolder": "fan-out-sns-sqs"
}
```

A lesson is `draft` until it has been run end to end against a real account (`scripts/run_lessons.py --mode full`) and reviewed.

## 3. README.md

Sections, in this order: **What you'll build**, **How the lesson is laid out** (a table of tasks, marking which need AWS), **Before you start** (prerequisite lessons and anything beyond the repo's list), **Run it**, **Cost and clean-up**, **Next**. Write in British English, second person, short sentences.

## 4. Tasks

The learner writes the code. Each task is one step they can finish and check in a few minutes.

`task.json`:

```json
{
  "title": "Give it a public URL",
  "kind": "code | aws | read",
  "files": { "python": ["hello-cdk/hello_cdk/hello_cdk_stack.py"], "typescript": ["hello-cdk/lib/hello-cdk-stack.ts"] },
  "commands": [
    { "run": "cdk synth", "needsAws": false },
    { "python": "python -m pytest", "typescript": "npm test", "needsAws": false },
    { "run": "cdk deploy HelloCdk-{Language} --require-approval never" }
  ],
  "optional": false,
  "localOnly": false,
  "learnerValues": { "your-github-name": "octocat" }
}
```

In `commands`, `"before": true` runs a command before the task's solution is applied, which `cdk init` needs (it only runs in an empty folder).

- **`kind`:** `code` tasks have the learner write code and need a solution per language; `aws` tasks have the learner run commands that change the account, and check it; `read` tasks just explain.
- **`files`:** the files the learner edits in this task. They open in the editor when the task starts, marked with a dot in the explorer.
- **`commands`:** what the learner types in the terminal for this task, for `scripts/run_lessons.py` to replay. The lab page never runs them. Use `run` for both languages or `python` / `typescript` for each; `{Language}` becomes `Python` or `TypeScript`. Use non-interactive flags here (`--require-approval never`, `--force`), set `needsAws: false` on anything that works offline, and `mayFail: true` on a command that's meant to fail (a synth that shows cdk-nag errors).
- **`localOnly`:** the task changes account-wide settings (bootstrapping, IAM trust for CI), so the `lab-check` workflow skips it.
- **`learnerValues`:** placeholders in the solution the learner must replace with their own values, and what the lesson runner uses instead.

`instructions.md` tells the learner **what to write, where, and why**: show the code, then explain each part. Put language-specific text in `::: python` and `::: typescript` blocks; everything else is shared. Give every command in a code block for the learner to type, say what it does and what to look for in its output, then **Check**. Show the interactive form (`cdk deploy` asks the learner to approve IAM changes; `cdk destroy` asks for confirmation) and explain the prompt. `{Language}` in instructions becomes `Python` or `TypeScript`.

`check.py` decides whether the task is done:

```python
from labkit.checks import fail, run


@run
def check(ctx):
    app = ctx.synth()
    urls = app.resources("AWS::Lambda::Url", stack=ctx.stack_name("HelloCdk"))
    if not urls:
        fail("There's no function URL yet. Call add_function_url / addFunctionUrl on your function.")
    return "Your function has a public URL."
```

- **Check the result, not the code.** Look at the synthesised templates (`ctx.synth()`), the learner's tests (`ctx.run_tests()`) or the deployed stack (`describe_stack`, `stack_outputs`, `http_get`, or `http_request` for other methods), so one check works for both languages and any correct answer passes. Read source files only for things a template can't show.
- **Fail with a next step.** Every `fail()` message says what's missing and how to fix it, in one or two sentences.
- **Call `identity()` before any AWS call.** It gives a sign-in hint when credentials have expired, and it's where offline runs stop.
- Each code check must **fail on the state before its solution** and **pass with it**: `scripts/run_lessons.py` enforces both.

## 5. What every lesson teaches

- **Same lesson, two languages.** Same tasks, construct IDs, stacks and explanations. Stack names end in `-Python` / `-TypeScript` so both can be deployed at once. Keep stacks environment-agnostic.
- **Credentials:** never ask for or handle keys. The CDK CLI and checks use the credentials the start script was given.
- **Tests:** a task where the learner writes assertion tests with `Template.from_stack` / `Template.fromStack`, before any deploy.
- **cdk-nag:** `AwsSolutionsChecks` registered in the app file through `Validations.of(app).add_plugins(...)` (cdk-nag v3). Fix findings properly; acknowledge the rest with `Validations.of(construct).acknowledge(...)` and a specific reason. Never acknowledge at app level.
- **Lab check:** a task whose check calls what was deployed and verifies the lab's expected result.
- **Clean-up:** the last task destroys everything the lesson deployed. Explain any `RemovalPolicy` choices.
- **The learner types every command.** No buttons run commands. When a task needs `cdk synth`, its check can call `ctx.learner_synthesised(stack)` to confirm the learner ran it since their last change (checks synthesise into their own folder, so they never fake this).
- Lambda runtimes: the newest *generally available* runtime. If cdk-nag's L1 rule wants a preview runtime, acknowledge it with that reason.
- Use CDK L2 constructs where they exist. If only an alpha module or L1 `Cfn*` resource exists, say so in the instructions.

## 6. Checks before a pull request

```bash
uv run ruff check . && uv run ruff format --check .
npx deno fmt --check && npx deno lint
uv run python scripts/check_lessons.py                        # structure and metadata
uv run pytest                                                 # server and launcher tests
uv run python scripts/run_lessons.py --lesson <NN>-<slug>     # every check, offline, both languages
```

And, when you have an AWS sandbox: `uv run python scripts/run_lessons.py --mode full --lesson <NN>-<slug>`. Then open the lesson with `./start.sh` and do it once as a learner.
