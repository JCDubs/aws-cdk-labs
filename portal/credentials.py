"""Work out how AWS credentials reach the notebooks, without ever reading a secret.

The notebooks never take keys. They use the AWS SDKs' default credential chain,
so whatever the launcher's environment says (``AWS_PROFILE``, SSO, or
short-lived variables from a tool such as aws-vault or Granted) is what every
kernel uses. These helpers only look at variable *names* and key *prefixes* so
the home page and the launcher can say what's in play and warn about risky set-ups.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

# Only these may come from a .env file. Keys and tokens must never sit in a file
# inside a git working tree, even an ignored one.
ALLOWED_DOTENV_KEYS = {"AWS_PROFILE", "AWS_REGION", "AWS_DEFAULT_REGION", "LABS_PORT"}
SECRET_KEYS = {"AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY", "AWS_SESSION_TOKEN"}


class DotenvError(ValueError):
    pass


def read_dotenv(path: Path) -> dict[str, str]:
    """Read a simple KEY=value .env file and refuse anything secret."""
    if not path.is_file():
        return {}
    values: dict[str, str] = {}
    for number, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[len("export ") :]
        key, sep, value = line.partition("=")
        key = key.strip()
        if not sep:
            raise DotenvError(f"{path.name} line {number}: expected KEY=value")
        if key in SECRET_KEYS:
            raise DotenvError(
                f"{path.name} line {number}: {key} doesn't belong in a file. "
                "Use an AWS profile (aws configure sso) and set AWS_PROFILE instead."
            )
        if key not in ALLOWED_DOTENV_KEYS:
            raise DotenvError(
                f"{path.name} line {number}: {key} isn't supported. "
                f"Allowed keys: {', '.join(sorted(ALLOWED_DOTENV_KEYS))}"
            )
        values[key] = value.strip().strip("'\"")
    return values


@dataclass
class CredentialSummary:
    source: str
    profile: str | None
    region: str | None
    warnings: list[str]


def summarise(env: dict[str, str] | None = None) -> CredentialSummary:
    env = dict(os.environ if env is None else env)
    warnings: list[str] = []
    profile = env.get("AWS_PROFILE")
    region = env.get("AWS_REGION") or env.get("AWS_DEFAULT_REGION")
    key_id = env.get("AWS_ACCESS_KEY_ID", "")

    if key_id:
        source = "Environment variables"
        if key_id.startswith("AKIA"):
            warnings.append(
                "AWS_ACCESS_KEY_ID holds a long-term IAM user key (AKIA...). "
                "Prefer IAM Identity Center (SSO) or another source of short-lived credentials."
            )
        elif not env.get("AWS_SESSION_TOKEN"):
            warnings.append("AWS_ACCESS_KEY_ID is set without AWS_SESSION_TOKEN.")
        if profile:
            warnings.append("Both AWS_PROFILE and access key variables are set. The SDKs use the key variables first.")
    elif profile:
        source = f"AWS profile '{profile}'"
    elif env.get("AWS_WEB_IDENTITY_TOKEN_FILE"):
        source = "Web identity (OIDC), as used in CI"
    else:
        source = "Default credential chain (no AWS_PROFILE set)"

    if not region:
        if env.get("LABS_APP") == "desktop":
            warnings.append("No region chosen. Pick one in Settings, or the region in your profile is used.")
        else:
            warnings.append("No region set. Pass --region or set AWS_REGION, or the region in your profile is used.")
    return CredentialSummary(source=source, profile=profile, region=region, warnings=warnings)
