## Wait for a person's approval

The human-approval tutorial pauses a workflow until someone says yes or no. You'll do the same for big orders: anything over 100 waits for a person.

### How waiting works: the task token

Normally a Task state calls a service and moves on when it answers. With the **wait for task token** pattern (`.waitForTaskToken`), it calls the service, then **pauses**:

1. Step Functions makes a unique **task token** for the paused state.
2. The state sends it somewhere a person or a program will find it: here, in an email through SNS.
3. Whoever has the token calls `SendTaskSuccess` (with an output) or `SendTaskFailure`, and the workflow carries on from there.

A Standard workflow can wait like this for up to a year, and you pay nothing while it waits. Give it a timeout, so an order nobody answers doesn't wait that long.

::: python
In `order_workflow_stack.py`, add to the imports:

```python
from aws_cdk import aws_sns as sns
from aws_cdk import aws_sns_subscriptions as subscriptions
```

Replace the comment `# Reject an order, with the reason` with this, which adds a state that approves an order:

```python
# Finish an order: approved or rejected, with the reason
approve_order = tasks.DynamoUpdateItem.jsonata(
    self,
    "ApproveOrder",
    table=table,
    key={"orderId": tasks.DynamoAttributeValue.from_string("{% $orderId %}")},
    update_expression="SET #status = :status",
    expression_attribute_names={"#status": "status"},
    expression_attribute_values={":status": tasks.DynamoAttributeValue.from_string("APPROVED")},
    outputs={"orderId": "{% $orderId %}", "status": "APPROVED"},
)
```

Then add this before the state machine:

```python
        # 3. Big orders wait for a person to approve them
        topic = sns.Topic(self, "ApprovalTopic")
        approver_email = self.node.try_get_context("approverEmail")
        if approver_email:
            topic.add_subscription(subscriptions.EmailSubscription(approver_email))

        wait_for_approval = tasks.SnsPublish.jsonata(
            self,
            "WaitForApproval",
            topic=topic,
            integration_pattern=sfn.IntegrationPattern.WAIT_FOR_TASK_TOKEN,
            subject="An order needs your approval",
            message=sfn.TaskInput.from_text(
                "{% 'Order ' & $orderId & ' comes to ' & $string($total)"
                " & '. Task token: ' & $states.context.Task.Token %}"
            ),
            task_timeout=sfn.Timeout.duration(Duration.hours(1)),
        )
        wait_for_approval.add_catch(reject_order, errors=["States.Timeout"], assign={"reason": "NoAnswer"})

        is_approved = (
            sfn.Choice.jsonata(self, "IsApproved", assign={"reason": "NotApproved"})
            .when(sfn.Condition.jsonata("{% $states.input.approved = true %}"), approve_order)
            .otherwise(reject_order)
        )
        needs_approval = (
            sfn.Choice.jsonata(self, "NeedsApproval")
            .when(sfn.Condition.jsonata("{% $total > 100 %}"), wait_for_approval.next(is_approved))
            .otherwise(approve_order)
        )
```

And add the Choice to the end of the chain:

```python
definition_body=sfn.DefinitionBody.from_chainable(
    receive_order.next(save_order).next(check_stock).next(needs_approval)
),
```

:::
::: typescript
In `order-workflow-stack.ts`, add to the imports:

```typescript
import * as sns from "aws-cdk-lib/aws-sns";
import * as subscriptions from "aws-cdk-lib/aws-sns-subscriptions";
```

Replace the comment `// Reject an order, with the reason` with this, which adds a state that approves an order:

```typescript
// Finish an order: approved or rejected, with the reason
const approveOrder = tasks.DynamoUpdateItem.jsonata(this, "ApproveOrder", {
  table,
  key: { orderId: tasks.DynamoAttributeValue.fromString("{% $orderId %}") },
  updateExpression: "SET #status = :status",
  expressionAttributeNames: { "#status": "status" },
  expressionAttributeValues: { ":status": tasks.DynamoAttributeValue.fromString("APPROVED") },
  outputs: { orderId: "{% $orderId %}", status: "APPROVED" },
});
```

