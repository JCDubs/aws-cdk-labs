"""Small helpers the Python notebooks share.

They only do the plumbing (who am I, run the CDK CLI, read stack outputs) so
the notebooks can spend their cells on the lesson. ``labkit/mod.ts`` is the
TypeScript twin with the same names in camelCase.
"""

from __future__ import annotations

import contextlib
import json
import os
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
CDK_CLI = REPO_ROOT / "node_modules" / ".bin" / ("cdk.cmd" if os.name == "nt" else "cdk")

__all__ = ["REPO_ROOT", "cdk", "in_ci", "read_outputs", "recommended_context", "whoami"]


class _TextBuffer:
    """Bytes-to-text adapter so jsii's ``sys.stderr.buffer.write`` works in Jupyter.

    jsii (the bridge between Python and aws-cdk-lib) forwards Node's console
    output through ``sys.stdout.buffer``. Jupyter's streams have no ``buffer``,
    so without this, messages such as cdk-nag's report appear as base64 noise.
    """

    def __init__(self, stream):
        self._stream = stream

    def write(self, data: bytes) -> int:
        self._stream.write(data.decode("utf-8", errors="replace"))
        return len(data)

    def flush(self) -> None:
        self._stream.flush()


def _fix_jsii_output_in_notebooks() -> None:
    for stream in (sys.stdout, sys.stderr):
        if not hasattr(stream, "buffer"):
            with contextlib.suppress(AttributeError, TypeError):
                stream.buffer = _TextBuffer(stream)


_fix_jsii_output_in_notebooks()


def in_ci() -> bool:
    return os.environ.get("CI") == "true"


def whoami() -> dict:
    """Print and return the AWS identity the notebook will deploy as."""
    import boto3

    session = boto3.Session()
    identity = session.client("sts").get_caller_identity()
    region = session.region_name
    print(f"Account: {identity['Account']}")
    print(f"Identity: {identity['Arn']}")
    print(f"Region: {region or 'NOT SET: set AWS_REGION or a region in your profile'}")
    if identity["Arn"].endswith(":root"):
        print("WARNING: you're signed in as the root user. Use an IAM Identity Center user instead.")
    return {"account": identity["Account"], "arn": identity["Arn"], "region": region}


def recommended_context() -> dict:
    """The feature flags `cdk init` would put in cdk.json for this CDK version."""
    flags = REPO_ROOT / "node_modules" / "aws-cdk-lib" / "recommended-feature-flags.json"
    return json.loads(flags.read_text(encoding="utf-8"))


def cdk(*args: str, app: str | os.PathLike | None = None) -> None:
    """Run the repo's pinned CDK CLI and stream its output into the notebook.

    ``app`` is a synthesised cloud assembly directory (what ``app.synth()``
    wrote), so the CLI deploys exactly what the notebook built. Raises if the
    command fails, so the notebook stops at the failing cell.
    """
    command = [str(CDK_CLI), *args]
    if app is not None:
        command += ["--app", str(app)]
    print("$ cdk " + " ".join(command[1:]), flush=True)
    env = {**os.environ, "CDK_DISABLE_CLI_TELEMETRY": "true", "FORCE_COLOR": "0"}
    process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env)
    assert process.stdout is not None
    for line in process.stdout:
        sys.stdout.write(line)
        sys.stdout.flush()
    code = process.wait()
    if code != 0:
        raise RuntimeError(f"cdk {args[0] if args else ''} failed with exit code {code}")


def read_outputs(path: str | os.PathLike, stack_name: str) -> dict:
    """Read one stack's outputs from a `cdk deploy --outputs-file` file."""
    return json.loads(Path(path).read_text(encoding="utf-8"))[stack_name]
