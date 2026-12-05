## Write the Lambda handler

Step 2 of the tutorial pastes code into the Lambda console. You'll keep it in your project instead, next to the infrastructure, so it's versioned, tested and deployed together.

### 1. Install the handler's libraries

::: python
With the virtual environment active:

```bash
pip install boto3 aws-lambda-powertools
```

- **boto3** is the AWS SDK for Python. Lambda's Python runtime already includes it, so you only need it locally, for the tests in task 9.
- **aws-lambda-powertools** is [Powertools for AWS Lambda](https://docs.aws.amazon.com/powertools/python/latest/). In Lambda it comes from a layer, which you'll add in the next task.

Neither needs to be deployed with your code, so add them to `items-api/requirements-dev.txt`, under `pytest`:

```text
boto3
aws-lambda-powertools
```

(`requirements.txt` is for what the CDK app itself needs; `requirements-dev.txt` is for what you need while developing.)
:::
::: typescript
```bash
npm install @aws-lambda-powertools/logger @aws-sdk/client-dynamodb @aws-sdk/lib-dynamodb
npm install --save-dev esbuild @types/aws-lambda
```

- **`@aws-lambda-powertools/logger`** is the Logger from [Powertools for AWS Lambda](https://docs.aws.amazon.com/powertools/typescript/latest/).
- **`@aws-sdk/client-dynamodb`** and **`@aws-sdk/lib-dynamodb`** are the AWS SDK v3 for DynamoDB, as in the tutorial's code. Lambda's Node.js runtime already includes the SDK, so it won't be bundled.
- **esbuild** bundles your handler into one file when the CDK synthesises (next task). Without it, the CDK would try to bundle in Docker.
- **`@types/aws-lambda`** describes the events Lambda passes to a handler, so TypeScript can check your code.
:::

### 2. Write the handler

The handler lives in its own folder, `functions`, inside the project. Create the folder and an empty file from the terminal, in the `items-api` folder:

::: python
```bash
mkdir functions
touch functions/items.py
```

(In PowerShell, `New-Item functions/items.py`.) It appears in the explorer: click it to open it, and write `items-api/functions/items.py`:

```python
import json
import os
from decimal import Decimal

import boto3
from aws_lambda_powertools import Logger

# Created once per Lambda environment, then reused by every request it handles
logger = Logger()
table = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])


def to_number(value):
    """DynamoDB returns numbers as Decimal, which json can't write: turn them back into numbers."""
    if isinstance(value, Decimal):
        return int(value) if value == value.to_integral_value() else float(value)
    raise TypeError(f"Can't write {type(value).__name__} as JSON")


def respond(status_code, body):
    """Every answer is JSON, as in the tutorial."""
    return {
        "statusCode": status_code,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(body, default=to_number),
    }


def parse_item(body):
    """The request body as an item, or None if it isn't one."""
    try:
        item = json.loads(body or "", parse_float=Decimal)
    except json.JSONDecodeError:
        return None
    if not isinstance(item, dict):
        return None
    price = item.get("price")
    has_price = isinstance(price, (int, Decimal)) and not isinstance(price, bool)  # True is an int in Python
    if isinstance(item.get("id"), str) and isinstance(item.get("name"), str) and has_price:
        return {"id": item["id"], "price": price, "name": item["name"]}
    return None


def handler(event, context):
    route = event["routeKey"]
    logger.info("Handling request", extra={"route_key": route})
    item_id = (event.get("pathParameters") or {}).get("id")

    if route == "PUT /items":
        item = parse_item(event.get("body"))
        if item is None:
            return respond(400, "Send JSON with an id (string), a price (number) and a name (string).")
        table.put_item(Item=item)
        return respond(200, f"Put item {item['id']}")
    if route == "GET /items":
        return respond(200, table.scan().get("Items", []))
    if route == "GET /items/{id}":
        item = table.get_item(Key={"id": item_id}).get("Item")
        return respond(200, item) if item else respond(404, f"Item {item_id} not found")
    if route == "DELETE /items/{id}":
        table.delete_item(Key={"id": item_id})
        return respond(200, f"Deleted item {item_id}")
    return respond(400, f'Unsupported route: "{route}"')
```
:::
::: typescript
```bash
mkdir functions
touch functions/items.ts
```

(In PowerShell, `New-Item functions/items.ts`.) It appears in the explorer: click it to open it, and write `items-api/functions/items.ts`:

```typescript
import { Logger } from "@aws-lambda-powertools/logger";
import { DynamoDBClient } from "@aws-sdk/client-dynamodb";
import { DeleteCommand, DynamoDBDocumentClient, GetCommand, PutCommand, ScanCommand } from "@aws-sdk/lib-dynamodb";
import type { APIGatewayProxyEventV2, APIGatewayProxyStructuredResultV2 } from "aws-lambda";

// Created once per Lambda environment, then reused by every request it handles
const logger = new Logger();
const dynamo = DynamoDBDocumentClient.from(new DynamoDBClient({}));
const tableName = process.env.TABLE_NAME;

type Item = { id: string; price: number; name: string };

// Every answer is JSON, as in the tutorial
function respond(statusCode: number, body: unknown): APIGatewayProxyStructuredResultV2 {
  return {
    statusCode,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  };
}

// The request body as an item, or undefined if it isn't one
function parseItem(body: string | undefined): Item | undefined {
  try {
    const item = JSON.parse(body ?? "");
    if (typeof item.id === "string" && typeof item.name === "string" && typeof item.price === "number") {
      return { id: item.id, price: item.price, name: item.name };
    }
  } catch {
    // not JSON: fall through
  }
  return undefined;
}

export const handler = async (event: APIGatewayProxyEventV2): Promise<APIGatewayProxyStructuredResultV2> => {
  logger.info("Handling request", { routeKey: event.routeKey });
  const id = event.pathParameters?.id;

  switch (event.routeKey) {
    case "PUT /items": {
      const item = parseItem(event.body);
      if (!item) {
        return respond(400, "Send JSON with an id (string), a price (number) and a name (string).");
      }
      await dynamo.send(new PutCommand({ TableName: tableName, Item: item }));
      return respond(200, `Put item ${item.id}`);
    }
    case "GET /items": {
      const result = await dynamo.send(new ScanCommand({ TableName: tableName }));
      return respond(200, result.Items ?? []);
    }
    case "GET /items/{id}": {
      const result = await dynamo.send(new GetCommand({ TableName: tableName, Key: { id } }));
      return result.Item ? respond(200, result.Item) : respond(404, `Item ${id} not found`);
    }
    case "DELETE /items/{id}": {
      await dynamo.send(new DeleteCommand({ TableName: tableName, Key: { id } }));
      return respond(200, `Deleted item ${id}`);
    }
    default:
      return respond(400, `Unsupported route: "${event.routeKey}"`);
  }
};
```
:::

### What each part does

- **Outside the handler** you create the logger and the DynamoDB client once. Lambda reuses the same environment for many requests, so they're set up once, not on every call.
- **`TABLE_NAME`** comes from the function's environment. The tutorial hard-codes `http-crud-tutorial-items`; your stack will pass in whatever name CloudFormation gave the table.
- **`routeKey`** is how an HTTP API tells the function which route was called: the method and the path *pattern*, such as `GET /items/{id}`. The `{id}` part arrives in `pathParameters`.
- **Each route** does one DynamoDB call, as in the tutorial: `PutItem`, `Scan`, `GetItem` or `DeleteItem`.
- **Every answer is JSON**, with a status code. Unlike the tutorial, a missing item answers `404`, and a body without an `id`, `price` and `name` answers `400` before anything touches the table.
- **`logger.info`** writes one line of JSON per request, with the route in it. Powertools adds the time, the level and the service name, so the logs are easy to search later.
::: python
- **`to_number`**: DynamoDB hands numbers back to boto3 as `Decimal`, which Python's `json` can't write. It turns them back into plain numbers, so `12345` comes back as `12345`.
:::
::: typescript
- **The document client** (`DynamoDBDocumentClient`) lets you read and write plain JavaScript objects, instead of DynamoDB's typed format (`{ "S": "123" }`).
:::

Nothing runs this code yet: the next task gives it a function. Press **Check**.
