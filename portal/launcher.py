"""Start the lessons: ``./start.sh`` (or ``uv run labs``) ends up here.

It sets up the AWS environment from flags or ``.env``, registers the
TypeScript (Deno) kernel inside the repo, checks who you're signed in as, then
starts JupyterLab with the portal extension and opens the home page.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
from pathlib import Path

from . import credentials

REPO_ROOT = Path(__file__).resolve().parent.parent
KERNELS_DIR = REPO_ROOT / ".jupyter" / "kernels"


def deno_binary() -> Path:
    names = ["deno.exe", "deno.cmd"] if os.name == "nt" else ["deno"]
    for name in names:
        candidate = REPO_ROOT / "node_modules" / ".bin" / name
        if candidate.exists():
            return candidate
    raise SystemExit("Deno isn't installed. Run `npm ci` in the repo root (start.sh does this for you).")


def install_deno_kernel() -> Path:
    """Write a kernelspec for the repo's pinned Deno, kept inside the repo."""
    spec_dir = KERNELS_DIR / "deno"
    spec_dir.mkdir(parents=True, exist_ok=True)
    spec = {
        "argv": [str(deno_binary()), "jupyter", "--kernel", "--conn", "{connection_file}"],
        "display_name": "TypeScript (Deno)",
        "language": "typescript",
        "env": {"DENO_NO_UPDATE_CHECK": "1", "NO_COLOR": "1"},
    }
    (spec_dir / "kernel.json").write_text(json.dumps(spec, indent=2), encoding="utf-8")
    return spec_dir


LAB_SETTINGS_OVERRIDES = {
    # No "would you like news?" pop-up or update checks: the lessons pin JupyterLab.
    "@jupyterlab/apputils-extension:notification": {"fetchNews": "false", "checkForUpdates": False},
}


def write_lab_settings() -> None:
    """Default JupyterLab settings for this repo's environment (users can still change them)."""
    settings_dir = Path(sys.prefix) / "share" / "jupyter" / "lab" / "settings"
    settings_dir.mkdir(parents=True, exist_ok=True)
    (settings_dir / "overrides.json").write_text(json.dumps(LAB_SETTINGS_OVERRIDES, indent=2), encoding="utf-8")


def configure_environment(args: argparse.Namespace) -> None:
    try:
        dotenv = credentials.read_dotenv(REPO_ROOT / ".env")
    except credentials.DotenvError as error:
        raise SystemExit(f"Refusing to start: {error}") from None
    # Flags beat the shell, and the shell beats .env.
    for key, value in dotenv.items():
        os.environ.setdefault(key, value)
    if args.profile:
        os.environ["AWS_PROFILE"] = args.profile
    if args.region:
        os.environ["AWS_REGION"] = args.region
        os.environ["AWS_DEFAULT_REGION"] = args.region
    elif os.environ.get("AWS_REGION") and not os.environ.get("AWS_DEFAULT_REGION"):
        os.environ["AWS_DEFAULT_REGION"] = os.environ["AWS_REGION"]
    # Our kernelspecs win over any user-wide ones with the same name.
    os.environ["JUPYTER_PATH"] = os.pathsep.join(
        filter(None, [str(REPO_ROOT / ".jupyter"), os.environ.get("JUPYTER_PATH")])
    )
    # Node tools (the CDK CLI, Deno) come from the repo's node_modules.
    os.environ["PATH"] = os.pathsep.join([str(REPO_ROOT / "node_modules" / ".bin"), os.environ["PATH"]])
    os.environ.setdefault("CDK_DISABLE_CLI_TELEMETRY", "true")


def check_identity() -> None:
    summary = credentials.summarise()
    print(f"AWS credentials: {summary.source}; region: {summary.region or 'from profile'}")
    for warning in summary.warnings:
        print(f"  ! {warning}")
    try:
        import boto3

        identity = boto3.client("sts").get_caller_identity()
        print(f"  Signed in to account {identity['Account']} as {identity['Arn']}")
        if identity["Arn"].endswith(":root"):
            print("  ! You're using the root user. Create an IAM Identity Center user for the lessons.")
    except Exception as error:
        profile = os.environ.get("AWS_PROFILE")
        login = f"aws sso login --profile {profile}" if profile else "aws configure sso"
        print(f"  Couldn't confirm your AWS identity ({type(error).__name__}).")
        print(f"  The lessons still open; run `{login}` before the deploy cells.")


def parse_args(argv: list[str] | None) -> tuple[argparse.Namespace, list[str]]:
    parser = argparse.ArgumentParser(
        prog="start.sh",
        description="Open the AWS CDK lessons in your browser. Any other --Option=value is passed to JupyterLab.",
    )
    parser.add_argument("--profile", help="AWS profile to use (see `aws configure sso`)")
    parser.add_argument("--region", help="AWS Region to deploy to, for example eu-west-2")
    parser.add_argument("--port", type=int, default=int(os.environ.get("LABS_PORT", 8888)))
    parser.add_argument("--no-browser", action="store_true", help="don't open a browser tab")
    parser.add_argument("--skip-aws-check", action="store_true", help="don't call STS at start-up")
    return parser.parse_known_args(argv)


def main(argv: list[str] | None = None) -> None:
    args, jupyter_args = parse_args(argv)
    if not shutil.which("node"):
        raise SystemExit("Node.js 22 or later is required: https://nodejs.org/")
    configure_environment(args)
    install_deno_kernel()
    write_lab_settings()
    if not args.skip_aws_check:
        check_identity()

    from jupyterlab.labapp import LabApp

    lab_args = [
        f"--ServerApp.root_dir={REPO_ROOT}",
        "--ServerApp.ip=127.0.0.1",
        f"--ServerApp.port={args.port}",
        # JupyterLab sets the server's default page to /lab unless told otherwise.
        "--ServerApp.default_url=/labs",
        "--LabApp.default_url=/labs",
        '--ServerApp.jpserver_extensions={"portal.extension": True}',
        "--LabApp.news_url=",
        "--LabApp.check_for_updates_class=jupyterlab.NeverCheckForUpdate",
    ]
    if args.no_browser:
        lab_args.append("--no-browser")
    lab_args += jupyter_args
    sys.exit(LabApp.launch_instance(argv=lab_args))


if __name__ == "__main__":
    main()
