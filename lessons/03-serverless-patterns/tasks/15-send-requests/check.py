import json
import time
import uuid

from labkit.checks import aws_client, fail, http_request, identity, run, stack_outputs


@run
def check(ctx):
    identity()
    name = ctx.stack_name("UserProfile")
    outputs = stack_outputs(name)
    url, table_name = outputs.get("ApiUrl"), outputs.get("TableName")
    if not url or not table_name:
        fail(f"Couldn't find the ApiUrl and TableName outputs on {name}. Finish the deploy task first.")

    # The workshop's two asynchronous calls, for a user of the check's own
    user_id = f"lab-check-{uuid.uuid4().hex[:8]}"
    address = {
        "userId": user_id,
        "addressId": "home",
        "line1": "1 Test Street",
        "city": "Testville",
        "postcode": "T1 1ST",
    }
    favourite = {"userId": user_id, "propertyId": "property-1"}
    status, text = http_request("POST", url.rstrip("/") + "/addresses", address)
    if status != 200:
        fail(
            f"POST /addresses answered HTTP {status}: {text[:200]}. Read the API's access log for the integration error."
        )
    if '"FailedEntryCount":0' not in text.replace(" ", ""):
        fail(
            f"EventBridge didn't accept the event: {text[:200]}. Check the integration's Source, DetailType and Detail."
        )
    status, text = http_request("POST", url.rstrip("/") + "/favourites", favourite)
    if status != 200:
        fail(
            f"POST /favourites answered HTTP {status}: {text[:200]}. Read the API's access log for the integration error."
        )

    # Both answers came back before anything was saved: wait for the functions to catch up
    dynamodb = aws_client("dynamodb")
    expected = {"address#home", "favourite#property-1"}
    found: set[str] = set()
    for _ in range(20):
        items = dynamodb.query(
            TableName=table_name,
            KeyConditionExpression="userId = :u",
            ExpressionAttributeValues={":u": {"S": user_id}},
        )["Items"]
        found = {item["itemId"]["S"] for item in items}
        if found >= expected:
            break
        time.sleep(3)
    for item_id in found:
        dynamodb.delete_item(TableName=table_name, Key={"userId": {"S": user_id}, "itemId": {"S": item_id}})
    missing = expected - found
    if missing:
        fail(
            f"After a minute, {', '.join(sorted(missing))} still isn't in the table. "
            "Read the function's log group, and look in the failure queues: " + json.dumps(sorted(missing))
        )
    return "Lab check passed: the API accepted both requests at once, and your functions saved them shortly after."
