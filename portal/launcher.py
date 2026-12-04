"""Start the lessons: ``./start.sh`` (or ``uv run labs``) ends up here.

It sets up the AWS environment from flags or ``.env``, checks who you're signed
in as, then serves the lessons on 127.0.0.1 and opens the home page with a
one-time login link.
"""

from __future__ import annotations

import argparse
import os
import secrets
import shutil
import sys
import threading
import webbrowser
from pathlib import Path

from . import credentials

REPO_ROOT = Path(__file__).resolve().parent.parent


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
    except Exception as error:  # any failure here is advice, not fatal
        profile = os.environ.get("AWS_PROFILE")
        login = f"aws sso login --profile {profile}" if profile else "aws configure sso"
        print(f"  Couldn't confirm your AWS identity ({type(error).__name__}).")
        print(f"  The lessons still open; run `{login}` before the tasks that use AWS.")


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="start.sh", description="Open the AWS CDK lessons in your browser.")
    parser.add_argument("--profile", help="AWS profile to use (see `aws configure sso`)")
    parser.add_argument("--region", help="AWS Region to deploy to, for example eu-west-2")
    parser.add_argument("--port", type=int, help="port to serve on (default: LABS_PORT or 8888)")
    parser.add_argument("--no-browser", action="store_true", help="don't open a browser tab")
    parser.add_argument("--skip-aws-check", action="store_true", help="don't call STS at start-up")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    args = parse_args(argv)
    if not shutil.which("node"):
        raise SystemExit("Node.js 22 or later is required: https://nodejs.org/")
    configure_environment(args)
    args.port = args.port or int(os.environ.get("LABS_PORT", 8888))
    if not args.skip_aws_check:
        check_identity()

    import uvicorn

    from .server import create_app

    token = os.environ.get("LABS_TOKEN") or secrets.token_urlsafe(24)
    app = create_app(token=token, port=args.port)
    url = f"http://127.0.0.1:{args.port}/?token={token}"
    print(f"\nLessons: {url}\nPress Ctrl+C to stop.\n", flush=True)
    if not args.no_browser:
        threading.Timer(1.0, webbrowser.open, args=(url,)).start()
    uvicorn.run(app, host="127.0.0.1", port=args.port, log_level="warning")
    sys.exit(0)


if __name__ == "__main__":
    main()
