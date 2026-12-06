## Write an integration test

The lab check proved your API works, but it lives in this lab. An **integration test** is the same idea in your own project: a test that calls the *deployed* API. Your unit tests prove the handler's logic with DynamoDB mocked; this proves the real pieces (API Gateway, the function, its permissions, the table) work together.

It reads the URL from `outputs.json`, which `cdk deploy --outputs-file` wrote in task 10. Before you've deployed, the file isn't there and the test is **skipped**, so your other tests still run anywhere.

::: python
Create the file from the terminal, in the `items-api` folder:

```bash
mkdir tests/integration
touch tests/integration/test_api.py
```

(In PowerShell, `New-Item tests/integration/test_api.py`.) Open it and write:

```python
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
```

- **`pytestmark`** applies `skipif` to every test in the file: skip when there's no URL.
- **`call`** sends a real HTTP request with `urllib` from Python's standard library, and returns the status and the JSON answer. API Gateway's error statuses raise `HTTPError`, which still has a body to read.
- **A random id** means the test never trips over someone else's item, and it deletes what it created.
:::
::: typescript
Create the file from the terminal, in the `items-api` folder:

```bash
touch test/api.integration.test.ts
```

(In PowerShell, `New-Item test/api.integration.test.ts`.) Open it and write:

```typescript
import { randomUUID } from "node:crypto";
import { existsSync, readFileSync } from "node:fs";
import { join } from "node:path";

// `cdk deploy ... --outputs-file outputs.json` saves the stack's outputs in the project folder
const OUTPUTS = join(__dirname, "..", "outputs.json");

// The ApiUrl output from outputs.json, or undefined if you haven't deployed yet
function apiUrl(): string | undefined {
  if (!existsSync(OUTPUTS)) return undefined;
  const stacks = JSON.parse(readFileSync(OUTPUTS, "utf8")) as Record<string, Record<string, string>>;
  return Object.values(stacks).find((outputs) => outputs.ApiUrl)?.ApiUrl;
}

const url = apiUrl();
const describeIfDeployed = url ? describe : describe.skip;

// Call the deployed API and return the status code and the JSON it answered with
async function call(method: string, path: string, body?: unknown): Promise<[number, unknown]> {
  const response = await fetch(url + path, {
    method,
    headers: { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  return [response.status, await response.json()];
}

describeIfDeployed("the deployed API", () => {
  test("an item round trip", async () => {
    const item = { id: `test-${randomUUID().slice(0, 8)}`, price: 12345, name: "myitem" };
    expect(await call("PUT", "items", item)).toEqual([200, `Put item ${item.id}`]);
    expect(await call("GET", `items/${item.id}`)).toEqual([200, item]);
    expect((await call("GET", "items"))[1]).toContainEqual(item);
    expect(await call("DELETE", `items/${item.id}`)).toEqual([200, `Deleted item ${item.id}`]);
    expect((await call("GET", `items/${item.id}`))[0]).toBe(404);
  }, 30_000);
});
```

- **`describe.skip`** skips every test inside when there's no URL.
- **`fetch`** is built into Node.js, so you need no library to call the API.
- **A random id** means the test never trips over someone else's item, and it deletes what it created.
- **`30_000`** gives the test 30 seconds instead of Jest's default 5, as the first call can be slower while Lambda starts up.
:::

Run all your tests:

::: python
```bash
python -m pytest
```

This time nothing is skipped: pytest reports one more test passed.
:::
::: typescript
```bash
npm test
```

This time nothing is skipped: Jest reports one more test passed.
:::

### In a pipeline

In CI, the same test runs straight after the deploy. A GitHub Actions job (with the OIDC role from lesson 0) would end something like this:

```yaml
- run: npx cdk deploy ItemsApi-{Language} --require-approval never --outputs-file outputs.json
- run: npm test   # or python -m pytest
```

If the integration test fails, the pipeline stops before anything is promoted further, and you know the deployed API is broken, not just the code.

Press **Check**: it runs your tests against your API.
