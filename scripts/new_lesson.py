"""Scaffold a new lesson that already has the lesson standard's shape.

  uv run python scripts/new_lesson.py 6 fan-out-sns-sqs --title "Fan-Out and Filtering with SNS and SQS"

Creates lessons/<NN>-<slug>/ with:

- lesson.json and a README with the standard sections;
- tasks/: create the project with `cdk init` (in a folder named after the slug),
  a first code task, deploy, lab check and clean-up, each with task.json,
  instructions.md and check.py, and solution folders to fill in.

Like lesson 0, the learner starts from an empty folder: there's no starter project.

Fill in the TODOs, then run scripts/check_lessons.py and scripts/run_lessons.py.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

README = """# Lesson {number}: {title}

TODO: one or two sentences, linking the source AWS lab.

## What you'll build

TODO

## How the lesson is laid out

Pick **Python** or **TypeScript** at the top of the lab page. Both build the same stacks, in the same order.

| Task | What you do | Needs AWS? |
| --- | --- | --- |
| 1. TODO | TODO | |
| TODO | Deploy | Yes |
| TODO | The lab check calls what you deployed | Yes |
| TODO | Clean up with `cdk destroy` | Yes |

## Before you start

- [Lesson 0](../00-console-to-code/README.md), which bootstraps your account.
- TODO: anything else.

## Run it

From the repo root, run `./start.sh --profile <your-profile> --region <your-region>`,
open **Lesson {number}**, choose a language and start with task 1.

## Cost and clean-up

TODO

## Next

TODO
"""

PY_APP = """#!/usr/bin/env python3
import aws_cdk as cdk

from {package}.{module} import {cls}

app = cdk.App()
{cls}(app, "{prefix}-Python")

app.synth()
"""

PY_STACK = """from aws_cdk import Stack
from constructs import Construct


class {cls}(Stack):
    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # TODO: the finished stack for this task.
"""

TS_APP = """#!/usr/bin/env node
import * as cdk from "aws-cdk-lib";
import {{ {cls} }} from "../lib/{slug}-stack";

const app = new cdk.App();
new {cls}(app, "{prefix}-TypeScript");
"""

TS_STACK = """import * as cdk from "aws-cdk-lib";
import {{ Construct }} from "constructs";

export class {cls} extends cdk.Stack {{
  constructor(scope: Construct, id: string, props?: cdk.StackProps) {{
    super(scope, id, props);

    // TODO: the finished stack for this task.
  }}
}}
"""

INIT_CHECK = """from labkit.checks import fail, run


@run
def check(ctx):
    ctx.project_exists()
    app = ctx.synth()
    name = ctx.stack_name("{prefix}")
    if name not in app.templates():
        fail(f"Change the construct ID in the entry point file to {{name}}.")
    return f"Your project is ready, with one stack: {{name}}."
"""

CODE_CHECK = """from labkit.checks import fail, run


@run
def check(ctx):
    app = ctx.synth()
    stack = ctx.stack_name("{prefix}")
    # TODO: check the template for what this task asks the learner to build.
    if not app.resources("TODO::Service::Resource", stack=stack):
        fail("TODO: say what's missing and how to add it.")
    ctx.learner_synthesised(stack)  # they ran `cdk synth` themselves since their last change
    return "TODO: say what passed."
"""

DEPLOY_CHECK = """from labkit.checks import describe_stack, fail, identity, run


@run
def check(ctx):
    identity()
    name = ctx.stack_name("{prefix}")
    stack = describe_stack(name)
    if not stack:
        fail(f"There's no {{name}} stack in your account yet. Press Deploy and wait for it to finish.")
    if stack["StackStatus"] not in ("CREATE_COMPLETE", "UPDATE_COMPLETE"):
        fail(f"{{name}} is {{stack['StackStatus']}}. Wait for the deploy to finish, or read the error in the output.")
    return f"{{name}} is deployed."
"""

LAB_CHECK = """from labkit.checks import fail, identity, run, stack_outputs


@run
def check(ctx):
    identity()
    outputs = stack_outputs(ctx.stack_name("{prefix}"))
    # TODO: call what the learner deployed and check it behaves like the AWS lab's result.
    if not outputs:
        fail("TODO")
    return "Lab check passed: TODO."
"""

CLEAN_UP_CHECK = """from labkit.checks import describe_stack, fail, identity, run


@run
def check(ctx):
    identity()
    name = ctx.stack_name("{prefix}")
    stack = describe_stack(name)
    if stack and stack["StackStatus"] != "DELETE_COMPLETE":
        fail(f"{{name}} still exists ({{stack['StackStatus']}}). Press Destroy and wait for it to finish.")
    return f"{{name}} is gone. Nothing from this lesson is left running."
