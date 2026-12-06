import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from starlette.testclient import TestClient

from portal.server import COOKIE, create_app, overview_markdown

ROOT = Path(__file__).resolve().parent.parent
# A tiny lesson with a starter project, so these tests stay fast and offline.
FIXTURES = ROOT / "tests" / "fixtures"
LESSON = "90-fixture"
API = f"/api/lessons/{LESSON}"
BASE = "http://127.0.0.1:8899"
# The test client sends Host: testserver on WebSockets unless told otherwise.
WS_HEADERS = {"origin": BASE, "host": "127.0.0.1:8899"}


@pytest.fixture
def workspaces():
    # Inside the repo, so lesson projects resolve packages the way they do for learners.
    path = ROOT / "workspace" / ".test-server"
    shutil.rmtree(path, ignore_errors=True)
    yield path
    shutil.rmtree(path, ignore_errors=True)


@pytest.fixture
def anonymous(workspaces):
    return TestClient(create_app(token="secret", port=8899, root=FIXTURES, workspaces=workspaces), base_url=BASE)


@pytest.fixture
def client(anonymous):
    anonymous.cookies.set(COOKIE, "secret")
    return anonymous


def test_needs_the_session_cookie(anonymous):
    assert anonymous.get("/").status_code == 403
    assert anonymous.get(f"{API}/state?language=python").status_code == 403


def test_token_link_sets_the_cookie_and_redirects(anonymous):
    response = anonymous.get("/?token=secret", follow_redirects=False)
    assert response.status_code == 303
    assert response.headers["location"] == "/"
    cookie = response.headers["set-cookie"]
    assert "HttpOnly" in cookie and "SameSite=strict" in cookie
    assert anonymous.get("/").status_code == 200


def test_wrong_token_is_refused(anonymous):
    assert anonymous.get("/?token=nope", follow_redirects=False).status_code == 403


def test_other_hosts_are_refused(client):
    assert client.get("/", headers={"host": "evil.example:8899"}).status_code == 400


def test_overview_keeps_the_readme_sections_learners_need():
    readme = """# Lesson 9: Title

Intro that repeats the summary.

## What you'll build

A [queue](https://example.com/sqs) and [more](../../README.md#before-you-start).

## Run it

./start.sh

## Cost and clean-up

Cheap.
"""
    text = overview_markdown(readme)
    assert "Lesson 9" not in text and "Intro" not in text and "start.sh" not in text
    assert "## What you'll build" in text and "## Cost and clean-up" in text
    assert "[queue](https://example.com/sqs)" in text and "and more." in text


def test_home_and_lab_pages(client):
    assert f"/lesson/{LESSON}" in client.get("/").text
    page = client.get(f"/lesson/{LESSON}")
    assert page.status_code == 200 and 'id="editor"' in page.text and 'id="check"' in page.text
    # The left pane opens on the overview, with a Start button and the explorer beside it.
    assert 'id="overview"' in page.text and 'id="start"' in page.text and 'id="tree"' in page.text
    assert client.get("/lesson/99-nothing").status_code == 404


def test_state_lists_tasks_and_files(client):
    state = client.get(f"{API}/state?language=python").json()
    assert "fixture/fixture_stack.py" in state["files"]
    assert state["tasks"][0]["id"].startswith("01-")
    assert not any(task["done"] for task in state["tasks"])


def test_instructions_are_rendered_for_one_language(client):
    html = client.get(f"{API}/tasks/01-add-a-queue?language=typescript").json()["html"]
    assert "bin/app.ts" in html and "fixture_stack.py" not in html


def test_files_round_trip(client):
    path = "fixture/fixture_stack.py"
    client.get(f"{API}/state?language=python")
    assert client.put(f"{API}/file?language=python&path={path}", json={"content": "# mine\n"}).status_code == 200
    assert client.get(f"{API}/file?language=python&path={path}").json()["content"] == "# mine\n"
    client.post(f"{API}/reset?language=python")
    assert "# mine" not in client.get(f"{API}/file?language=python&path={path}").json()["content"]


def test_a_web_page_can_be_edited(client):
    path = "fixture/frontend/index.html"
    client.get(f"{API}/state?language=python")
    assert client.put(f"{API}/file?language=python&path={path}", json={"content": "<p>hi</p>\n"}).status_code == 200
    assert client.get(f"{API}/file?language=python&path={path}").json()["content"] == "<p>hi</p>\n"


