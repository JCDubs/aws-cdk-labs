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

from .lessons import LANGUAGES, Lesson, Task

REPO_ROOT = Path(__file__).resolve().parent.parent
# The desktop app keeps learners' projects in its own data folder, because the
# app's install folder is read-only.
WORKSPACES = Path(os.environ.get("LABS_WORKSPACES") or REPO_ROOT / "workspace")
# Where lessons/ and labkit/ come from. The desktop app points this at lesson
# content it downloaded from GitHub; otherwise it's the repo itself.
CONTENT_ROOT = Path(os.environ.get("LABS_CONTENT_DIR") or REPO_ROOT)
HIDDEN_PARTS = {".labs", "cdk.out", "node_modules", "__pycache__", ".pytest_cache", ".venv"}
EDITABLE_SUFFIXES = {".py", ".ts", ".json", ".md", ".txt", ".toml", ".yml", ".yaml", ".html", ".css"}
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

    @property
    def project(self) -> Path:
        """The CDK project: the workspace itself, or a folder in it the learner creates with `cdk init`."""
        return self.path / self.lesson.project_folder if self.lesson.project_folder else self.path

    def ensure(self) -> Workspace:
        if not self.path.exists():
            starter = self.lesson.project_dir(self.language)
            if starter.is_dir():
                shutil.copytree(starter, self.path)
            else:
                self.path.mkdir(parents=True)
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
        for folder, dirs, names in os.walk(self.path):
            # Prune generated folders (a TypeScript project's node_modules holds tens of thousands of files).
            dirs[:] = sorted(d for d in dirs if d not in HIDDEN_PARTS and not d.startswith("."))
            for name in sorted(names):
                path = Path(folder) / name
                if path.suffix in EDITABLE_SUFFIXES and not name.endswith(".d.ts") and name != "package-lock.json":
                    found.append(path.relative_to(self.path).as_posix())
        return sorted(found, key=lambda p: (p.count("/"), p))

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

    def check_title(self) -> str:
        label = LANGUAGES[self.language]["label"]
        where = self.project.relative_to(REPO_ROOT).as_posix() if REPO_ROOT in self.project.parents else self.project
        cdk_json = self.project / "cdk.json"
        if not cdk_json.is_file():
            return f"Checking your {label} work in {where}\n"
        app = json.loads(cdk_json.read_text(encoding="utf-8")).get("app", "")
        return f"Checking your {label} project in {where} (cdk app: {app})\n"

    def check_command(self, task: Task) -> list[str]:
        return [sys.executable, str(task.check_script)]

    def environment(self) -> dict[str, str]:
        env = dict(os.environ)
        env.update(
            {
                "LABS_WORKSPACE": str(self.project),
                "LABS_LANGUAGE": self.language,
                "LABS_LESSON": self.lesson.id,
                "PYTHONPATH": os.pathsep.join(
                    dict.fromkeys(filter(None, [str(CONTENT_ROOT), str(REPO_ROOT), env.get("PYTHONPATH")]))
                ),
                "PATH": os.pathsep.join(
                    [
                        # The project's own tools first: its virtual environment (made by `cdk init`)...
                        str(self.project / ".venv" / ("Scripts" if os.name == "nt" else "bin")),
                        # ...and its npm packages, then the repo's pinned CDK CLI, Deno and Python.
                        str(self.project / "node_modules" / ".bin"),
                        str(REPO_ROOT / "node_modules" / ".bin"),
                        str(Path(sys.executable).parent),
                        env["PATH"],
                    ]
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