"""


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def write_json(path: Path, data: dict) -> None:
    write(path, json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def task(lesson_dir: Path, name: str, meta: dict, instructions: str, check: str) -> None:
    base = lesson_dir / "tasks" / name
    write_json(base / "task.json", meta)
    write(base / "instructions.md", instructions)
    write(base / "check.py", check)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("number", type=int, help="backlog number")
    parser.add_argument("slug", help="lower-case words joined by hyphens")
    parser.add_argument("--title", required=True)
    parser.add_argument("--track", default="TODO")
    parser.add_argument("--stack", help="stack name prefix (default: from the slug)")
    args = parser.parse_args()
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", args.slug):
        parser.error("slug should be lower-case words joined by hyphens")

    lesson_dir = REPO_ROOT / "lessons" / f"{args.number:02d}-{args.slug}"
    if lesson_dir.exists():
        print(f"{lesson_dir.relative_to(REPO_ROOT)} already exists", file=sys.stderr)
        return 1
    pascal = "".join(part.capitalize() for part in args.slug.split("-"))
    prefix = args.stack or pascal
    cls = f"{pascal}Stack"  # what `cdk init` calls the stack class
    package = args.slug.replace("-", "_")
    module = f"{package}_stack"
    names = {"prefix": prefix, "cls": cls, "package": package, "module": module, "slug": args.slug}

    write_json(
        lesson_dir / "lesson.json",
        {
            "number": args.number,
            "emoji": "",
            "title": args.title,
            "track": args.track,
            "difficulty": "TODO",
            "duration": "TODO",
            "summary": "TODO",
            "outcomes": [],
            "services": [],
            "sourceLabs": [{"title": "TODO", "url": "TODO"}],
            "prerequisites": ["00-console-to-code"],
            "status": "draft",
            "projectFolder": args.slug,
        },
    )
    write(lesson_dir / "README.md", README.format(number=args.number, title=args.title))

    folder = args.slug  # `cdk init` names everything after the folder it runs in
    entry = {"python": f"{folder}/app.py", "typescript": f"{folder}/bin/{args.slug}.ts"}
    stack_files = {"python": [f"{folder}/{package}/{module}.py"], "typescript": [f"{folder}/lib/{args.slug}-stack.ts"]}
    init = {
        lang: f"mkdir {folder} && cd {folder} && cdk init app --language {lang}" for lang in ("python", "typescript")
    }
    synth = {"run": "cdk synth", "needsAws": False}
    deploy = {"run": f"cdk deploy {prefix}-{{Language}} --require-approval never"}
    destroy = {"run": f"cdk destroy {prefix}-{{Language}} --force"}

    task(
        lesson_dir,
        "01-create-the-project",
        {
            "title": "Create the project",
            "kind": "code",
            "files": {lang: [path] for lang, path in entry.items()},
            "commands": [{**init, "needsAws": False, "before": True}, {"run": "cdk ls", "needsAws": False}],
        },
        f"## Create the project\n\nStart from an empty folder, as in lesson 0:\n\n::: python\n```bash\n{init['python'].replace(' && ', '\n')}\nsource .venv/bin/activate\n```\n:::\n"
        f"::: typescript\n```bash\n{init['typescript'].replace(' && ', '\n')}\n```\n:::\n\n"
        f"Then change the stack's construct ID in the entry point file to `{prefix}-{{Language}}` and run `cdk ls`.\n\nTODO: anything this lesson's project needs (extra libraries).\n",
        INIT_CHECK.format(**names),
    )
    for language, path in entry.items():
        app = PY_APP if language == "python" else TS_APP
        write(lesson_dir / "tasks" / "01-create-the-project" / "solution" / language / path, app.format(**names))

    task(
        lesson_dir,
        "02-todo-first-step",
        {"title": "TODO", "kind": "code", "files": stack_files, "commands": [synth]},
        "## TODO\n\nTODO: what to write, why, and what it does.\n\n::: python\n```python\n# TODO\n```\n:::\n"
        "::: typescript\n```typescript\n// TODO\n```\n:::\n\nRun it in the terminal:\n\n```bash\ncdk synth\n```\n\nTODO: what to look for in the output. Then press **Check**.\n",
        CODE_CHECK.format(**names),
    )
    for language, files in stack_files.items():
        stack = PY_STACK if language == "python" else TS_STACK
        write(lesson_dir / "tasks" / "02-todo-first-step" / "solution" / language / files[0], stack.format(**names))
    task(
        lesson_dir,
        "03-deploy",
        {"title": "Deploy your stack", "kind": "aws", "files": stack_files, "commands": [deploy]},
        f"## Deploy your stack\n\nTODO\n\nIn the terminal:\n\n```bash\ncdk deploy {prefix}-{{Language}}\n```\n\nRead the IAM changes, type `y` to approve them, then press **Check**.\n",
        DEPLOY_CHECK.format(**names),
    )
    task(
        lesson_dir,
        "04-lab-check",
        {"title": "TODO: prove it works", "kind": "aws", "files": stack_files},
        "## TODO\n\nTODO: what the lab check calls and what it expects. Press **Check**.\n",
        LAB_CHECK.format(**names),
    )
    task(
        lesson_dir,
        "05-clean-up",
        {"title": "Clean up", "kind": "aws", "files": stack_files, "commands": [destroy]},
        f"## Clean up\n\nIn the terminal:\n\n```bash\ncdk destroy {prefix}-{{Language}}\n```\n\nType `y` to confirm, then press **Check**.\n\nTODO: anything that stays behind.\n",
        CLEAN_UP_CHECK.format(**names),
    )

    # Best effort: format the new files the way CI expects.
    subprocess.run(["uv", "run", "ruff", "format", str(lesson_dir)], check=False, capture_output=True)
    deno = REPO_ROOT / "node_modules" / ".bin" / "deno"
    subprocess.run([str(deno), "fmt"], check=False, capture_output=True, cwd=REPO_ROOT)  # TS/JS only (deno.jsonc)
    print(f"Created {lesson_dir.relative_to(REPO_ROOT)}. Fill in the TODOs, then run scripts/check_lessons.py.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
