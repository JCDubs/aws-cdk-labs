"""Helpers for the hidden checks behind each task's Check button.

A task's ``check.py`` looks like this:

    from labkit.checks import fail, run

    @run
    def check(ctx):
        app = ctx.synth()
        functions = app.resources("AWS::Lambda::Function")
        if not functions:
            fail("There's no Lambda function in your stack yet. Add one in hello_cdk_stack.py.")
        return "Your stack has a Lambda function."

``run`` prints the result as the last line of output, which the portal turns
into a tick (or a message saying what's missing). Checks inspect what the
learner's code *produces* (the synthesised CloudFormation, the deployed stack,
the live URL), so one check works for both languages.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import traceback
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
RESULT_MARKER = "##LABS-RESULT##"
SUFFIXES = {"python": "Python", "typescript": "TypeScript"}


class OfflineStop(Exception):
    """Raised instead of calling AWS when scripts/run_lessons.py runs checks offline."""


class CheckFailed(Exception):
    """Raised with a message that tells the learner what to fix."""


def fail(message: str) -> None:
    raise CheckFailed(message)


def cdk_cli() -> str:
    """The repo's pinned CDK CLI, or the one on PATH (the desktop app installs its own)."""
    name = "cdk.cmd" if os.name == "nt" else "cdk"
    pinned = REPO_ROOT / "node_modules" / ".bin" / name
    return str(pinned) if pinned.exists() else shutil.which("cdk") or name


@dataclass
class Synth:
    ok: bool
    output: str
    outdir: Path

    def templates(self) -> dict[str, dict]:
        found = {}
        for path in sorted(self.outdir.glob("*.template.json")):
            found[path.name.removesuffix(".template.json")] = json.loads(path.read_text(encoding="utf-8"))
        return found

    def template(self, stack: str) -> dict:
        templates = self.templates()
        if stack not in templates:
            names = ", ".join(templates) or "none"
            fail(f"Expected a stack called {stack}, but the app made: {names}. Check the name in your app file.")
        return templates[stack]

    def resources(self, resource_type: str, stack: str | None = None) -> dict[str, dict]:
        """Resources of one type, keyed by logical ID, from one stack or all of them."""
        stacks = [self.template(stack)] if stack else list(self.templates().values())
        return {
            logical_id: resource
            for template in stacks
            for logical_id, resource in template.get("Resources", {}).items()
            if resource.get("Type") == resource_type
        }

    def state_machines(self, stack: str) -> dict[str, dict]:
        """Each Step Functions state machine's definition, parsed, keyed by logical ID.

        CloudFormation fills in names and ARNs (``Ref``, ``Fn::GetAtt``) at deploy time, so
        they appear here as the placeholder ``<token>``.
        """
        definitions = {}
        for logical_id, resource in self.resources("AWS::StepFunctions::StateMachine", stack=stack).items():
            body = resource["Properties"].get("DefinitionString", "{}")
            if isinstance(body, dict) and "Fn::Join" in body:
                separator, parts = body["Fn::Join"]
                body = separator.join(part if isinstance(part, str) else "<token>" for part in parts)
            definitions[logical_id] = json.loads(body) if isinstance(body, str) else {}
        return definitions

    def validation_report(self) -> dict | None:
        path = self.outdir / "validation-report.json"
        return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None

    def violations(self) -> list[str]:
        report = self.validation_report() or {}
        return [
            violation["ruleName"]
            for plugin in report.get("pluginReports", [])
            for violation in plugin.get("violations", [])
        ]


