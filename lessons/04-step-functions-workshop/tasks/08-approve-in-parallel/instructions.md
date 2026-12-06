## Approve in parallel: record and announce

The workshop's **Parallel** state runs several branches at the same time, and moves on when they've all finished. Approving an order is a good fit: it should be recorded in the table, and the rest of the business should hear about it. Neither has to wait for the other.

You'll turn `ApproveOrder` into a Parallel state with two branches:

- **RecordApproval** sets the order's status to `APPROVED`, as `ApproveOrder` does now.
- **AnnounceApproval** puts an `OrderApproved` event on your account's default **EventBridge** event bus, for anything else that cares: a warehouse, an email to the customer, a dashboard. The event-driven lessons pick this up.

::: python
In `order_workflow_stack.py`, replace the whole `approve_order = tasks.DynamoUpdateItem.jsonata(...)` block with:

```python
        # Approve an order: record it and announce it, at the same time
        record_approval = tasks.DynamoUpdateItem.jsonata(
            self,
            "RecordApproval",
            table=table,
            key={"orderId": tasks.DynamoAttributeValue.from_string("{% $orderId %}")},
            update_expression="SET #status = :status",
            expression_attribute_names={"#status": "status"},
            expression_attribute_values={":status": tasks.DynamoAttributeValue.from_string("APPROVED")},
        )
        announce_approval = tasks.EventBridgePutEvents.jsonata(
            self,
            "AnnounceApproval",
            entries=[
                tasks.EventBridgePutEventsEntry(
                    source="order-workflow",
                    detail_type="OrderApproved",
                    detail=sfn.TaskInput.from_object({"orderId": "{% $orderId %}", "total": "{% $total %}"}),
                )
            ],
        )
        approve_order = sfn.Parallel.jsonata(
            self,
            "ApproveOrder",
            outputs={"orderId": "{% $orderId %}", "status": "APPROVED"},
        )
        approve_order.branch(record_approval).branch(announce_approval)
```
:::
::: typescript
In `order-workflow-stack.ts`, replace the whole `const approveOrder = tasks.DynamoUpdateItem.jsonata(...)` block with:

```typescript
    // Approve an order: record it and announce it, at the same time
    const recordApproval = tasks.DynamoUpdateItem.jsonata(this, "RecordApproval", {
      table,
      key: { orderId: tasks.DynamoAttributeValue.fromString("{% $orderId %}") },
      updateExpression: "SET #status = :status",
      expressionAttributeNames: { "#status": "status" },
      expressionAttributeValues: { ":status": tasks.DynamoAttributeValue.fromString("APPROVED") },
    });
    const announceApproval = tasks.EventBridgePutEvents.jsonata(this, "AnnounceApproval", {
      entries: [
        {
          source: "order-workflow",
          detailType: "OrderApproved",
          detail: sfn.TaskInput.fromObject({ orderId: "{% $orderId %}", total: "{% $total %}" }),
        },
      ],
    });
    const approveOrder = sfn.Parallel.jsonata(this, "ApproveOrder", {
      outputs: { orderId: "{% $orderId %}", status: "APPROVED" },
    });
    approveOrder.branch(recordApproval).branch(announceApproval);
```
:::

Nothing else changes: `NeedsApproval` and `IsApproved` still go to `approve_order` / `approveOrder`, which is now the Parallel state.

### What each part does

- **`Parallel`** starts every branch at once, with the same input. It finishes when the last branch finishes, and its result is a list of the branches' results, in order. Here you don't need that list, so **`outputs`** replaces it with the same short summary as before.
- **`.branch(...)`** adds a branch. A branch can be one state, as here, or a whole chain of them.
- **`RecordApproval`** is the old `ApproveOrder` with a new name and no `outputs` of its own: the Parallel state's output is the one that counts now.
- **`EventBridgePutEvents`** is another direct SDK integration. Without an `event_bus` / `eventBus`, it uses the default bus. **`source`** and **`detail_type` / `detailType`** are what EventBridge rules match on; **`detail`** is the event's body, here the order's id and total from the workflow's variables.
- **Variables in branches.** States inside a branch can read the workflow's variables (`$orderId`, `$total`), so the branches need nothing passed in.
- **Errors.** If either branch fails, the whole Parallel state fails, and the other branch is stopped. You could add retries and catches to `approve_order` / `approveOrder` just as you did on the Map.
- **The grant:** the CDK gives the state machine's role `events:PutEvents` on the default bus, and nothing wider.

### Synthesise it

```bash
cdk synth
```

In the definition, `ApproveOrder` is now `"Type": "Parallel"`, with a `Branches` list holding `RecordApproval` and `AnnounceApproval`. Then press **Check**.
