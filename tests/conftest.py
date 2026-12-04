from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent

pytest_plugins = ["pytest_jupyter.jupyter_server"]


@pytest.fixture
def jp_server_config():
    return {"ServerApp": {"jpserver_extensions": {"portal.extension": True}}}


@pytest.fixture
def jp_root_dir():
    # Serve the real repo so the portal finds the real lessons.
    return REPO_ROOT
