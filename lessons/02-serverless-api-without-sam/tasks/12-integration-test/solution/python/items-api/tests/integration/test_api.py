import json
import urllib.error
import urllib.request
import uuid
from pathlib import Path

import pytest

# `cdk deploy ... --outputs-file outputs.json` saves the stack's outputs in the project folder
OUTPUTS = Path(__file__).resolve().parents[2] / "outputs.json"


def api_url():
    """The ApiUrl output from outputs.json, or None if you haven't deployed yet."""
    if not OUTPUTS.is_file():
        return None
    for outputs in json.loads(OUTPUTS.read_text()).values():
        if "ApiUrl" in outputs:
            return outputs["ApiUrl"]
    return None


URL = api_url()
pytestmark = pytest.mark.skipif(URL is None, reason="deploy with --outputs-file outputs.json first")


def call(method, path, body=None):
    """Call the deployed API and return the status code and the JSON it answered with."""
    data = None if body is None else json.dumps(body).encode()
    request = urllib.request.Request(URL + path, data=data, method=method, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.status, json.loads(response.read())
    except urllib.error.HTTPError as error:
        return error.code, json.loads(error.read())


def test_an_item_round_trip():
    item = {"id": f"test-{uuid.uuid4().hex[:8]}", "price": 12345, "name": "myitem"}
    assert call("PUT", "items", item) == (200, f"Put item {item['id']}")
    assert call("GET", f"items/{item['id']}") == (200, item)
    assert item in call("GET", "items")[1]
    assert call("DELETE", f"items/{item['id']}") == (200, f"Deleted item {item['id']}")
    assert call("GET", f"items/{item['id']}")[0] == 404
