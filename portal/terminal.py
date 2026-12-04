"""A real shell for the lab page's terminal, on a pseudo-terminal (PTY).

The browser runs xterm.js and talks to this over a WebSocket. The shell starts in
the learner's workspace with the repo's tools on PATH (the CDK CLI, Deno, the
venv's Python), so `cdk synth` or `pytest` work exactly as they would in any
terminal. POSIX uses the standard library's PTY support; Windows uses pywinpty
(ConPTY), as Jupyter's terminals do.
"""

from __future__ import annotations

import asyncio
import codecs
import contextlib
import os
import shutil
import sys
import threading
from pathlib import Path

if sys.platform == "win32":  # pragma: no cover - exercised on Windows only
    from winpty import PtyProcess
else:
    import fcntl
    import signal
    import struct
    import subprocess
    import termios

    # Runs in the child: make the PTY its controlling terminal, then become the shell.
    # (subprocess's C launcher is safe in a threaded server; pty.fork() isn't.)
    _ATTACH = (
        "import fcntl, os, sys, termios; fcntl.ioctl(0, termios.TIOCSCTTY, 0); os.execvp(sys.argv[1], sys.argv[1:])"
    )

    class PtyProcess:
        """Just enough of ptyprocess's interface, without forking a threaded process."""

        def __init__(self, process: subprocess.Popen, fd: int):
            self.proc = process
            self.fd = fd

        @classmethod
        def spawn(cls, argv: list[str], cwd: str, env: dict[str, str], dimensions: tuple[int, int]):
            master, slave = os.openpty()
            fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", dimensions[0], dimensions[1], 0, 0))
            process = subprocess.Popen(
                [sys.executable, "-c", _ATTACH, *argv],
                stdin=slave,
                stdout=slave,
                stderr=slave,
                cwd=cwd,
                env=env,
                start_new_session=True,
                close_fds=True,
            )
            os.close(slave)
            return cls(process, master)

        def read(self, size: int) -> bytes:
            data = os.read(self.fd, size)  # raises OSError (EIO) once the shell has gone
            if not data:
                raise EOFError
            return data

        def write(self, data: bytes) -> None:
            os.write(self.fd, data)

        def setwinsize(self, rows: int, cols: int) -> None:
            fcntl.ioctl(self.fd, termios.TIOCSWINSZ, struct.pack("HHHH", rows, cols, 0, 0))

        def isalive(self) -> bool:
            return self.proc.poll() is None

        def terminate(self, force: bool = False) -> None:
            with contextlib.suppress(ProcessLookupError):
                os.killpg(self.proc.pid, signal.SIGKILL if force else signal.SIGHUP)
            self.proc.wait(timeout=5)
            os.close(self.fd)


def shell_command(label: str) -> tuple[list[str], dict[str, str]]:
    """The shell to start, and prompt settings that name the lesson's language."""
    if sys.platform == "win32":  # pragma: no cover
        shell = shutil.which("pwsh") or shutil.which("powershell") or "cmd.exe"
        return [shell, "-NoLogo"] if "powershell" in shell.lower() or "pwsh" in shell.lower() else [shell], {}
    bash = shutil.which("bash")
    if bash:
        # No rc files: a learner's own PATH tweaks (nvm, pyenv) could hide the repo's pinned tools.
        prompt = f"\\[\\e[1;32m\\]{label}\\[\\e[0m\\]:\\[\\e[1;34m\\]\\W\\[\\e[0m\\]$ "
        return [bash, "--noprofile", "--norc", "-i"], {"PS1": prompt}
    return [shutil.which("sh") or "/bin/sh", "-i"], {"PS1": f"{label}$ "}


class Terminal:
    def __init__(self, cwd: Path, env: dict[str, str], label: str, cols: int = 100, rows: int = 24):
        argv, extra = shell_command(label)
        env = {**env, **extra, "TERM": "xterm-256color"}
        env.pop("NO_COLOR", None)
        env.pop("FORCE_COLOR", None)
        self.process = PtyProcess.spawn(argv, cwd=str(cwd), env=env, dimensions=(rows, cols))
        self.output: asyncio.Queue[str | None] = asyncio.Queue()
        self.loop = asyncio.get_running_loop()
        self.reader = threading.Thread(target=self._read, daemon=True)
        self.reader.start()

    def _read(self) -> None:
        decoder = None
        while True:
            try:
                chunk = self.process.read(4096)
            except (EOFError, OSError):
                break
            if isinstance(chunk, bytes):
                if decoder is None:
                    decoder = codecs.getincrementaldecoder("utf-8")(errors="replace")
                chunk = decoder.decode(chunk)
            if chunk:
                self.loop.call_soon_threadsafe(self.output.put_nowait, chunk)
        self.loop.call_soon_threadsafe(self.output.put_nowait, None)

    def write(self, data: str) -> None:
        if self.process.isalive():
            self.process.write(data.encode() if sys.platform != "win32" else data)

    def resize(self, cols: int, rows: int) -> None:
        if self.process.isalive() and 0 < cols < 1000 and 0 < rows < 1000:
            self.process.setwinsize(rows, cols)

    def close(self) -> None:
        with contextlib.suppress(Exception):  # the shell may already have gone
            self.process.terminate(force=True)


def environment_label(lesson_id: str, language: str) -> str:
    return f"{lesson_id[:2]}-{language}"


__all__ = ["Terminal", "environment_label"]
