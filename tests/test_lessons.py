from pathlib import Path

from portal import lessons

ROOT = Path(__file__).resolve().parent.parent


def test_every_lesson_meets_the_standard():
    found = lessons.discover(ROOT)
    assert found, "no lessons found"
    for lesson in found:
        assert lessons.problems(lesson) == [], lesson.id


def test_lesson_zero_has_its_tasks_in_order():
    lesson = next(lesson for lesson in lessons.discover(ROOT) if lesson.number == 0)
    assert [task.id[:2] for task in lesson.tasks] == [f"{n:02d}" for n in range(1, len(lesson.tasks) + 1)]
    assert lesson.task("03-define-the-function").kind == "code"


def test_instructions_keep_only_the_chosen_language(tmp_path):
    (tmp_path / "task.json").write_text('{"title": "T"}')
    (tmp_path / "instructions.md").write_text("Intro\n::: python\nPY\n:::\n::: typescript\nTS\n:::\nEnd\n")
    task = lessons.load_task(tmp_path)
    assert task.instructions("python") == "Intro\nPY\nEnd\n"
    assert task.instructions("typescript") == "Intro\nTS\nEnd\n"


def test_action_arguments_name_the_language():
    action = lessons.Action(id="deploy", label="Deploy", command="cdk", args=["deploy", "HelloCdk-{Language}"])
    assert action.resolved_args("python") == ["deploy", "HelloCdk-Python"]
    assert action.resolved_args("typescript") == ["deploy", "HelloCdk-TypeScript"]
