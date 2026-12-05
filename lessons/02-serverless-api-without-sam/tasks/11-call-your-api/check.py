import json
import uuid

from labkit.checks import fail, http_request, identity, run, stack_outputs


@run
def check(ctx):
    identity()
    name = ctx.stack_name("ItemsApi")
    url = stack_outputs(name).get("ApiUrl")
    if not url:
        fail(f"Couldn't find the ApiUrl output on {name}. Finish the deploy task first.")

    def call(method, path, body=None):
        status, text = http_request(method, url.rstrip("/") + path, body)
        try:
            return status, json.loads(text)
        except json.JSONDecodeError:
            fail(f"{method} {path} answered HTTP {status}, and not with JSON: {text[:200]}")

    # The tutorial's curl commands, with an id of the check's own
    item = {"id": f"lab-check-{uuid.uuid4().hex[:8]}", "price": 12345, "name": "myitem"}
    item_path = f"/items/{item['id']}"
    status, body = call("PUT", "/items", item)
    if status != 200:
        fail(f"PUT /items answered HTTP {status}: {body}. Read the function's log group for the error.")
    status, body = call("GET", "/items")
    if status != 200 or not isinstance(body, list) or item not in body:
        fail(f"GET /items should list the item the check just put, but answered HTTP {status}: {str(body)[:200]}")
    status, body = call("GET", item_path)
    if status != 200 or body != item:
        fail(f"GET {item_path} should return {item}, but answered HTTP {status}: {body}")
    status, body = call("DELETE", item_path)
    if status != 200:
        fail(f"DELETE {item_path} answered HTTP {status}: {body}")
    status, body = call("GET", item_path)
    if status != 404:
        fail(f"After the delete, GET {item_path} should answer 404, but answered HTTP {status}: {body}")
    return "Lab check passed: your API puts, lists, gets and deletes items, as in the tutorial."
