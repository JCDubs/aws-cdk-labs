from portal import lessons

from .conftest import REPO_ROOT


def test_every_lesson_meets_the_standard():
    found = lessons.discover(REPO_ROOT)
    assert found, "expected at least one lesson"
    for lesson in found:
        assert lessons.problems(lesson) == [], lesson.id


def test_lessons_are_ordered_by_number():
    numbers = [lesson.number for lesson in lessons.discover(REPO_ROOT)]
    assert numbers == sorted(numbers)


def test_problems_reports_missing_notebook(tmp_path):
    lesson_dir = tmp_path / "lessons" / "01-example"
    lesson_dir.mkdir(parents=True)
    (lesson_dir / "lesson.json").write_text(
        '{"number": 1, "title": "t", "track": "x", "difficulty": "Beginner", "duration": "1h",'
        ' "summary": "s", "outcomes": [], "services": [], "sourceLabs": [{"title": "a", "url": "u"}],'
        ' "status": "draft"}'
    )
    (lesson_dir / "README.md").write_text("# t")
    found = lessons.problems(lessons.load_lesson(lesson_dir))
    assert "python.ipynb is missing" in found
    assert "typescript.ipynb is missing" in found
