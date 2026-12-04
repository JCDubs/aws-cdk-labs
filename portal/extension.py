"""A Jupyter Server extension that serves the lessons web pages.

It adds three routes to the same server that runs JupyterLab, so there is one
port, one login token and one process:

- ``/labs``: the home page, listing every lesson and explaining the project
- ``/labs/lesson/<id>``: a lesson page, with its README and a choice of notebook
- ``/labs/static/...``: the pages' stylesheet

The "Open notebook" buttons link to ``/lab/tree/lessons/<id>/<language>.ipynb``,
which JupyterLab opens with the right kernel.
"""

from __future__ import annotations

import re
from pathlib import Path

import markdown
from jinja2 import Environment, FileSystemLoader, select_autoescape
from jupyter_server.base.handlers import JupyterHandler
from jupyter_server.utils import url_path_join
from tornado import web

from . import credentials, lessons

HERE = Path(__file__).parent
TEMPLATES = Environment(
    loader=FileSystemLoader(HERE / "templates"),
    autoescape=select_autoescape(["html"]),
)
RELATIVE_LINK = re.compile(r'(?P<attr>src|href)="(?!https?:|mailto:|#|/)(?P<path>[^"]+)"')


LEADING_H1 = re.compile(r"\A\s*# [^\n]*\n")


def render_readme(lesson: lessons.Lesson, base_url: str) -> str:
    # The page already shows the title, so drop the README's own H1.
    text = LEADING_H1.sub("", lesson.readme.read_text(encoding="utf-8"), count=1)
    html = markdown.markdown(
        text,
        extensions=["fenced_code", "tables", "toc", "sane_lists"],
    )

    # README links such as images/diagram.png or python.ipynb are relative to the
    # lesson directory, so point them at Jupyter's file and notebook routes.
    def rewrite(match: re.Match) -> str:
        path = match["path"]
        if path.startswith("../../README.md"):
            # The repo README's sections are on the home page too.
            anchor = path.partition("#")[2]
            target = url_path_join(base_url, "labs") + (f"#{anchor}" if anchor else "")
        elif path.endswith(".ipynb"):
            target = url_path_join(base_url, "lab/tree/lessons", lesson.id, path)
        else:
            target = url_path_join(base_url, "files/lessons", lesson.id, path)
        return f'{match["attr"]}="{target}"'

    return RELATIVE_LINK.sub(rewrite, html)


class PortalHandler(JupyterHandler):
    @property
    def repo_root(self) -> Path:
        return Path(self.settings["server_root_dir"]).expanduser()

    def render(self, template: str, **context) -> None:
        page = TEMPLATES.get_template(template).render(
            base_url=self.base_url,
            url=lambda *parts: url_path_join(self.base_url, *parts),
            languages=lessons.LANGUAGES,
            **context,
        )
        self.finish(page)


class HomeHandler(PortalHandler):
    @web.authenticated
    def get(self) -> None:
        all_lessons = lessons.discover(self.repo_root)
        tracks: dict[str, list[lessons.Lesson]] = {}
        for lesson in all_lessons:
            tracks.setdefault(lesson.track, []).append(lesson)
        self.render(
            "home.html",
            tracks=tracks,
            lesson_count=len(all_lessons),
            creds=credentials.summarise(),
        )


class LessonHandler(PortalHandler):
    @web.authenticated
    def get(self, lesson_id: str) -> None:
        path = lessons.lessons_root(self.repo_root) / lesson_id
        if not (path / "lesson.json").is_file():
            raise web.HTTPError(404, f"No lesson called {lesson_id}")
        lesson = lessons.load_lesson(path)
        self.render(
            "lesson.html",
            lesson=lesson,
            readme=render_readme(lesson, self.base_url) if lesson.readme.is_file() else "",
            creds=credentials.summarise(),
        )


def _jupyter_server_extension_points():
    return [{"module": "portal.extension"}]


def _load_jupyter_server_extension(serverapp) -> None:
    web_app = serverapp.web_app
    base = web_app.settings["base_url"]
    web_app.add_handlers(
        ".*$",
        [
            (url_path_join(base, "labs/?"), HomeHandler),
            (url_path_join(base, r"labs/lesson/([0-9a-z-]+)/?"), LessonHandler),
            (
                url_path_join(base, "labs/static/(.*)"),
                web.StaticFileHandler,
                {"path": str(HERE / "static")},
            ),
        ],
    )
    serverapp.log.info("Lessons portal available at %slabs", base)
