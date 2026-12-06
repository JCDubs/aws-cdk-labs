"""Run every lesson's checks against its own solutions, the way a learner would.

For each lesson and language this copies the starter project into a scratch
workspace, then works through the tasks in order:

1. before applying a code task's solution, its check must FAIL (so the check
   really tests the learner's work);
2. after applying the solution, its check must PASS.

Offline mode (the default, used in pull-request CI) never calls AWS: checks stop
cleanly at their first AWS call. Each task's ``commands`` (what the learner
types) run too: offline mode runs those that don't need AWS (cdk synth, tests);
full mode (``--mode full``) runs them all (deploy, destroy...) and the AWS checks; tasks marked
``localOnly`` are skipped there because they change account-wide settings.

    uv run python scripts/run_lessons.py [--mode offline|full] [--lesson 00-console-to-code] [--language python]
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from labkit.checks import RESULT_MARKER  # noqa: E402
from portal.lessons import LANGUAGES, Lesson, Task, discover  # noqa: E402
from portal.workspace import Workspace, node_bin  # noqa: E402


def check(workspace: Workspace, task: Task, offline: bool) -> tuple[bool, str, str]:
    env = workspace.environment()
    if offline:
        env["LABS_OFFLINE"] = "1"
    result = subprocess.run(
        workspace.check_command(task), cwd=workspace.path, env=env, capture_output=True, text=True, timeout=900
    )
    output = result.stdout + result.stderr
    for line in reversed(output.splitlines()):
        if line.startswith(RESULT_MARKER):
            outcome = json.loads(line[len(RESULT_MARKER) :])
            return outcome["passed"], outcome["message"], output
    return False, f"no result line (exit {result.returncode})", output


def run_commands(workspace: Workspace, task: Task, offline: bool, before: bool) -> None:
    """Type the task's commands, as the learner would (with non-interactive flags)."""
    for command in task.commands:
        if command.before != before or (offline and command.needs_aws):
            continue
        line = command.for_language(workspace.language)
        if not line:
            continue
        print(f"    $ {line}", flush=True)
        cwd = workspace.project if workspace.project.is_dir() else workspace.path
        result = subprocess.run(line, shell=True, cwd=cwd, env=workspace.environment(), capture_output=True, text=True)
        if result.returncode != 0 and not command.may_fail:
            raise RuntimeError(f"`{line}` failed:\n{result.stdout}{result.stderr}")


def run_lesson(lesson: Lesson, language: str, mode: str, scratch: Path) -> list[str]:
    errors: list[str] = []
    workspace = Workspace(lesson, language, root=scratch)
    workspace.reset()
    offline = mode == "offline"
    print(f"{lesson.id} [{language}]", flush=True)
    try:
        for task in lesson.tasks:
            if not offline and task.local_only:
                print(f"  - {task.id}: skipped (your machine only)")
                continue
            if task.kind == "code" and task.solution_files(language):
                passed, message, _ = check(workspace, task, offline)
                if passed:
                    errors.append(f"{lesson.id}/{task.id} [{language}] passes before its solution: {message}")
            try:
                run_commands(workspace, task, offline, before=True)
            except RuntimeError as error:
                errors.append(f"{lesson.id}/{task.id} [{language}] {error}")
                break
            if task.kind == "code" and task.solution_files(language):
                for relative, content in task.solution_files(language).items():
                    for placeholder, value in task.learner_values.items():
                        content = content.replace(placeholder, value)
                    workspace.write(relative, content)
            try:
                run_commands(workspace, task, offline, before=False)
            except RuntimeError as error:
                errors.append(f"{lesson.id}/{task.id} [{language}] {error}")
                if not offline:
                    break
                continue
            passed, message, output = check(workspace, task, offline)
            print(f"  {'✓' if passed else '✗'} {task.id}: {message}", flush=True)
            if not passed:
                errors.append(f"{lesson.id}/{task.id} [{language}] fails with its solution: {message}\n{output}")
                if not offline:
                    break  # later tasks depend on this one
        if language == "typescript" and not (workspace.project / "package.json").is_file():
            errors += type_check(workspace, lesson)  # Deno projects; npm projects type-check in `cdk synth`
    finally:
        if not offline:
            clean_up(workspace, lesson)
    return errors


def type_check(workspace: Workspace, lesson: Lesson) -> list[str]:
    """The lab runs TypeScript without type checking, so check the finished project here."""
    files = [p for p in workspace.files() if p.endswith(".ts")]
    result = subprocess.run(
        [node_bin("deno"), "check", *files],
        cwd=workspace.path,
        env=workspace.environment(),
        capture_output=True,
        text=True,
    )
    print(f"  {'✓' if result.returncode == 0 else '✗'} deno check ({len(files)} files)", flush=True)
    return (
        []
        if result.returncode == 0
        else [f"{lesson.id} [typescript] fails type checking:\n{result.stdout}{result.stderr}"]
    )


def clean_up(workspace: Workspace, lesson: Lesson) -> None:
    """Run every destroy command, even after a failure, so nothing is left deployed."""
    for task in lesson.tasks:
        for command in task.commands:
            line = command.for_language(workspace.language)
            if line.startswith("cdk destroy") and not task.local_only and workspace.project.is_dir():
                subprocess.run(line, shell=True, cwd=workspace.project, env=workspace.environment())


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--mode", choices=("offline", "full"), default="offline")
    parser.add_argument("--lesson", help="only this lesson id")
    parser.add_argument("--language", choices=sorted(LANGUAGES), help="only this language")
    args = parser.parse_args()
    if args.mode == "offline":
        for name in ("AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY", "AWS_SESSION_TOKEN"):
            os.environ.pop(name, None)
    lessons = [lesson for lesson in discover(ROOT) if not args.lesson or lesson.id == args.lesson]
    if not lessons:
        print("No lessons found.")
        return 1
    errors: list[str] = []
    # Inside the repo, so the projects resolve packages from its node_modules and venv.
    (ROOT / "workspace").mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".run-", dir=ROOT / "workspace") as scratch:
        for lesson in lessons:
            for language in [args.language] if args.language else LANGUAGES:
                errors += run_lesson(lesson, language, args.mode, Path(scratch))
    for error in errors:
        print(f"\nFAIL {error}")
    print(f"\n{'All checks behaved.' if not errors else f'{len(errors)} problem(s).'}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
