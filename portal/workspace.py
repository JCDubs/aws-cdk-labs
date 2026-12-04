"""The learner's own copy of a lesson's project, and the commands that run in it.

Each lesson gets a workspace per language under ``workspace/`` (git ignores it),
created from the lesson's ``project/<language>`` starter the first time it's
opened. The editor reads and writes files there; buttons and checks run there.
"""

from __future__ import annotations

import asyncio
import json
import os
import shutil
import sys
from collections.abc import AsyncIterator
from pathlib import Path

from .lessons import LANGUAGES, Action, Lesson, Task

REPO_ROOT = Path(__file__).resolve().parent.parent
WORKSPACES = REPO_ROOT / "workspace"
HIDDEN_PARTS = {"cdk.out", "node_modules", "__pycache__", ".pytest_cache", ".venv"}
EDITABLE_SUFFIXES = {".py", ".ts", ".json", ".md", ".txt", ".toml", ".yml", ".yaml"}
MAX_FILE_BYTES = 512 * 1024


class WorkspaceError(ValueError):
    pass


def node_bin(name: str) -> str:
    if os.name == "nt":
        name += ".exe" if name == "deno" else ".cmd"
    return str(REPO_ROOT / "node_modules" / ".bin" / name)


class Workspace:
    def __init__(self, lesson: Lesson, language: str, root: Path = WORKSPACES):
        self.lesson = lesson
        self.language = language
        self.path = root / lesson.id / language
        self.progress_file = root / lesson.id / f"progress-{language}.json"

    def ensure(self) -> Workspace:
        if not self.path.exists():
            shutil.copytree(self.lesson.project_dir(self.language), self.path)
        return self

    def reset(self) -> None:
        if self.path.exists():
            shutil.rmtree(self.path)
        if self.progress_file.exists():
            self.progress_file.unlink()
        self.ensure()

    def resolve(self, relative: str) -> Path:
        candidate = (self.path / relative).resolve()
        if self.path.resolve() not in candidate.parents:
            raise WorkspaceError(f"{relative} is outside the lesson's project")
        if HIDDEN_PARTS & set(candidate.relative_to(self.path.resolve()).parts):
            raise WorkspaceError(f"{relative} is a generated file")
        if candidate.suffix not in EDITABLE_SUFFIXES:
            raise WorkspaceError(f"{relative} isn't a file the editor can open")
        return candidate

    def files(self) -> list[str]:
        found = []
        for path in sorted(self.path.rglob("*")):
            parts = set(path.relative_to(self.path).parts)
            if path.is_file() and not (HIDDEN_PARTS & parts) and path.suffix in EDITABLE_SUFFIXES:
                found.append(path.relative_to(self.path).as_posix())
        return found

    def read(self, relative: str) -> str:
        path = self.resolve(relative)
        return path.read_text(encoding="utf-8") if path.is_file() else ""

    def write(self, relative: str, content: str) -> None:
        if len(content.encode()) > MAX_FILE_BYTES:
            raise WorkspaceError("That file is too big for the editor")
        path = self.resolve(relative)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def progress(self) -> dict[str, bool]:
        if not self.progress_file.is_file():
            return {}
        return json.loads(self.progress_file.read_text(encoding="utf-8"))

    def mark(self, task_id: str, passed: bool) -> None:
        progress = self.progress()
        progress[task_id] = passed
        self.progress_file.parent.mkdir(parents=True, exist_ok=True)
        self.progress_file.write_text(json.dumps(progress, indent=2), encoding="utf-8")

    def apply_solution(self, task: Task) -> None:
        for relative, content in task.solution_files(self.language).items():
            self.write(relative, content)

    # Commands

    def action_command(self, action: Action) -> list[str]:
        if action.command == "cdk":
            return [node_bin("cdk"), *action.resolved_args(self.language)]
        if action.command == "test":
            if self.language == "python":
                return [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests"]
            return [node_bin("deno"), "test", "-A", "--no-check", "test/"]
        raise WorkspaceError(f"Unknown command {action.command}")

    def check_title(self) -> str:
        label = LANGUAGES[self.language]["label"]
        where = self.path.relative_to(REPO_ROOT).as_posix() if REPO_ROOT in self.path.parents else self.path
        app = json.loads((self.path / "cdk.json").read_text(encoding="utf-8")).get("app", "")
        return f"Checking your {label} project in {where} (cdk app: {app})\n"

    def check_command(self, task: Task) -> list[str]:
        return [sys.executable, str(task.check_script)]

    def environment(self) -> dict[str, str]:
        env = dict(os.environ)
        env.update(
            {
                "LABS_WORKSPACE": str(self.path),
                "LABS_LANGUAGE": self.language,
                "LABS_LESSON": self.lesson.id,
                "PYTHONPATH": os.pathsep.join(filter(None, [str(REPO_ROOT), env.get("PYTHONPATH")])),
                "PATH": os.pathsep.join(
                    [str(REPO_ROOT / "node_modules" / ".bin"), str(Path(sys.executable).parent), env["PATH"]]
                ),
                "CDK_DISABLE_CLI_TELEMETRY": "true",
                "FORCE_COLOR": "0",
                "NO_COLOR": "1",
                "PYTHONUNBUFFERED": "1",
            }
        )
        return env


def _display(part: str, first: bool) -> str:
    """Show commands the way a learner would type them, without long absolute paths."""
    path = Path(part)
    if first:
        return path.name.removesuffix(".exe").removesuffix(".cmd")
    if path.is_absolute() and REPO_ROOT in path.parents:
        return path.relative_to(REPO_ROOT).as_posix()
    return part


async def stream(
    command: list[str], cwd: Path, env: dict[str, str], timeout: float = 1800, title: str | None = None
) -> AsyncIterator[str]:
    """Run a command and yield its combined output line by line, then its exit code."""
    yield title or f"$ {' '.join(_display(part, first=i == 0) for i, part in enumerate(command))}\n"
    process = await asyncio.create_subprocess_exec(
        *command, cwd=cwd, env=env, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT
    )
    assert process.stdout is not None
    try:
        async with asyncio.timeout(timeout):
            while line := await process.stdout.readline():
                yield line.decode(errors="replace")
            code = await process.wait()
    except (TimeoutError, asyncio.CancelledError):
        process.kill()
        await process.wait()
        raise
    yield f"##LABS-EXIT## {code}\n"
