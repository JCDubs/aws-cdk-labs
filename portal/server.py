"""The local lessons web app: home page, lab page and the API behind them.

Security model: it binds to 127.0.0.1 only and every request needs a session
cookie that the launcher's one-time ``?token=`` link sets. The cookie is
``SameSite=Strict``, so other websites can't drive the API (which runs code),
and the Host header must be localhost, which blocks DNS rebinding.
"""

from __future__ import annotations

import asyncio
import hmac
import json
import os
import re
import secrets
from pathlib import Path

import markdown
from jinja2 import Environment, FileSystemLoader, select_autoescape
from starlette.applications import Starlette
from starlette.middleware import Middleware
from starlette.requests import HTTPConnection, Request
from starlette.responses import HTMLResponse, JSONResponse, PlainTextResponse, RedirectResponse, StreamingResponse
from starlette.routing import Mount, Route, WebSocketRoute
from starlette.staticfiles import StaticFiles
from starlette.websockets import WebSocket, WebSocketClose, WebSocketDisconnect

from . import credentials, lessons
from .terminal import Terminal
from .workspace import CONTENT_ROOT, REPO_ROOT, WORKSPACES, Workspace, WorkspaceError, stream

HERE = Path(__file__).parent
COOKIE = "labs_session"
RESULT_MARKER = "##LABS-RESULT##"
TEMPLATES = Environment(loader=FileSystemLoader(HERE / "templates"), autoescape=select_autoescape(["html"]))
MARKDOWN_EXTENSIONS = ["fenced_code", "tables", "sane_lists", "md_in_html"]


def render_markdown(text: str) -> str:
    return markdown.markdown(text, extensions=MARKDOWN_EXTENSIONS)


# README sections the lab page leaves out: how to run the site, and the task
# table, which the task strip already shows.
OVERVIEW_SKIP = {"run it", "how the lesson is laid out"}
RELATIVE_LINK = re.compile(r"\[([^\]]+)\]\((?!https?:|mailto:)[^)]*\)")


def overview_markdown(readme: str) -> str:
    """The lesson README for the lab's welcome pane, from its first section on."""
    kept, skipping = [], True  # the intro repeats the lesson summary
    for line in readme.splitlines():
        if line.startswith("## "):
            skipping = line[3:].strip().lower() in OVERVIEW_SKIP
        if not skipping:
            kept.append(line)
    # Links into the repo don't resolve inside the lab page, so keep their text only.
    return RELATIVE_LINK.sub(r"\1", "\n".join(kept)).strip()


class Guard:
    """Pure ASGI middleware, so it covers the terminal's WebSocket as well as HTTP."""

    def __init__(self, app, token: str, port_hosts: set[str]):
        self.app = app
        self.token = token
        self.hosts = port_hosts

    async def __call__(self, scope, receive, send):
        if scope["type"] not in ("http", "websocket"):
            return await self.app(scope, receive, send)
        conn = HTTPConnection(scope)
        refusal = self.refusal(conn, scope["type"])
        if refusal is None:
            return await self.app(scope, receive, send)
        if scope["type"] == "websocket":
            return await WebSocketClose(code=1008)(scope, receive, send)
        return await refusal(scope, receive, send)

    def refusal(self, conn: HTTPConnection, kind: str):
        host = conn.headers.get("host", "")
        if self.hosts and host not in self.hosts:
            return PlainTextResponse("Unexpected host", status_code=400)
        # Browsers can send cookies on cross-site WebSockets; a page can't fake its Origin.
        if kind == "websocket" and self.hosts and conn.headers.get("origin") not in {f"http://{h}" for h in self.hosts}:
            return PlainTextResponse("Unexpected origin", status_code=403)
        offered = conn.query_params.get("token")
        if offered is not None and kind == "http":
            if not hmac.compare_digest(offered, self.token):
                return PlainTextResponse("That link has an old token. Use the link the start script printed.", 403)
            response = RedirectResponse(conn.url.path, status_code=303)
            response.set_cookie(COOKIE, self.token, httponly=True, samesite="strict")
            return response
        if not hmac.compare_digest(conn.cookies.get(COOKIE, ""), self.token):
            return PlainTextResponse(
                "Open the lessons with the link the start script printed in your terminal.", status_code=403
            )
        return None


