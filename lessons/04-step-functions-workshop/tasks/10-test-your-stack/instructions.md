## Test your workflow's definition

cdk-nag checks general rules. Your tests check _your_ rules: big orders wait for a token, out-of-stock orders are rejected, the stock service is retried the way the tutorial does it. The workshop checks these by clicking through executions. You'll check them on every change, in seconds, with no AWS account.

### Why a helper

Assertion tests work on the synthesised template. A state machine's definition is in there as one long string, the `DefinitionString`. It isn't plain JSON yet: wherever it names your table, function or topic, CloudFormation fills in the real name when it deploys, so the template holds a `Fn::Join` of text and references (`Ref`, `Fn::GetAtt`). The helper joins the text back together, with a stand-in for each reference, and parses the JSON. Then you can test the definition like any other dictionary.

::: python
Create `order-workflow/tests/unit/workflow_definition.py`:

```python
"""Helpers for testing the workflow's definition."""

import json

import aws_cdk as cdk
from aws_cdk.assertions import Template

from order_workflow.order_workflow_stack import OrderWorkflowStack

# Stand-ins for the names and ARNs CloudFormation fills in when it deploys
# (123456789012 is AWS's example account number)
STAND_INS = {
    "AWS::DynamoDB::GlobalTable": "orders",
    "AWS::Lambda::Function": "arn:aws:lambda:us-east-1:123456789012:function:check-stock",
    "AWS::SNS::Topic": "arn:aws:sns:us-east-1:123456789012:approvals",
}


def make_template() -> Template:
    return Template.from_stack(OrderWorkflowStack(cdk.App(), "TestStack"))


def workflow_definition(template: Template) -> dict:
    """The state machine's definition, with stand-ins for what CloudFormation fills in."""
    resources = template.to_json()["Resources"]
    machine = next(r for r in resources.values() if r["Type"] == "AWS::StepFunctions::StateMachine")
    parts = machine["Properties"]["DefinitionString"]["Fn::Join"][1]

    def fill_in(part):
        if isinstance(part, str):
            return part
        if part.get("Ref") == "AWS::Partition":
            return "aws"
        logical_id = part["Ref"] if "Ref" in part else part["Fn::GetAtt"][0]
        return STAND_INS[resources[logical_id]["Type"]]

    return json.loads("".join(fill_in(part) for part in parts))
```

Replace the contents of `order-workflow/tests/unit/test_order_workflow_stack.py` with:

```python
from aws_cdk.assertions import Match

from tests.unit.workflow_definition import make_template, workflow_definition


def test_table_is_keyed_on_order_id_and_deleted_with_the_stack():
    make_template().has_resource(
        "AWS::DynamoDB::GlobalTable",
        {
            "Properties": {"KeySchema": [{"AttributeName": "orderId", "KeyType": "HASH"}]},
            "DeletionPolicy": "Delete",
        },
    )


def test_workflow_is_logged_and_traced():
    make_template().has_resource_properties(
        "AWS::StepFunctions::StateMachine",
        {
            "LoggingConfiguration": Match.object_like({"Level": "ALL"}),
            "TracingConfiguration": {"Enabled": True},
        },
    )


def test_stock_checks_retry_when_the_service_is_down():
    states = workflow_definition(make_template())["States"]
    check_item = states["CheckStock"]["ItemProcessor"]["States"]["CheckItem"]
    assert {
        "ErrorEquals": ["StockServiceUnavailable"],
        "IntervalSeconds": 1,
        "MaxAttempts": 3,
        "BackoffRate": 2,
        "JitterStrategy": "FULL",
    } in check_item["Retry"]
```

Now add two tests of your own, using the same pattern:

- `test_out_of_stock_orders_are_rejected`: the first entry in `CheckStock`'s `Catch` list has `ErrorEquals` `["OutOfStock"]` and `Next` `"RejectOrder"`.
- `test_approval_waits_for_a_task_token`: `WaitForApproval`'s `Resource` ends with `:states:::sns:publish.waitForTaskToken`, and its `TimeoutSeconds` is `3600`.

Then install the development libraries and run the tests:

```bash
pip install -r requirements-dev.txt
python -m pytest
```

