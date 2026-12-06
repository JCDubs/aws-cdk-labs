## Test single states with TestState

Your assertion tests check the definition's _shape_. They can't tell you whether Step Functions will actually send an order of 150 to `WaitForApproval`: that depends on JSONata working out `$total > 100` the way you think it does.

The **TestState** API runs one state of your definition, in Step Functions itself, with the input and variables you give it, and tells you what happened: the status, the next state and the output. It doesn't need a deployed state machine, and with a **mock** it doesn't call your table, function or topic either. So you can test "what if the stock service says `OutOfStock`?" or "what if nobody answers?" in seconds.

TestState is an AWS API, so these tests need your AWS credentials. That's why they come after the deploy task, though they don't use what you deployed.

::: python
Install the AWS SDK for Python, and add `boto3` to `order-workflow/requirements-dev.txt` so a pipeline installs it too:

```bash
pip install boto3
```

Create `order-workflow/tests/unit/test_workflow_states.py`:

```python
import json
import os

import boto3
import pytest

from tests.unit.workflow_definition import make_template, workflow_definition

# TestState is an AWS API: these tests need your AWS credentials, but no deployed stack
pytestmark = pytest.mark.skipif(
    not (os.environ.get("AWS_PROFILE") or os.environ.get("AWS_ACCESS_KEY_ID")),
    reason="TestState calls AWS: sign in first",
)


@pytest.fixture(scope="module")
def run_state():
    """Test one state of the workflow with Step Functions' TestState API."""
    client = boto3.client("stepfunctions")
    definition = json.dumps(workflow_definition(make_template()))

    def call(state_name, variables, mock=None):
        options = {"mock": mock} if mock else {}
        return client.test_state(
            definition=definition,
            stateName=state_name,
            input="{}",
            variables=json.dumps(variables),
            inspectionLevel="DEBUG",
            **options,
        )

    return call


def test_big_orders_wait_for_approval(run_state):
    result = run_state("NeedsApproval", {"total": 150})
    assert result["nextState"] == "WaitForApproval"


def test_out_of_stock_orders_are_rejected(run_state):
    result = run_state(
        "CheckStock",
        {"orderId": "order-1", "items": [{"sku": "GADGET", "quantity": 50, "price": 10}]},
        mock={"errorOutput": {"error": "OutOfStock", "cause": "There are only 5 GADGET."}},
    )
    assert result["status"] == "CAUGHT_ERROR"
    assert result["nextState"] == "RejectOrder"
```

Now add two tests of your own, using the same pattern:

- `test_small_orders_are_approved_straight_away`: `NeedsApproval` with a `total` of 40 goes to `ApproveOrder`.
- `test_unanswered_approvals_are_rejected`: `WaitForApproval`, with an `orderId` and a `total` of 150, and a mocked error `States.Timeout`, is a `CAUGHT_ERROR` that goes to `RejectOrder`.

Then run all your tests:

```bash
python -m pytest
```

:::
::: typescript
Install the Step Functions client from the AWS SDK for JavaScript:

```bash
npm install --save-dev @aws-sdk/client-sfn
```

Create `order-workflow/test/workflow-states.test.ts`:

```typescript
import { SFNClient, TestStateCommand } from "@aws-sdk/client-sfn";
import { makeTemplate, workflowDefinition } from "./workflow-definition";

// TestState is an AWS API: these tests need your AWS credentials, but no deployed stack
const signedIn = Boolean(process.env.AWS_PROFILE || process.env.AWS_ACCESS_KEY_ID);

(signedIn ? describe : describe.skip)("the workflow's states", () => {
  const client = new SFNClient({});
  let definition: string;

  beforeAll(() => {
    definition = JSON.stringify(workflowDefinition(makeTemplate()));
  }, 60_000);

  // Test one state of the workflow with Step Functions' TestState API
  function runState(stateName: string, variables: object, mock?: { errorOutput: { error: string; cause: string } }) {
    return client.send(
      new TestStateCommand({
        definition,
        stateName,
        input: "{}",
        variables: JSON.stringify(variables),
        inspectionLevel: "DEBUG",
        mock,
      }),
    );
  }

  test("big orders wait for approval", async () => {
    const result = await runState("NeedsApproval", { total: 150 });
    expect(result.nextState).toBe("WaitForApproval");
  });

  test("out-of-stock orders are rejected", async () => {
    const result = await runState(
      "CheckStock",
      { orderId: "order-1", items: [{ sku: "GADGET", quantity: 50, price: 10 }] },
      { errorOutput: { error: "OutOfStock", cause: "There are only 5 GADGET." } },
    );
    expect(result.status).toBe("CAUGHT_ERROR");
    expect(result.nextState).toBe("RejectOrder");
  });

  // Your two tests go here
});
```

Now add two tests of your own, using the same pattern:

- `"small orders are approved straight away"`: `NeedsApproval` with a `total` of 40 goes to `ApproveOrder`.
- `"unanswered approvals are rejected"`: `WaitForApproval`, with an `orderId` and a `total` of 150, and a mocked error `States.Timeout`, is a `CAUGHT_ERROR` that goes to `RejectOrder`.

Then run all your tests:

```bash
npm test
```

:::

### What each part does

- **The same helper as task 10** gives you the definition, with stand-ins for the table, function and topic. TestState needs the whole definition when you name a state with `stateName`.
- **`variables`** sets the workflow variables the state reads, as `ReceiveOrder` would have. `NeedsApproval` only reads `$total`, so that's all it needs.
- **`mock`** replaces the call a Task or Map state would make. `errorOutput` pretends the call failed with that error; `result` would pretend it succeeded. Either way, nothing real is called.
- **`status`** says what happened: `SUCCEEDED`, `FAILED`, `RETRIABLE` (a retry would run) or `CAUGHT_ERROR` (a catch took it). **`nextState`** says where the workflow goes next.
- **The skip.** Without credentials (no `AWS_PROFILE`, no access keys), the tests are skipped instead of failing, so your task 10 tests still run anywhere. In a pipeline, they run with the pipeline's OIDC role, as lesson 0's pipeline does: give the role `states:TestState`.

All your tests run now: the five from task 10 and these four. Press **Check**: it runs them too, and fails if the TestState tests were skipped.
