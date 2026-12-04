"""Check every lesson meets the structural parts of docs/lesson-standard.md.

uv run python scripts/check_lessons.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from portal import lessons  # noqa: E402

REQUIRED_TAG_FOR = ("labkit.cdk(", "cdkCli(", "whoami(")


def notebook_problems(path: Path) -> list[str]:
    found = []
    nb = json.loads(path.read_text(encoding="utf-8"))
    for index, cell in enumerate(nb.get("cells", []), start=1):
        if cell.get("cell_type") != "code":
            continue
        if cell.get("outputs") or cell.get("execution_count"):
            found.append(f"{path.name} cell {index} has outputs; clear them before committing")
        source = "".join(cell.get("source", []))
        tags = set(cell.get("metadata", {}).get("tags", []))
        calls_aws = any(call in source for call in REQUIRED_TAG_FOR)
        # Defining helpers is fine; calling the CLI or STS needs AWS.
        defines_only = source.lstrip().startswith(("def ", "async function", "function", "class "))
        if calls_aws and not defines_only and "needs-aws" not in tags:
            found.append(f"{path.name} cell {index} calls AWS but isn't tagged needs-aws")
    return found


def main() -> int:
    all_lessons = lessons.discover(REPO_ROOT)
    failures = 0
    numbers: dict[int, str] = {}
    for lesson in all_lessons:
        found = lessons.problems(lesson)
        for language in lessons.LANGUAGES:
            if lesson.notebook(language).is_file():
                found += notebook_problems(lesson.notebook(language))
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