:::
::: typescript
Create `order-workflow/test/workflow-definition.ts`:

```typescript
import * as cdk from "aws-cdk-lib";
import { Template } from "aws-cdk-lib/assertions";
import { OrderWorkflowStack } from "../lib/order-workflow-stack";

// Stand-ins for the names and ARNs CloudFormation fills in when it deploys
// (123456789012 is AWS's example account number)
const STAND_INS: Record<string, string> = {
  "AWS::DynamoDB::GlobalTable": "orders",
  "AWS::Lambda::Function": "arn:aws:lambda:us-east-1:123456789012:function:check-stock",
  "AWS::SNS::Topic": "arn:aws:sns:us-east-1:123456789012:approvals",
};

type Resource = { Type: string; Properties: Record<string, unknown> };
type Token = { Ref?: string; "Fn::GetAtt"?: string[] };

export function makeTemplate(): Template {
  return Template.fromStack(new OrderWorkflowStack(new cdk.App(), "TestStack"));
}

// The state machine's definition, with stand-ins for what CloudFormation fills in
export function workflowDefinition(template: Template) {
  const resources: Record<string, Resource> = template.toJSON().Resources;
  const machine = Object.values(resources).find((r) => r.Type === "AWS::StepFunctions::StateMachine")!;
  const joined = machine.Properties.DefinitionString as { "Fn::Join": [string, (string | Token)[]] };
  const parts = joined["Fn::Join"][1].map((part) => {
    if (typeof part === "string") return part;
    if (part.Ref === "AWS::Partition") return "aws";
    const logicalId = part.Ref ?? part["Fn::GetAtt"]![0];
    return STAND_INS[resources[logicalId].Type];
  });
  return JSON.parse(parts.join(""));
}
```

Replace the contents of `order-workflow/test/order-workflow.test.ts` with:

```typescript
import { Match } from "aws-cdk-lib/assertions";
import { makeTemplate, workflowDefinition } from "./workflow-definition";

test("the table is keyed on orderId and deleted with the stack", () => {
  makeTemplate().hasResource("AWS::DynamoDB::GlobalTable", {
    Properties: { KeySchema: [{ AttributeName: "orderId", KeyType: "HASH" }] },
    DeletionPolicy: "Delete",
  });
});

test("the workflow is logged and traced", () => {
  makeTemplate().hasResourceProperties("AWS::StepFunctions::StateMachine", {
    LoggingConfiguration: Match.objectLike({ Level: "ALL" }),
    TracingConfiguration: { Enabled: true },
  });
});

test("stock checks retry when the service is down", () => {
  const states = workflowDefinition(makeTemplate()).States;
  const checkItem = states.CheckStock.ItemProcessor.States.CheckItem;
  expect(checkItem.Retry).toContainEqual({
    ErrorEquals: ["StockServiceUnavailable"],
    IntervalSeconds: 1,
    MaxAttempts: 3,
    BackoffRate: 2,
    JitterStrategy: "FULL",
  });
});
```

Now add two tests of your own, using the same pattern:

- `"out-of-stock orders are rejected"`: the first entry in `CheckStock`'s `Catch` list has `ErrorEquals` `["OutOfStock"]` and `Next` `"RejectOrder"`.
- `"approval waits for a task token"`: `WaitForApproval`'s `Resource` ends with `:states:::sns:publish.waitForTaskToken` (`toMatch` with a regular expression), and its `TimeoutSeconds` is `3600`.

Then run the tests:

```bash
npm test
```

Each test bundles the stock function with esbuild, so they take a few seconds rather than milliseconds.
:::

### What's new since lesson 2

- **`Match.object_like` / `Match.objectLike`** matches an object that has _at least_ these keys. The logging configuration also names the log group, which you don't need to spell out.
- **Testing the definition directly.** The retry test reads the exact retry from the definition. If someone changes `max_attempts` / `maxAttempts` to 30 by accident, this test says so before anything is deployed.
- **Stand-ins.** The table, function and topic get made-up names. That's fine for these tests, which look at the shape of the workflow, not at real resources. You'll use the same helper in task 13, where the stand-ins go to AWS.

Make all five pass, then press **Check**: it runs them too.
