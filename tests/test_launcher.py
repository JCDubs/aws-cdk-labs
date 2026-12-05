import os

import pytest

from portal import launcher


@pytest.fixture
def clean_env(monkeypatch, tmp_path):
    for key in ("AWS_PROFILE", "AWS_REGION", "AWS_DEFAULT_REGION", "LABS_PORT"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setattr(launcher, "REPO_ROOT", tmp_path)
    return tmp_path


def test_flags_set_profile_and_region(clean_env):
    launcher.configure_environment(launcher.parse_args(["--profile", "sandbox", "--region", "eu-west-2"]))
    assert os.environ["AWS_PROFILE"] == "sandbox"
    assert os.environ["AWS_REGION"] == os.environ["AWS_DEFAULT_REGION"] == "eu-west-2"


def test_dotenv_fills_in_what_flags_leave_out(clean_env):
    (clean_env / ".env").write_text("AWS_PROFILE=from-file\nAWS_REGION=eu-west-1\n")
    launcher.configure_environment(launcher.parse_args(["--region", "us-east-1"]))
    assert os.environ["AWS_PROFILE"] == "from-file"
    assert os.environ["AWS_REGION"] == "us-east-1"


def test_refuses_to_start_with_keys_in_dotenv(clean_env):
    (clean_env / ".env").write_text("AWS_SECRET_ACCESS_KEY=nope\n")
    with pytest.raises(SystemExit, match="Refusing to start"):
        launcher.configure_environment(launcher.parse_args([]))


def test_unknown_flags_are_errors():
    with pytest.raises(SystemExit):
        launcher.parse_args(["--allow-root"])
