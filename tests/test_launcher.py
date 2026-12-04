"""Start the real launcher and check the browser lands on the lessons home page."""

import os
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request

from .conftest import REPO_ROOT


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def test_root_url_opens_the_lessons_home_page():
    port = free_port()
    env = {**os.environ, "JUPYTER_TOKEN": "test-token", "NO_PROXY": "*", "no_proxy": "*"}
    command = [sys.executable, "-m", "portal.launcher", "--no-browser", "--skip-aws-check", f"--port={port}"]
    if hasattr(os, "geteuid") and os.geteuid() == 0:
        command.append("--allow-root")
    server = subprocess.Popen(command, cwd=REPO_ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect)
    try:
        deadline = time.monotonic() + 60
        while True:
            try:
                opener.open(f"http://127.0.0.1:{port}/?token=test-token", timeout=5)
                raise AssertionError("expected a redirect from /")
            except urllib.error.HTTPError as response:
                if response.code in (301, 302):
                    assert response.headers["Location"].split("?")[0].endswith("/labs")
                    return
                raise
            except (urllib.error.URLError, ConnectionError):
                if time.monotonic() > deadline or server.poll() is not None:
                    raise
                time.sleep(0.5)
    finally:
        server.terminate()
        server.wait(timeout=20)
