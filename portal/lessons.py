"""Find the lessons on disk and read their metadata.

Every lesson is a directory under ``lessons/`` holding a ``lesson.json``, a
``README.md`` and one notebook per language. ``scripts/check_lessons.py`` and
the tests use the same functions, so the portal and CI agree on what a valid
lesson is.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

LANGUAGES = {
    "python": {"label": "Python", "kernel": "python3"},
    "typescript": {"label": "TypeScript", "kernel": "deno"},
}

REQUIRED_KEYS = (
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

STATUSES = ("draft", "ready")
LESSON_DIR_PATTERN = re.compile(r"^\d{2}-[a-z0-9]+(-[a-z0-9]+)*$")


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

    @property
    def readme(self) -> Path:
        return self.path / "README.md"

    def notebook(self, language: str) -> Path:
        return self.path / f"{language}.ipynb"

    def available_languages(self) -> list[str]:
        return [lang for lang in LANGUAGES if self.notebook(lang).is_file()]


def lessons_root(root_dir: Path) -> Path:
    return Path(root_dir) / "lessons"


def load_lesson(path: Path) -> Lesson:
    meta = json.loads((path / "lesson.json").read_text(encoding="utf-8"))
    missing = [key for key in REQUIRED_KEYS if key not in meta]
    if missing:
        raise ValueError(f"{path.name}/lesson.json is missing: {', '.join(missing)}")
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
    )


def discover(root_dir: Path) -> list[Lesson]:
    """Return every lesson under ``<root_dir>/lessons``, ordered by number."""
    base = lessons_root(root_dir)
    if not base.is_dir():
        return []
    lessons = [
        load_lesson(child) for child in sorted(base.iterdir()) if child.is_dir() and (child / "lesson.json").is_file()
    ]
    return sorted(lessons, key=lambda lesson: lesson.number)


def problems(lesson: Lesson) -> list[str]:
    """List what stops a lesson meeting the repo's lesson standard."""
    found = []
    if not LESSON_DIR_PATTERN.match(lesson.id):
        found.append(f"directory name '{lesson.id}' should look like '07-short-slug'")
    elif int(lesson.id[:2]) != lesson.number:
        found.append(f"directory prefix {lesson.id[:2]} doesn't match number {lesson.number}")
    if lesson.status not in STATUSES:
        found.append(f"status '{lesson.status}' should be one of {', '.join(STATUSES)}")
    if not lesson.readme.is_file():
        found.append("README.md is missing")
    for language, info in LANGUAGES.items():
        notebook = lesson.notebook(language)
        if not notebook.is_file():
            found.append(f"{notebook.name} is missing")
            continue
        kernel = json.loads(notebook.read_text(encoding="utf-8")).get("metadata", {})
        kernel_name = kernel.get("kernelspec", {}).get("name")
        if kernel_name != info["kernel"]:
            found.append(f"{notebook.name} should use the '{info['kernel']}' kernel, not '{kernel_name}'")
    if lesson.status == "ready":
        for path in [lesson.path / "lesson.json", lesson.readme, *map(lesson.notebook, LANGUAGES)]:
            if path.is_file() and "TODO" in path.read_text(encoding="utf-8"):
                found.append(f"{path.name} still has TODOs but the lesson is marked ready")
    if not lesson.source_labs or not all("url" in lab for lab in lesson.source_labs):
        found.append("sourceLabs needs at least one entry with a url")
    return found