@dataclass
class Context:
    workspace: Path
    language: str

    @property
    def suffix(self) -> str:
        return SUFFIXES[self.language]

    def stack_name(self, prefix: str) -> str:
        return f"{prefix}-{self.suffix}"

    def read(self, relative: str) -> str:
        path = self.workspace / relative
        return path.read_text(encoding="utf-8") if path.is_file() else ""

    def synth(self, *, allow_failure: bool = False) -> Synth:
        """Synthesise the learner's project, as `cdk synth` does, into a folder of the check's own.

        The check never touches the learner's cdk.out, so it can tell whether they ran
        `cdk synth` themselves (see ``learner_synthesised``).
        """
        self.project_exists()
        outdir = self.workspace / ".labs" / "cdk.out"
        report = outdir / "validation-report.json"
        if report.exists():
            report.unlink()
        result = subprocess.run(
            [cdk_cli(), "synth", "--quiet", "--output", str(outdir)],
            cwd=self.workspace,
            capture_output=True,
            text=True,
            env={**os.environ, "CDK_DISABLE_CLI_TELEMETRY": "true", "FORCE_COLOR": "0"},
            timeout=300,
        )
        output = (result.stdout + result.stderr).strip()
        synth = Synth(ok=result.returncode == 0, output=output, outdir=outdir)
        if not synth.ok and not allow_failure:
            print(output)
            fail("Your app didn't synthesise. The output above shows the error: fix it and check again.")
        return synth

    def source_changed_at(self) -> float:
        """When the learner last saved any code file in their project."""
        times = []
        for folder, dirs, names in os.walk(self.workspace):
            dirs[:] = [d for d in dirs if d not in {"cdk.out", "node_modules", "__pycache__"} and not d.startswith(".")]
            times += [os.stat(os.path.join(folder, n)).st_mtime for n in names if n.endswith((".py", ".ts"))]
        return max(times, default=0.0)

    def learner_synthesised(self, stack: str) -> None:
        """Fail unless the learner ran `cdk synth` themselves since they last changed their code."""
        template = self.workspace / "cdk.out" / f"{stack}.template.json"
        if not template.is_file():
            fail("Run `cdk synth` in the terminal first, and read what it prints.")
        if template.stat().st_mtime < self.source_changed_at():
            fail("You've changed your code since you last ran `cdk synth`. Run it again in the terminal.")

    def run_tests(self) -> tuple[bool, str]:
        """Run the project's own tests the way the learner does."""
        if (self.workspace / "package.json").is_file():
            command = ["npm.cmd" if os.name == "nt" else "npm", "test"]
        elif self.language == "python":
            venv = self.workspace / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
            command = [str(venv) if venv.exists() else sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"]
        else:
            deno = REPO_ROOT / "node_modules" / ".bin" / ("deno.exe" if os.name == "nt" else "deno")
            command = [str(deno), "test", "-A", "--no-check", "test/"]
        result = subprocess.run(command, cwd=self.workspace, capture_output=True, text=True, timeout=600)
        return result.returncode == 0, (result.stdout + result.stderr).strip()

    def project_exists(self) -> None:
        """Fail unless the learner has created the CDK project (with `cdk init`)."""
        if not (self.workspace / "cdk.json").is_file():
            fail(f"There's no CDK project in {self.workspace.name}/ yet. Follow the steps to run `cdk init` there.")


# AWS helpers. boto3 uses the same credentials as the CDK CLI.


def aws_client(service: str):
    if os.environ.get("LABS_OFFLINE") == "1":
        raise OfflineStop
    import boto3

    return boto3.client(service)


def identity() -> dict:
    if os.environ.get("LABS_OFFLINE") == "1":
        raise OfflineStop
    try:
        return aws_client("sts").get_caller_identity()
    except Exception as error:  # any failure means "not signed in"
        profile = os.environ.get("AWS_PROFILE")
        login = f"aws sso login --profile {profile}" if profile else "aws configure sso"
        fail(f"Couldn't reach AWS ({type(error).__name__}). Sign in with `{login}`, then check again.")
        raise


def describe_stack(name: str) -> dict | None:
    from botocore.exceptions import ClientError

    try:
        stacks = aws_client("cloudformation").describe_stacks(StackName=name)["Stacks"]
    except ClientError as error:
        if "does not exist" in str(error):
            return None
        raise
    return stacks[0] if stacks else None


def stack_outputs(name: str) -> dict[str, str]:
    stack = describe_stack(name) or {}
    return {o["OutputKey"]: o["OutputValue"] for o in stack.get("Outputs", [])}


def http_get(url: str) -> tuple[int, str]:
    return http_request("GET", url)


def http_request(method: str, url: str, body: object = None) -> tuple[int, str]:
    """Call a URL, sending ``body`` as JSON if given, and return the status and response text."""
    data = None if body is None else json.dumps(body).encode()
    headers = {} if data is None else {"Content-Type": "application/json"}
    request = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.status, response.read().decode()
    except urllib.error.HTTPError as error:
        return error.code, error.read().decode(errors="replace")


def emit(passed: bool, message: str, **extra: object) -> None:
    print(f"{RESULT_MARKER} {json.dumps({'passed': passed, 'message': message, **extra})}", flush=True)


def run(check: Callable[[Context], str | None]) -> Callable[[Context], str | None]:
    """Run a check function now and report its result to the portal."""
    ctx = Context(
        workspace=Path(os.environ.get("LABS_WORKSPACE", ".")).resolve(),
        language=os.environ.get("LABS_LANGUAGE", "python"),
    )
    try:
        message = check(ctx) or "Done."
        emit(True, message)
    except OfflineStop:
        emit(True, "Everything up to the first AWS call passed (offline run).", offline=True)
    except CheckFailed as failed:
        emit(False, str(failed))
    except Exception as error:  # report, don't crash the portal
        traceback.print_exc()
        emit(False, f"The check itself hit an error ({type(error).__name__}: {error}).")
    return check
