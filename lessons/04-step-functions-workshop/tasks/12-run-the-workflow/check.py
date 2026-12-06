import json
import re
import time
import uuid

from labkit.checks import aws_client, fail, identity, run, stack_outputs


def wait_until_done(sfn, execution: str, what: str) -> dict:
    deadline = time.time() + 120
    while time.time() < deadline:
        result = sfn.describe_execution(executionArn=execution)
        if result["status"] != "RUNNING":
            return result
        time.sleep(2)
    fail(f"The {what} order was still running after two minutes. Open it in the Step Functions console to see where.")
    raise AssertionError


def task_token(sfn, execution: str) -> str:
    """Find the task token WaitForApproval sent, in the execution's history."""
    deadline = time.time() + 60
    while time.time() < deadline:
        history = sfn.get_execution_history(executionArn=execution, reverseOrder=True, maxResults=100)["events"]
        for event in history:
            details = event.get("taskScheduledEventDetails", {})
            if details.get("resource") == "publish.waitForTaskToken":
                message = json.loads(details.get("parameters", "{}")).get("Message", "")
                found = re.search(r"Task token: (\S+)", message)
                if not found:
                    fail(
                        f"WaitForApproval's message should end with 'Task token: <token>', but it was: {message[:200]}"
                    )
                return found.group(1)
        if sfn.describe_execution(executionArn=execution)["status"] != "RUNNING":
            break
        time.sleep(2)
    fail("The big order never reached WaitForApproval. Open it in the Step Functions console to see where it went.")
    raise AssertionError


@run
def check(ctx):
    identity()
    name = ctx.stack_name("OrderWorkflow")
    outputs = stack_outputs(name)
    if "StateMachineArn" not in outputs:
        fail(f"Couldn't find the StateMachineArn output on {name}. Finish the deploy task first.")
    sfn = aws_client("stepfunctions")
    run_id = uuid.uuid4().hex[:8]

    # Four orders, each taking a different route through the workflow
    orders = {
        "small": [{"sku": "WIDGET", "quantity": 2, "price": 10}],
        "big": [{"sku": "WIDGET", "quantity": 20, "price": 10}],
        "out-of-stock": [{"sku": "GADGET", "quantity": 50, "price": 10}],
        "flaky": [{"sku": "FLAKY", "quantity": 1, "price": 10}],
    }
    executions = {}
    for kind, items in orders.items():
        order_id = f"lab-check-{run_id}-{kind}"
        executions[kind] = sfn.start_execution(
            stateMachineArn=outputs["StateMachineArn"],
            name=order_id,
            input=json.dumps({"orderId": order_id, "items": items}),
        )["executionArn"]

    # Approve the big order, as a person would
    token = task_token(sfn, executions["big"])
    sfn.send_task_success(taskToken=token, output=json.dumps({"approved": True}))

    expected = {
        "small": {"status": "APPROVED"},
        "big": {"status": "APPROVED"},
        "out-of-stock": {"status": "REJECTED", "reason": "OutOfStock"},
    }
    for kind, wanted in expected.items():
        result = wait_until_done(sfn, executions[kind], kind)
        if result["status"] != "SUCCEEDED":
            fail(f"The {kind} order ended {result['status']}: {result.get('error', '')} {result.get('cause', '')}")
        output = json.loads(result.get("output") or "{}")
        for key, value in wanted.items():
            if output.get(key) != value:
                fail(f"The {kind} order's output should have {key} {value}, but it was: {output}")
    flaky = wait_until_done(sfn, executions["flaky"], "flaky")
    if flaky["status"] != "FAILED" or flaky.get("error") != "OrderFailed":
        fail(f"The FLAKY order should fail with OrderFailed after its retries, but it ended {flaky['status']}.")

    # The table should agree with the workflow
    if "TableName" in outputs:
        item = aws_client("dynamodb").get_item(
            TableName=outputs["TableName"], Key={"orderId": {"S": f"lab-check-{run_id}-big"}}
        )
        if item.get("Item", {}).get("status", {}).get("S") != "APPROVED":
            fail(f"The big order's status in the table should be APPROVED, but it was: {item.get('Item')}")
    return "Lab check passed: small orders are approved, big ones wait for you, out-of-stock ones are rejected and a broken stock service is retried, then caught."
