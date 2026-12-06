import json
import os
from decimal import Decimal
from unittest.mock import MagicMock

import pytest

# The handler reads these when it's imported, so set them first
os.environ.setdefault("TABLE_NAME", "test-items")
os.environ.setdefault("AWS_DEFAULT_REGION", "eu-west-2")

from functions import items


@pytest.fixture
def table(monkeypatch):
    """Replace the DynamoDB table with a mock, so the tests never call AWS."""
    fake = MagicMock()
    monkeypatch.setattr(items, "table", fake)
    return fake


def request(route_key, item_id=None, body=None):
    """A fake API Gateway event, with only the parts the handler reads."""
    return {
        "routeKey": route_key,
        "pathParameters": {"id": item_id} if item_id else None,
        "body": None if body is None else json.dumps(body),
    }


def test_put_saves_the_item(table):
    response = items.handler(request("PUT /items", body={"id": "123", "price": 12345, "name": "myitem"}), None)
    assert response["statusCode"] == 200
    assert json.loads(response["body"]) == "Put item 123"
    table.put_item.assert_called_once_with(Item={"id": "123", "price": 12345, "name": "myitem"})


def test_get_returns_the_item(table):
    table.get_item.return_value = {"Item": {"id": "123", "price": Decimal("12345"), "name": "myitem"}}
    response = items.handler(request("GET /items/{id}", item_id="123"), None)
    assert response["statusCode"] == 200
    assert json.loads(response["body"]) == {"id": "123", "price": 12345, "name": "myitem"}


def test_get_missing_item_is_404(table):
    table.get_item.return_value = {}
    response = items.handler(request("GET /items/{id}", item_id="nope"), None)
    assert response["statusCode"] == 404


def test_delete_deletes_the_item(table):
    response = items.handler(request("DELETE /items/{id}", item_id="123"), None)
    assert response["statusCode"] == 200
    table.delete_item.assert_called_once_with(Key={"id": "123"})


def test_put_without_a_price_is_400(table):
    response = items.handler(request("PUT /items", body={"id": "123", "name": "myitem"}), None)
    assert response["statusCode"] == 400
    table.put_item.assert_not_called()