Then add this before the state machine:

```typescript
// 3. Big orders wait for a person to approve them
const topic = new sns.Topic(this, "ApprovalTopic");
const approverEmail = this.node.tryGetContext("approverEmail");
if (approverEmail) {
  topic.addSubscription(new subscriptions.EmailSubscription(approverEmail));
}

const waitForApproval = tasks.SnsPublish.jsonata(this, "WaitForApproval", {
  topic,
  integrationPattern: sfn.IntegrationPattern.WAIT_FOR_TASK_TOKEN,
  subject: "An order needs your approval",
  message: sfn.TaskInput.fromText(
    "{% 'Order ' & $orderId & ' comes to ' & $string($total) & '. Task token: ' & $states.context.Task.Token %}",
  ),
  taskTimeout: sfn.Timeout.duration(cdk.Duration.hours(1)),
});
waitForApproval.addCatch(rejectOrder, { errors: ["States.Timeout"], assign: { reason: "NoAnswer" } });

const isApproved = sfn.Choice.jsonata(this, "IsApproved", { assign: { reason: "NotApproved" } })
  .when(sfn.Condition.jsonata("{% $states.input.approved = true %}"), approveOrder)
  .otherwise(rejectOrder);
const needsApproval = sfn.Choice.jsonata(this, "NeedsApproval")
  .when(sfn.Condition.jsonata("{% $total > 100 %}"), waitForApproval.next(isApproved))
  .otherwise(approveOrder);
```

And add the Choice to the end of the chain:

```typescript
definitionBody: sfn.DefinitionBody.fromChainable(
  receiveOrder.next(saveOrder).next(checkStock).next(needsApproval),
),
```

:::

### What each part does

- **The topic** delivers the approval request. **`try_get_context("approverEmail")` / `tryGetContext("approverEmail")`** reads a **context value** you can pass on the command line (`cdk deploy -c approverEmail=you@example.com`). If you pass one, the topic emails you; if not, there's no subscription, and nobody's email address ends up in your code. You'll pass yours in task 11.
- **`WAIT_FOR_TASK_TOKEN`** makes `WaitForApproval` publish and then pause. The CDK checks the message really contains the token, and refuses to synthesise if it doesn't.
- **`$states.context.Task.Token`** is the token. The message joins text and variables with JSONata's `&`, so the email reads `Order order-2 comes to 150. Task token: AQB8...`.
- **`task_timeout` / `taskTimeout`** gives up after an hour, like the tutorial's state machine. A timeout is the error `States.Timeout`, which the catch sends to `RejectOrder` with the reason `NoAnswer`.
- **`IsApproved`** reads the output the approver sends back. `{"approved": true}` goes to `ApproveOrder`; anything else to `RejectOrder`, with the reason `NotApproved`, which the Choice assigns as the workflow leaves it.
- **`NeedsApproval`** compares `$total`, set back in `ReceiveOrder`, with 100. Smaller orders skip the wait and are approved straight away (`otherwise`).
- **`wait_for_approval.next(is_approved)` / `waitForApproval.next(isApproved)`** chains the wait to the answer inside the Choice's branch. `ApproveOrder` and `RejectOrder` are now reached from several places; the CDK writes each state once and points every route at it.
- **The grants:** the CDK gives the state machine's role `sns:Publish` on this topic, and `dynamodb:UpdateItem` on the table. The approver doesn't need a role from this stack: they answer with their own AWS credentials.

::: python
The message's expression is split over two lines only to keep them short. Python joins two strings that sit side by side into one, so Step Functions sees a single expression.
:::

### Synthesise it

```bash
cdk synth
```

In the definition, `WaitForApproval`'s `Resource` ends in `sns:publish.waitForTaskToken`. That suffix is the whole difference between "publish and move on" and "publish and wait". Then press **Check**.
