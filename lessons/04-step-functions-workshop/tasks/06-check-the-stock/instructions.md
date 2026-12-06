## Check the stock: Map, retry and catch

Next, the workflow asks the stock function about each item. This is where the error-handling tutorial comes in: retry what might pass, catch what won't.

::: python
In `order_workflow_stack.py`, add `Duration` to the first import:

```python
from aws_cdk import CfnOutput, Duration, RemovalPolicy, Stack
```

Add this before the state machine:

```python
        # 2. Check the stock of each item, retrying when the stock service is down
        check_item = tasks.LambdaInvoke.jsonata(
            self,
            "CheckItem",
            lambda_function=check_stock_function,
            outputs="{% $states.result.Payload %}",
        )
        check_item.add_retry(
            errors=["StockServiceUnavailable"],
            interval=Duration.seconds(1),
            max_attempts=3,
            backoff_rate=2,
            jitter_strategy=sfn.JitterType.FULL,
        )
        check_stock = sfn.Map.jsonata(
            self,
            "CheckStock",
            items=sfn.ProvideItems.jsonata("{% $items %}"),
            max_concurrency=5,
        )
        check_stock.item_processor(check_item)

        # Reject an order, with the reason
        reject_order = tasks.DynamoUpdateItem.jsonata(
            self,
            "RejectOrder",
            table=table,
            key={"orderId": tasks.DynamoAttributeValue.from_string("{% $orderId %}")},
            update_expression="SET #status = :status, #reason = :reason",
            expression_attribute_names={"#status": "status", "#reason": "reason"},
            expression_attribute_values={
                ":status": tasks.DynamoAttributeValue.from_string("REJECTED"),
                ":reason": tasks.DynamoAttributeValue.from_string("{% $reason %}"),
            },
            outputs={"orderId": "{% $orderId %}", "status": "REJECTED", "reason": "{% $reason %}"},
        )
        order_failed = sfn.Fail.jsonata(
            self,
            "OrderFailed",
            error="OrderFailed",
            cause="The stock service didn't answer, even after three retries.",
        )
        check_stock.add_catch(reject_order, errors=["OutOfStock"], assign={"reason": "OutOfStock"})
        check_stock.add_catch(order_failed, errors=["States.ALL"])
```

Then add the Map to the chain in the state machine:

```python
definition_body=sfn.DefinitionBody.from_chainable(receive_order.next(save_order).next(check_stock)),
```

:::
::: typescript
In `order-workflow-stack.ts`, add this before the state machine:

```typescript
// 2. Check the stock of each item, retrying when the stock service is down
const checkItem = tasks.LambdaInvoke.jsonata(this, "CheckItem", {
  lambdaFunction: checkStockFunction,
  outputs: "{% $states.result.Payload %}",
});
checkItem.addRetry({
  errors: ["StockServiceUnavailable"],
  interval: cdk.Duration.seconds(1),
  maxAttempts: 3,
  backoffRate: 2,
  jitterStrategy: sfn.JitterType.FULL,
});
const checkStock = sfn.Map.jsonata(this, "CheckStock", {
  items: sfn.ProvideItems.jsonata("{% $items %}"),
  maxConcurrency: 5,
});
checkStock.itemProcessor(checkItem);

// Reject an order, with the reason
const rejectOrder = tasks.DynamoUpdateItem.jsonata(this, "RejectOrder", {
  table,
  key: { orderId: tasks.DynamoAttributeValue.fromString("{% $orderId %}") },
  updateExpression: "SET #status = :status, #reason = :reason",
  expressionAttributeNames: { "#status": "status", "#reason": "reason" },
  expressionAttributeValues: {
    ":status": tasks.DynamoAttributeValue.fromString("REJECTED"),
    ":reason": tasks.DynamoAttributeValue.fromString("{% $reason %}"),
  },
  outputs: { orderId: "{% $orderId %}", status: "REJECTED", reason: "{% $reason %}" },
});
const orderFailed = sfn.Fail.jsonata(this, "OrderFailed", {
  error: "OrderFailed",
  cause: "The stock service didn't answer, even after three retries.",
});
checkStock.addCatch(rejectOrder, { errors: ["OutOfStock"], assign: { reason: "OutOfStock" } });
checkStock.addCatch(orderFailed, { errors: ["States.ALL"] });
```

Then add the Map to the chain in the state machine:

```typescript
definitionBody: sfn.DefinitionBody.fromChainable(
  receiveOrder.next(saveOrder).next(checkStock),
),
```

:::

### The Map

- **`Map`** runs its **item processor** once for each item in a list. `items` says which list: `$items`, the variable `ReceiveOrder` set. Each run gets one item as its input, which is exactly the event your handler expects.
- **`max_concurrency` / `maxConcurrency`** lets five items be checked at once. Without it, a Map runs as many at once as it can.
- **`LambdaInvoke`** calls the stock function with the state's input. Lambda wraps the function's answer in a response, with the answer itself under `Payload`. **`outputs`** keeps just the payload, so the Map's output is a clean list of stock answers.

### Retry: what might pass

The retry is the tutorial's, in code: on `StockServiceUnavailable`, wait about 1 second and try again, then about 2 seconds, then about 4, up to 3 retries.

- **`backoff_rate` / `backoffRate`** doubles the wait each time, so a struggling service gets room to recover.
- **`JitterType.FULL`** makes each wait a random time up to that limit, so a hundred failed executions don't all retry at the same moment.
- `LambdaInvoke` also adds a retry of its own, for Lambda's own short-lived errors (such as `Lambda.ServiceException`). You'll see both in the synthesised definition.

### Catch: what won't

When a retry gives up, or an error has no retry, the error goes up to the Map, and the Map's **catches** decide what happens next. Step Functions tries them **in order** and uses the first that matches:

1. **`OutOfStock`** goes to `RejectOrder`. More attempts won't conjure up 50 `GADGET`, so there's no retry for it.
2. **`States.ALL`** matches any error, so it goes last. Here, that's a stock service that stayed down after every retry. The order goes to `OrderFailed`, a **Fail** state, which ends the execution as failed, with an error and a cause you can search for.

That's the tutorial's `CustomErrorFallback` and `CatchAllFallback`, but they do something useful.

### RejectOrder and the reason variable

- **`DynamoUpdateItem`** calls DynamoDB's `UpdateItem` directly. It sets the order's `status` and `reason`. `status` is one of DynamoDB's [reserved words](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/ReservedWords.html), so the update expression uses the placeholder `#status`, and `expression_attribute_names` / `expressionAttributeNames` says what it stands for. `#reason` gets the same treatment, so the two read alike.
- **`assign` on the catch** sets the `reason` variable when the catch is taken. `RejectOrder` reads `$reason`, so the same state can record any reason. You'll add another in task 7.
- **`outputs`** makes the execution's output short and useful: `{"orderId": "...", "status": "REJECTED", "reason": "OutOfStock"}`.

### Synthesise it

```bash
cdk synth
```

In the `DefinitionString`, find `CheckStock`. Its `ItemProcessor` holds `CheckItem` with two retries, and its `Catch` holds your two catches, in order. Then press **Check**.