@pytest.mark.parametrize("path", ["../../../pyproject.toml", "/etc/passwd.txt", "cdk.out/x.json", "app.sh"])
def test_files_outside_the_project_are_refused(client, path):
    client.get(f"{API}/state?language=python")
    assert client.get(f"{API}/file?language=python", params={"path": path}).status_code == 400
    assert client.put(f"{API}/file?language=python", params={"path": path}, json={"content": "x"}).status_code == 400


def test_unknown_language_and_task(client):
    assert client.get(f"{API}/state?language=cobol").status_code == 404
    assert client.get(f"{API}/tasks/99-nope?language=python").status_code == 404


def test_check_fails_on_the_starter_then_passes_with_the_solution(client):
    task = "01-add-a-queue"
    output = client.post(f"{API}/tasks/{task}/check?language=python").text
    assert '##LABS-RESULT## {"passed": false' in output
    for path, content in client.get(f"{API}/tasks/{task}/solution?language=python").json()["files"].items():
        client.put(f"{API}/file?language=python", params={"path": path}, json={"content": content})
    output = client.post(f"{API}/tasks/{task}/check?language=python").text
    assert "Run `cdk synth` in the terminal first" in output  # the learner must type it themselves
    workspace = ROOT / "workspace" / ".test-server" / LESSON / "python"
    env = {
        **os.environ,
        "PATH": os.pathsep.join(
            [str(ROOT / "node_modules" / ".bin"), str(Path(sys.executable).parent), os.environ["PATH"]]
        ),
    }
    subprocess.run(["cdk", "synth", "--quiet"], cwd=workspace, env=env, check=True, capture_output=True)
    output = client.post(f"{API}/tasks/{task}/check?language=python").text
    assert '##LABS-RESULT## {"passed": true' in output
    assert output.rstrip().endswith("##LABS-EXIT## 0")
    done = {t["id"]: t["done"] for t in client.get(f"{API}/state?language=python").json()["tasks"]}
    assert done[task] is True


def test_check_runs_against_the_chosen_language(client):
    output = client.post(f"{API}/tasks/01-add-a-queue/check?language=typescript").text
    assert output.startswith("Checking your TypeScript project in workspace/")
    assert "npx tsx bin/app.ts" in output.splitlines()[0]


def test_terminal_is_a_shell_in_the_workspace(client):
    url = f"{API}/terminal?language=python"
    with client.websocket_connect(url, headers=WS_HEADERS) as ws:
        ws.send_json({"type": "resize", "cols": 120, "rows": 30})
        ws.send_json({"type": "input", "data": "echo lab-$((40+2)) && ls fixture\r"})
        seen = ""
        while "lab-42" not in seen or "fixture_stack.py" not in seen:
            seen += ws.receive_text()
        ws.send_json({"type": "input", "data": "exit\r"})


@pytest.mark.parametrize("origin", ["http://evil.example", None])
def test_terminal_refuses_other_origins(client, origin):
    from starlette.websockets import WebSocketDisconnect

    headers = {"host": "127.0.0.1:8899", **({"origin": origin} if origin else {})}
    with (
        pytest.raises(WebSocketDisconnect),
        client.websocket_connect(f"{API}/terminal?language=python", headers=headers),
    ):
        pass


def test_terminal_needs_the_cookie(anonymous):
    from starlette.websockets import WebSocketDisconnect

    with (
        pytest.raises(WebSocketDisconnect),
        anonymous.websocket_connect(f"{API}/terminal?language=python", headers=WS_HEADERS),
    ):
        pass


def test_lessons_and_labkit_can_come_from_downloaded_content(tmp_path):
    # The desktop app points LABS_CONTENT_DIR at lessons it downloaded from GitHub.
    content = tmp_path / "content"
    shutil.copytree(FIXTURES / "lessons", content / "lessons")
    script = (
        "from starlette.testclient import TestClient\n"
        "from portal.server import create_app\n"
        "from portal.workspace import CONTENT_ROOT\n"
        "client = TestClient(create_app(token='t', port=8899), base_url='http://127.0.0.1:8899')\n"
        "client.get('/?token=t')\n"
        "print(CONTENT_ROOT.name, '90-fixture' in client.get('/').text)\n"
    )
    env = {**os.environ, "LABS_CONTENT_DIR": str(content)}
    out = subprocess.run([sys.executable, "-c", script], cwd=ROOT, env=env, capture_output=True, text=True, check=True)
    assert out.stdout.split() == ["content", "True"]
