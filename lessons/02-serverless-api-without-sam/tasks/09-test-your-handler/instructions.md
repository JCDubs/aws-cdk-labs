## Test your handler

The stack tests prove the infrastructure is right. They don't run a line of your handler. **Unit tests** do: they call the handler with a fake API Gateway event, and replace DynamoDB with a **mock**, an object that records what it's asked and answers what you tell it. They run in a second, with no AWS account, and they're what tells you a change to the handler broke something before you deploy it.

::: python
Create the file from the terminal, in the `items-api` folder:

```bash
touch tests/unit/test_items_handler.py
```

(In PowerShell, `New-Item tests/unit/test_items_handler.py`.) Open it and write:

```python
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
```

- **The environment variables** come first, because the handler reads `TABLE_NAME` and creates its boto3 table as soon as it's imported. No AWS call happens: boto3 only needs a Region to set up.
- **The `table` fixture** uses pytest's `monkeypatch` to swap the handler's `table` for a `MagicMock` during each test, and puts it back afterwards. A test that names `table` as an argument gets the mock.
- **`return_value`** sets what the mock answers (`get_item` returns a dict, as boto3 would), and **`assert_called_once_with`** checks what the handler asked it to do.
- **`Decimal("12345")`** is how boto3 really returns numbers, so the test also proves `to_number` works.
:::
::: typescript
Create the file from the terminal, in the `items-api` folder:

```bash
touch test/items.test.ts
```

(In PowerShell, `New-Item test/items.test.ts`.) Open it and write:

```typescript
import { DynamoDBDocumentClient } from "@aws-sdk/lib-dynamodb";
import type { APIGatewayProxyEventV2 } from "aws-lambda";
import { handler } from "../functions/items";

// Replace DynamoDB with a mock, so the tests never call AWS
const send = jest.spyOn(DynamoDBDocumentClient.prototype, "send");
beforeEach(() => send.mockReset());

// A fake API Gateway event, with only the parts the handler reads
function request(routeKey: string, options: { id?: string; body?: unknown } = {}): APIGatewayProxyEventV2 {
  return {
    routeKey,
    pathParameters: options.id ? { id: options.id } : undefined,
    body: options.body === undefined ? undefined : JSON.stringify(options.body),
  } as unknown as APIGatewayProxyEventV2;
}

test("PUT /items saves the item", async () => {
  send.mockResolvedValueOnce({} as never);
  const response = await handler(request("PUT /items", { body: { id: "123", price: 12345, name: "myitem" } }));
  expect(response.statusCode).toBe(200);
  expect(JSON.parse(response.body!)).toBe("Put item 123");
  expect(send.mock.calls[0][0].input).toMatchObject({ Item: { id: "123", price: 12345, name: "myitem" } });
});

test("GET /items/{id} returns the item", async () => {
  send.mockResolvedValueOnce({ Item: { id: "123", price: 12345, name: "myitem" } } as never);
  const response = await handler(request("GET /items/{id}", { id: "123" }));
  expect(response.statusCode).toBe(200);
  expect(JSON.parse(response.body!)).toEqual({ id: "123", price: 12345, name: "myitem" });
});

test("GET /items/{id} answers 404 for a missing item", async () => {
  send.mockResolvedValueOnce({} as never);
  const response = await handler(request("GET /items/{id}", { id: "nope" }));
  expect(response.statusCode).toBe(404);
});
```

- **`jest.spyOn(DynamoDBDocumentClient.prototype, "send")`** replaces the `send` method every document client uses, including the handler's, with a mock. `mockReset` before each test clears what it recorded.
- **`mockResolvedValueOnce`** sets what the next call answers (`GetCommand` returns `{ Item }`, as the SDK would). `as never` tells TypeScript not to check the fake answer against the SDK's types.
- **`send.mock.calls[0][0].input`** is the command the handler sent, so you can check it put the right item.
- **The fake event** has only the parts the handler reads. `as unknown as APIGatewayProxyEventV2` tells TypeScript that's on purpose.
:::

Now add two tests of your own:

- **Deleting an item:** call the handler with `DELETE /items/{id}` and an id. Check it answers `200` and asked DynamoDB to delete that key.
- **A bad request:** call `PUT /items` with a body that has no `price`. Check it answers `400` and never called DynamoDB.

Run all your tests:

::: python
```bash
python -m pytest
```

pytest may warn `No application metrics to publish` for the `GET` tests. That's expected: only puts and deletes add metrics.
:::
::: typescript
```bash
npm test
```

You'll see lines of JSON as the tests run: the Powertools Logger and Metrics, writing what they would write to CloudWatch.
:::

Make them all pass, then press **Check**.

<details><summary>Hint</summary>

::: python
`table.delete_item.assert_called_once_with(Key={"id": "123"})` and `table.put_item.assert_not_called()`.
:::
::: typescript
`expect(send.mock.calls[0][0].input).toMatchObject({ Key: { id: "123" } })` and `expect(send).not.toHaveBeenCalled()`.
:::

</details>