class Portal:
    def __init__(self, root: Path = REPO_ROOT, workspaces: Path = WORKSPACES):
        self.root = root
        self.workspaces = workspaces
        self.locks: dict[tuple[str, str], asyncio.Lock] = {}

    # Helpers

    def lesson(self, request: Request) -> lessons.Lesson:
        lesson_id = request.path_params["lesson"]
        path = lessons.lessons_root(self.root) / lesson_id
        if not lessons.DIR_PATTERN.match(lesson_id) or not (path / "lesson.json").is_file():
            raise LookupError(f"No lesson called {lesson_id}")
        return lessons.load_lesson(path)

    def language(self, request: Request) -> str:
        language = request.query_params.get("language", "python")
        if language not in lessons.LANGUAGES:
            raise LookupError(f"Unknown language {language}")
        return language

    def workspace(self, request: Request) -> Workspace:
        return Workspace(self.lesson(request), self.language(request), self.workspaces).ensure()

    def task(self, request: Request) -> lessons.Task:
        try:
            return self.lesson(request).task(request.path_params["task"])
        except KeyError:
            raise LookupError(f"No task called {request.path_params['task']}") from None

    def lock(self, workspace: Workspace) -> asyncio.Lock:
        return self.locks.setdefault((workspace.lesson.id, workspace.language), asyncio.Lock())

    # Pages

    async def home(self, request: Request):
        all_lessons = lessons.discover(self.root)
        tracks: dict[str, list[lessons.Lesson]] = {}
        for lesson in all_lessons:
            tracks.setdefault(lesson.track, []).append(lesson)
        page = TEMPLATES.get_template("home.html").render(
            tracks=tracks,
            lesson_count=len(all_lessons),
            creds=credentials.summarise(),
            desktop=os.environ.get("LABS_APP") == "desktop",
        )
        return HTMLResponse(page)

    async def lesson_page(self, request: Request):
        lesson = self.lesson(request)
        config = {
            "lesson": lesson.id,
            "languages": {key: value["label"] for key, value in lessons.LANGUAGES.items()},
            "editorLanguages": {key: value["editor"] for key, value in lessons.LANGUAGES.items()},
        }
        page = TEMPLATES.get_template("lesson.html").render(
            lesson=lesson,
            config=json.dumps(config),
            creds=credentials.summarise(),
            desktop=os.environ.get("LABS_APP") == "desktop",
            overview=render_markdown(overview_markdown(lesson.readme.read_text(encoding="utf-8"))),
        )
        return HTMLResponse(page)

    # API

    async def state(self, request: Request):
        workspace = self.workspace(request)
        progress = workspace.progress()
        return JSONResponse(
            {
                "files": workspace.files(),
                "tasks": [
                    {
                        "id": task.id,
                        "title": task.title,
                        "kind": task.kind,
                        "optional": task.optional,
                        "localOnly": task.local_only,
                        "files": task.files[workspace.language],
                        "done": bool(progress.get(task.id)),
                        "hasSolution": bool(task.solution_files(workspace.language)),
                    }
                    for task in workspace.lesson.tasks
                ],
            }
        )

    async def instructions(self, request: Request):
        task = self.task(request)
        return JSONResponse({"html": render_markdown(task.instructions(self.language(request)))})

    async def read_file(self, request: Request):
        workspace = self.workspace(request)
        return JSONResponse({"content": workspace.read(request.query_params["path"])})

    async def write_file(self, request: Request):
        workspace = self.workspace(request)
        body = await request.json()
        workspace.write(request.query_params["path"], str(body["content"]))
        return JSONResponse({"saved": True})

    async def solution(self, request: Request):
        task = self.task(request)
        return JSONResponse({"files": task.solution_files(self.language(request))})

    async def reset(self, request: Request):
        workspace = self.workspace(request)
        async with self.lock(workspace):
            workspace.reset()
        return JSONResponse({"reset": True})

    async def terminal(self, websocket: WebSocket):
        """A shell in the learner's workspace. Messages in: {"type": "input" | "resize", ...}; out: text."""
        try:
            workspace = self.workspace(websocket)
        except (LookupError, WorkspaceError):
            await websocket.close(code=1008)
            return
        await websocket.accept()
        cols = int(websocket.query_params.get("cols", 100))
        rows = int(websocket.query_params.get("rows", 24))
        language = lessons.LANGUAGES[workspace.language]["label"]
        cwd = workspace.project if workspace.project.is_dir() else workspace.path
        term = Terminal(cwd, workspace.environment(), f"lesson-{workspace.lesson.id[:2]}", cols=cols, rows=rows)
        await websocket.send_text(
            f"\x1b[2mA terminal in your {language} project. Type the commands the instructions give you.\x1b[0m\r\n"
        )

        async def pump():
            while (chunk := await term.output.get()) is not None:
                await websocket.send_text(chunk)
            await websocket.close()

        sender = asyncio.create_task(pump())
        try:
            while True:
                message = json.loads(await websocket.receive_text())
                if message.get("type") == "input":
                    term.write(str(message.get("data", "")))
                elif message.get("type") == "resize":
                    term.resize(int(message.get("cols", 0)), int(message.get("rows", 0)))
        except (WebSocketDisconnect, RuntimeError, ValueError):
            pass
        finally:
            term.close()
            sender.cancel()

    async def check(self, request: Request):
        workspace = self.workspace(request)
        task = self.task(request)

        def on_result(line: str) -> None:
            result = json.loads(line.removeprefix(RESULT_MARKER))
            workspace.mark(task.id, bool(result.get("passed")))

        return self._stream(
            workspace, workspace.check_command(task), on_result=on_result, title=workspace.check_title()
        )

    def _stream(self, workspace: Workspace, command: list[str], on_result=None, title: str | None = None):
        lock = self.lock(workspace)
        if lock.locked():
            return PlainTextResponse("Something is already running for this lesson. Wait for it to finish.", 409)

        async def body():
            async with lock:
                async for line in stream(command, workspace.path, workspace.environment(), title=title):
                    if line.startswith(RESULT_MARKER) and on_result:
                        on_result(line)
                    yield line

        return StreamingResponse(body(), media_type="text/plain; charset=utf-8")


