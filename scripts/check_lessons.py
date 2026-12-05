"""Check every lesson meets the structural parts of docs/lesson-standard.md.

uv run python scripts/check_lessons.py
"""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from portal import lessons  # noqa: E402


def main() -> int:
    all_lessons = lessons.discover(REPO_ROOT)
    failures = 0
    numbers: dict[int, str] = {}
    for lesson in all_lessons:
        found = lessons.problems(lesson)
        if lesson.number in numbers:
            found.append(f"number {lesson.number} is also used by {numbers[lesson.number]}")
        numbers[lesson.number] = lesson.id
        print(f"{'ok  ' if not found else 'FAIL'} {lesson.id}")
        for problem in found:
            print(f"     - {problem}")
        failures += bool(found)
    orphans = (
        [p.name for p in lessons.lessons_root(REPO_ROOT).iterdir() if p.is_dir() and not (p / "lesson.json").exists()]
        if lessons.lessons_root(REPO_ROOT).is_dir()
        else []
    )
    for orphan in orphans:
        print(f"FAIL {orphan}\n     - lesson.json is missing")
    failures += len(orphans)
    print(f"{len(all_lessons)} lessons checked, {failures} with problems")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
