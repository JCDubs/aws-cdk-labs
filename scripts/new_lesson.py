"""Scaffold a new lesson directory that already meets the lesson standard's shape.

  uv run python scripts/new_lesson.py 6 fan-out-sns-sqs --title "Fan-Out and Filtering with SNS and SQS"

Creates lessons/<NN>-<slug>/ with lesson.json, a README with the standard
sections, and Python and TypeScript notebooks holding the standard opening and
closing cells. Fill in the TODOs, then run scripts/check_lessons.py.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import nbformat
from nbformat.v4 import new_code_cell, new_markdown_cell, new_notebook

REPO_ROOT = Path(__file__).resolve().parent.parent


def md(text: str):
    return new_markdown_cell(text.strip("\n"))


def code(src: str, *tags: str):
    cell = new_code_cell(src.strip("\n"))
    if tags:
        cell.metadata["tags"] = list(tags)
    return cell


def opening(number: int, title: str, language: str, other: str, stack: str) -> list:
    return [
        md(f"""
# Lesson {number}: {title} ({language})

TODO: one paragraph on what the learner builds, linking the source AWS lab.

| The AWS lab | This lesson |
| --- | --- |
| TODO | TODO |

The {other} notebook builds exactly the same thing, if you'd rather use that language.

**Time:** TODO. **Cost:** TODO, as long as you run the clean-up section at the end.

**Run the cells in order.** Cells that talk to AWS are tagged `needs-aws`; everything else works offline.
"""),
        md(f"""
## Before you start

Finish [lesson 0](../00-console-to-code/README.md) first: it bootstraps your account and explains \
how the notebooks get your credentials. This notebook deploys a stack called `{stack}`.
"""),
    ]


def python_notebook(number: int, title: str, stack: str) -> nbformat.NotebookNode:
    cells = opening(number, title, "Python", "TypeScript", stack)
    cells += [
        code(f'''
from pathlib import Path

import aws_cdk as cdk
from aws_cdk import Validations
from aws_cdk.assertions import Template
from cdk_nag import AwsSolutionsChecks

import labkit

STACK_NAME = "{stack}"
ASSEMBLY_DIR = Path("cdk.out/python")
OUTPUTS_FILE = Path("cdk.out/outputs-python.json")
'''),
        md("## 1. Check who you are"),
        code("identity = labkit.whoami()", "needs-aws"),
        md("## TODO: the lesson's sections (stack, tests, cdk-nag, synth, deploy, lab check)"),
        md("## Clean up\n\nTODO: what gets deleted, and any `RemovalPolicy` choices."),
        code('labkit.cdk("destroy", STACK_NAME, "--force", app=ASSEMBLY_DIR)', "needs-aws"),
        md("## What you learned\n\nTODO"),
    ]
    nb = new_notebook(cells=cells)
    nb.metadata["kernelspec"] = {
        "name": "python3",
        "display_name": "Python 3 (ipykernel)",
        "language": "python",
    }
    nb.metadata["language_info"] = {"name": "python"}
    return nb


def typescript_notebook(number: int, title: str, stack: str) -> nbformat.NotebookNode:
    cells = opening(number, title, "TypeScript", "Python", stack)
    cells += [
        code(f'''
import * as cdk from "aws-cdk-lib";
import {{ Validations }} from "aws-cdk-lib";
import {{ Template }} from "aws-cdk-lib/assertions";
import {{ AwsSolutionsChecks }} from "cdk-nag";
import {{ Construct }} from "constructs";

import {{ cdk as cdkCli, readOutputs, recommendedContext, whoami }} from "../../labkit/mod.ts";

const STACK_NAME = "{stack}";
const ASSEMBLY_DIR = "cdk.out/typescript";
const OUTPUTS_FILE = "cdk.out/outputs-typescript.json";
'''),
        md("## 1. Check who you are"),
        code("const identity = await whoami();", "needs-aws"),
        md("## TODO: the lesson's sections (stack, tests, cdk-nag, synth, deploy, lab check)"),
        md("## Clean up\n\nTODO: what gets deleted, and any `RemovalPolicy` choices."),
        code('await cdkCli(["destroy", STACK_NAME, "--force"], { app: ASSEMBLY_DIR });', "needs-aws"),
        md("## What you learned\n\nTODO"),
    ]
    nb = new_notebook(cells=cells)
    nb.metadata["kernelspec"] = {"name": "deno", "display_name": "TypeScript (Deno)", "language": "typescript"}
    nb.metadata["language_info"] = {
        "name": "typescript",
        "file_extension": ".ts",
        "mimetype": "text/x.typescript",
    }
    return nb


README = """# Lesson {number}: {title}

TODO: one or two sentences, linking the source AWS lab.

## What you'll build

TODO

## How the lesson is laid out

| Section | What happens | Needs AWS? |
| --- | --- | --- |
| 1. Check who you are | Prints the account, identity and Region you'll deploy to | Yes |
| TODO | TODO | |
| Clean up | `cdk destroy` | Yes |

## Before you start

- [Lesson 0](../00-console-to-code/README.md), which bootstraps your account.
- TODO: anything else.

## Run it

From the repo root, run `./start.sh --profile <your-profile> --region <your-region>`,
open **Lesson {number}** and choose a language.

## Cost and clean-up

TODO

## Next

TODO
"""


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("number", type=int, help="backlog number")
    parser.add_argument("slug", help="lower-case words joined by hyphens")
    parser.add_argument("--title", required=True)
    parser.add_argument("--track", default="TODO")
    parser.add_argument("--stack", help="stack name prefix (default: from the slug)")
    args = parser.parse_args()

    lesson_dir = REPO_ROOT / "lessons" / f"{args.number:02d}-{args.slug}"
    if lesson_dir.exists():
        print(f"{lesson_dir.relative_to(REPO_ROOT)} already exists", file=sys.stderr)
        return 1
    lesson_dir.mkdir(parents=True)
    prefix = args.stack or "".join(part.capitalize() for part in args.slug.split("-"))

    meta = {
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
    }
    (lesson_dir / "lesson.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (lesson_dir / "README.md").write_text(README.format(number=args.number, title=args.title), encoding="utf-8")
    nbformat.write(python_notebook(args.number, args.title, f"{prefix}-Python"), lesson_dir / "python.ipynb")
    typescript = typescript_notebook(args.number, args.title, f"{prefix}-TypeScript")
    nbformat.write(typescript, lesson_dir / "typescript.ipynb")
    # Best effort: format the new files the way CI expects.
    subprocess.run(["uv", "run", "ruff", "format", str(lesson_dir)], check=False, capture_output=True)
    deno = REPO_ROOT / "node_modules" / ".bin" / "deno"
    subprocess.run([str(deno), "fmt", str(lesson_dir)], check=False, capture_output=True, cwd=REPO_ROOT)
    print(f"Created {lesson_dir.relative_to(REPO_ROOT)}. Fill in the TODOs, then run scripts/check_lessons.py.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
