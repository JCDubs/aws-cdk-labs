import json
import os
from decimal import Decimal

import boto3
from aws_lambda_powertools import Logger, Metrics, Tracer
from aws_lambda_powertools.metrics import MetricUnit

# Created once per Lambda environment, then reused by every request it handles
logger = Logger()
tracer = Tracer()  # traces boto3's calls, so each DynamoDB request shows up in X-Ray
metrics = Metrics(namespace="ItemsApi")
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


@metrics.log_metrics  # sends the metrics this request added, when it finishes
def handler(event, context):
    route = event["routeKey"]
    logger.info("Handling request", extra={"route_key": route})
    item_id = (event.get("pathParameters") or {}).get("id")

    if route == "PUT /items":
        item = parse_item(event.get("body"))
        if item is None:
            return respond(400, "Send JSON with an id (string), a price (number) and a name (string).")
        table.put_item(Item=item)
        metrics.add_metric(name="ItemPut", unit=MetricUnit.Count, value=1)
        return respond(200, f"Put item {item['id']}")
    if route == "GET /items":
        return respond(200, table.scan().get("Items", []))
    if route == "GET /items/{id}":
        item = table.get_item(Key={"id": item_id}).get("Item")
        return respond(200, item) if item else respond(404, f"Item {item_id} not found")
    if route == "DELETE /items/{id}":
        table.delete_item(Key={"id": item_id})
        metrics.add_metric(name="ItemDeleted", unit=MetricUnit.Count, value=1)
        return respond(200, f"Deleted item {item_id}")
    return respond(400, f'Unsupported route: "{route}"')