def create_app(
    token: str | None = None, port: int | None = None, root: Path = REPO_ROOT, workspaces: Path = WORKSPACES
):
    token = token or os.environ.get("LABS_TOKEN") or secrets.token_urlsafe(24)
    # Lessons come from downloaded content when the desktop app provides it; the
    # editor files always come from the installed copy.
    portal = Portal(CONTENT_ROOT if root == REPO_ROOT else root, workspaces)
    hosts = {f"127.0.0.1:{port}", f"localhost:{port}"} if port else set()

    def guarded(handler):
        async def wrapped(request: Request):
            try:
                return await handler(request)
            except LookupError as error:
                return JSONResponse({"error": str(error)}, status_code=404)
            except WorkspaceError as error:
                return JSONResponse({"error": str(error)}, status_code=400)

        return wrapped

    api = "/api/lessons/{lesson}"
    # The editor and terminal libraries: node_modules in the repo, vendor/ in the desktop app.
    vendor = root / "vendor" if (root / "vendor").is_dir() else root / "node_modules"
    routes = [
        Route("/", guarded(portal.home)),
        Route("/lesson/{lesson}", guarded(portal.lesson_page)),
        Route(f"{api}/state", guarded(portal.state)),
        Route(f"{api}/file", guarded(portal.read_file), methods=["GET"]),
        Route(f"{api}/file", guarded(portal.write_file), methods=["PUT"]),
        Route(f"{api}/reset", guarded(portal.reset), methods=["POST"]),
        Route(f"{api}/tasks/{{task}}", guarded(portal.instructions)),
        Route(f"{api}/tasks/{{task}}/solution", guarded(portal.solution)),
        Route(f"{api}/tasks/{{task}}/check", guarded(portal.check), methods=["POST"]),
        WebSocketRoute(f"{api}/terminal", portal.terminal),
        Mount("/static", StaticFiles(directory=HERE / "static"), name="static"),
        Mount("/vendor/xterm", StaticFiles(directory=vendor / "@xterm", check_dir=False)),
        Mount("/vendor/monaco", StaticFiles(directory=vendor / "monaco-editor" / "min", check_dir=False)),
    ]
    app = Starlette(routes=routes, middleware=[Middleware(Guard, token=token, port_hosts=hosts)])
    app.state.token = token
    return app
