import pytest

from portal import credentials


def write(tmp_path, text):
    path = tmp_path / ".env"
    path.write_text(text)
    return path


def test_dotenv_reads_profile_and_region(tmp_path):
    path = write(tmp_path, "# comment\nAWS_PROFILE=sandbox\nexport AWS_REGION='eu-west-2'\n")
    assert credentials.read_dotenv(path) == {"AWS_PROFILE": "sandbox", "AWS_REGION": "eu-west-2"}


@pytest.mark.parametrize("key", sorted(credentials.SECRET_KEYS))
def test_dotenv_refuses_secrets(tmp_path, key):
    with pytest.raises(credentials.DotenvError, match="doesn't belong in a file"):
        credentials.read_dotenv(write(tmp_path, f"{key}=anything\n"))


def test_dotenv_refuses_unknown_keys(tmp_path):
    with pytest.raises(credentials.DotenvError, match="isn't supported"):
        credentials.read_dotenv(write(tmp_path, "SOMETHING=1\n"))


def test_missing_dotenv_is_empty(tmp_path):
    assert credentials.read_dotenv(tmp_path / ".env") == {}


def test_profile_summary():
    summary = credentials.summarise({"AWS_PROFILE": "sandbox", "AWS_REGION": "eu-west-2"})
    assert summary.source == "AWS profile 'sandbox'"
    assert summary.region == "eu-west-2"
    assert summary.warnings == []


def test_long_term_keys_warn():
    summary = credentials.summarise({"AWS_ACCESS_KEY_ID": "AKIAEXAMPLE", "AWS_REGION": "eu-west-2"})
    assert any("long-term" in warning for warning in summary.warnings)


def test_short_term_keys_do_not_warn():
    summary = credentials.summarise(
        {"AWS_ACCESS_KEY_ID": "ASIAEXAMPLE", "AWS_SESSION_TOKEN": "x", "AWS_REGION": "eu-west-2"}
    )
    assert summary.warnings == []


def test_missing_region_warns():
    assert any("No region" in w for w in credentials.summarise({"AWS_PROFILE": "x"}).warnings)
