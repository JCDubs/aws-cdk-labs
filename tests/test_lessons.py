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
    assert lesson.project_folder == "hello-cdk"
    assert "cdk init" in lesson.task("02-create-the-project").instructions("python")


def test_instructions_keep_only_the_chosen_language(tmp_path):
    (tmp_path / "task.json").write_text('{"title": "T"}')
    (tmp_path / "instructions.md").write_text("Intro\n::: python\nPY\n:::\n::: typescript\nTS\n:::\nEnd\n")
    task = lessons.load_task(tmp_path)
    assert task.instructions("python") == "Intro\nPY\nEnd\n"
    assert task.instructions("typescript") == "Intro\nTS\nEnd\n"


def test_commands_name_the_language(tmp_path):
    (tmp_path / "task.json").write_text(
        '{"title": "T", "commands": [{"run": "cdk deploy HelloCdk-{Language}"},'
        ' {"python": "python -m pytest", "typescript": "deno test -A test/", "needsAws": false}]}'
    )
    (tmp_path / "instructions.md").write_text("Run `cdk deploy HelloCdk-{Language}`.\n")
    task = lessons.load_task(tmp_path)
    assert task.commands[0].for_language("typescript") == "cdk deploy HelloCdk-TypeScript"
    assert task.commands[1].for_language("python") == "python -m pytest" and not task.commands[1].needs_aws
    assert task.instructions("python") == "Run `cdk deploy HelloCdk-Python`.\n"


def test_a_command_can_be_for_one_language(tmp_path):
    (tmp_path / "task.json").write_text('{"title": "T", "commands": [{"typescript": "npm install esbuild"}]}')
    (tmp_path / "instructions.md").write_text("Install it.\n")
    task = lessons.load_task(tmp_path)
    assert task.commands[0].for_language("typescript") == "npm install esbuild"
    assert task.commands[0].for_language("python") == ""
