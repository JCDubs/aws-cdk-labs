"""Read lessons and their tasks from disk.

A lesson is a directory under ``lessons/``:

    lessons/<NN>-<slug>/
      lesson.json            title, track, summary, outcomes, source labs...
      README.md              the lesson's overview (shown on GitHub)
      project/python/        the starter CDK project a learner edits, per language
      project/typescript/
      tasks/<NN>-<slug>/     one directory per task, in order
        task.json            title, files to open, buttons to show, flags
        instructions.md      what to write and why; ::: python / ::: typescript blocks
        check.py             the hidden check the Check button runs
        solution/python/     files as they should look once the task is done
        solution/typescript/

The portal, ``scripts/check_lessons.py`` and ``scripts/run_lessons.py`` all use
these functions, so the web page and CI agree on what a lesson is.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

LANGUAGES = {
    "python": {"label": "Python", "suffix": "Python", "editor": "python"},
    "typescript": {"label": "TypeScript", "suffix": "TypeScript", "editor": "typescript"},
}

LESSON_KEYS = (
    "number",
    "title",
    "track",
    "difficulty",
    "duration",
    "summary",
    "outcomes",
    "services",
    "sourceLabs",
    "status",
)
TASK_KINDS = ("code", "aws", "read")
STATUSES = ("draft", "ready")
DIR_PATTERN = re.compile(r"^\d{2}-[a-z0-9]+(-[a-z0-9]+)*$")
LANGUAGE_BLOCK = re.compile(r"^::: *(python|typescript) *\n(.*?)^::: *$\n?", re.MULTILINE | re.DOTALL)


@dataclass
class Command:
    """A command the learner types in the terminal for this task.

    The lab page never runs these: the instructions tell the learner what to
    type. ``scripts/run_lessons.py`` runs them to replay the lesson in CI, so
    they use non-interactive flags (``--require-approval never``, ``--force``).
    """

    run: dict[str, str]  # language -> shell command (a language may be missing)
    needs_aws: bool = True
    may_fail: bool = False  # e.g. a synth that's meant to show cdk-nag errors
    before: bool = False  # run before the task's solution is applied (e.g. `cdk init` needs an empty folder)

    def for_language(self, language: str) -> str:
        """The command for this language, or "" if this command is for the other language only."""
        return self.run.get(language, "").replace("{Language}", LANGUAGES[language]["suffix"])


@dataclass
class Task:
    id: str
    path: Path
    title: str
    kind: str
    files: dict[str, list[str]]
    commands: list[Command]
    optional: bool = False
    local_only: bool = False
    # Placeholders the learner must replace with their own values, and what the
    # lesson runner uses instead (e.g. {"your-github-name": "octocat"}).
    learner_values: dict[str, str] = field(default_factory=dict)

    @property
    def check_script(self) -> Path:
        return self.path / "check.py"

    def solution_dir(self, language: str) -> Path:
        return self.path / "solution" / language

    def solution_files(self, language: str) -> dict[str, str]:
        base = self.solution_dir(language)
        if not base.is_dir():
            return {}
        return {
            p.relative_to(base).as_posix(): p.read_text(encoding="utf-8")
            for p in sorted(base.rglob("*"))
            if p.is_file()
        }

    def instructions(self, language: str) -> str:
        """The task's markdown with only the chosen language's blocks kept."""
        text = (self.path / "instructions.md").read_text(encoding="utf-8")
        text = LANGUAGE_BLOCK.sub(lambda m: m.group(2) if m.group(1) == language else "", text)
        return text.replace("{Language}", LANGUAGES[language]["suffix"])


@dataclass
class Lesson:
    id: str
    path: Path
    number: int
    title: str
    track: str
    difficulty: str
    duration: str
    summary: str
    outcomes: list[str]
    services: list[str]
    source_labs: list[dict]
    status: str
    emoji: str = ""
    prerequisites: list[str] = field(default_factory=list)
    tasks: list[Task] = field(default_factory=list)
    # The CDK project's folder inside the learner's workspace. Empty: the workspace is the
    # project (copied from project/<language>). Set, e.g. "hello-cdk": the learner creates
    # it with `cdk init`, so the workspace starts empty and project/ is optional.
    project_folder: str = ""

    @property
    def readme(self) -> Path:
        return self.path / "README.md"

    def project_dir(self, language: str) -> Path:
        return self.path / "project" / language

    def task(self, task_id: str) -> Task:
        for task in self.tasks:
            if task.id == task_id:
                return task
        raise KeyError(task_id)


def lessons_root(root_dir: Path) -> Path:
    return Path(root_dir) / "lessons"


def load_task(path: Path) -> Task:
    meta = json.loads((path / "task.json").read_text(encoding="utf-8"))
    commands = []
    for c in meta.get("commands", []):
        # A command can be for one language only (an npm install the Python project doesn't need).
        run = (
            {lang: c["run"] for lang in LANGUAGES} if "run" in c else {lang: c[lang] for lang in LANGUAGES if lang in c}
        )
        commands.append(
            Command(
                run=run,
                needs_aws=c.get("needsAws", True),
                may_fail=c.get("mayFail", False),
                before=c.get("before", False),
            )
        )
    return Task(
        id=path.name,
        path=path,
        title=meta["title"],
        kind=meta.get("kind", "code"),
        files={lang: list(meta.get("files", {}).get(lang, [])) for lang in LANGUAGES},
        commands=commands,
        optional=meta.get("optional", False),
        local_only=meta.get("localOnly", False),
        learner_values=dict(meta.get("learnerValues", {})),
    )


def load_lesson(path: Path) -> Lesson:
    meta = json.loads((path / "lesson.json").read_text(encoding="utf-8"))
    missing = [key for key in LESSON_KEYS if key not in meta]
    if missing:
        raise ValueError(f"{path.name}/lesson.json is missing: {', '.join(missing)}")
    tasks_dir = path / "tasks"
    tasks = (
        [load_task(t) for t in sorted(tasks_dir.iterdir()) if (t / "task.json").is_file()] if tasks_dir.is_dir() else []
    )
    return Lesson(
        id=path.name,
        path=path,
        number=int(meta["number"]),
        title=meta["title"],
        track=meta["track"],
        difficulty=meta["difficulty"],
        duration=meta["duration"],
        summary=meta["summary"],
        outcomes=list(meta["outcomes"]),
        services=list(meta["services"]),
        source_labs=list(meta["sourceLabs"]),
        status=meta["status"],
        emoji=meta.get("emoji", ""),
        prerequisites=list(meta.get("prerequisites", [])),
        tasks=tasks,
        project_folder=meta.get("projectFolder", ""),
    )


def discover(root_dir: Path) -> list[Lesson]:
    """Every lesson under ``<root_dir>/lessons``, ordered by number."""
    base = lessons_root(root_dir)
    if not base.is_dir():
        return []
    found = [load_lesson(c) for c in sorted(base.iterdir()) if c.is_dir() and (c / "lesson.json").is_file()]
    return sorted(found, key=lambda lesson: lesson.number)


def problems(lesson: Lesson) -> list[str]:
    """What stops a lesson meeting the structural parts of the lesson standard."""
    found = []
    if not DIR_PATTERN.match(lesson.id):
        found.append(f"directory name '{lesson.id}' should look like '07-short-slug'")
    elif int(lesson.id[:2]) != lesson.number:
        found.append(f"directory prefix {lesson.id[:2]} doesn't match number {lesson.number}")
    if lesson.status not in STATUSES:
        found.append(f"status '{lesson.status}' should be one of {', '.join(STATUSES)}")
    if not lesson.readme.is_file():
        found.append("README.md is missing")
    if not lesson.source_labs or not all(lab.get("url", "").startswith("https://") for lab in lesson.source_labs):
        found.append("sourceLabs needs at least one entry with an https url")
    if lesson.project_folder and not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", lesson.project_folder):
        found.append(f"projectFolder '{lesson.project_folder}' should be lower-case words joined by hyphens")
    for language in LANGUAGES:
        if not lesson.project_folder and not (lesson.project_dir(language) / "cdk.json").is_file():
            found.append(f"project/{language}/cdk.json is missing")
    if not lesson.tasks:
        found.append("there are no tasks")
    for task in lesson.tasks:
        where = f"tasks/{task.id}"
        if not DIR_PATTERN.match(task.id):
            found.append(f"{where}: directory name should look like '03-short-slug'")
        if task.kind not in TASK_KINDS:
            found.append(f"{where}: kind '{task.kind}' should be one of {', '.join(TASK_KINDS)}")
        if not (task.path / "instructions.md").is_file():
            found.append(f"{where}: instructions.md is missing")
        elif re.search(r"^[ \t]+```", (task.path / "instructions.md").read_text(encoding="utf-8"), re.M):
            found.append(f"{where}: indented ``` code block; the lab page can't render it, so un-indent it")
        if not task.check_script.is_file():
            found.append(f"{where}: check.py is missing")
        for language in LANGUAGES:
            for name in task.files[language]:
                in_project = (lesson.project_dir(language) / name).is_file()
                in_a_solution = any((t.solution_dir(language) / name).is_file() for t in lesson.tasks)
                if not (in_project or in_a_solution):
                    found.append(f"{where}: {language} file '{name}' isn't in the project or any solution")
            if task.kind == "code" and not task.solution_files(language):
                found.append(f"{where}: code task has no {language} solution")
        if lesson.status == "ready":
            for path in task.path.rglob("*"):
                is_text = path.is_file() and path.suffix in {".md", ".json", ".py", ".ts"}
                if is_text and "TODO" in path.read_text("utf-8"):
                    found.append(f"{where}: {path.name} still has TODOs but the lesson is marked ready")
    return found
