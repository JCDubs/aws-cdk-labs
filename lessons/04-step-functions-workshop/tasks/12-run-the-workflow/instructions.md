## Run orders through it

Time to see the workflow work. You'll start executions with the AWS CLI, then approve one, as in the tutorials.

### 1. Write some orders

In your project, create a folder called `orders` with these four files. Each one takes a different route through the workflow.

`orders/small.json` comes to 20, so it's approved straight away:

```json
{ "orderId": "order-1", "items": [{ "sku": "WIDGET", "quantity": 2, "price": 10 }] }
```

`orders/big.json` comes to 200, so it waits for you:

```json
{ "orderId": "order-2", "items": [{ "sku": "WIDGET", "quantity": 20, "price": 10 }] }
```

`orders/out-of-stock.json` wants 50 `GADGET`, and there are only 5:

```json
{ "orderId": "order-3", "items": [{ "sku": "GADGET", "quantity": 50, "price": 10 }] }
```

`orders/flaky.json` asks a stock service that never answers:

```json
{ "orderId": "order-4", "items": [{ "sku": "FLAKY", "quantity": 1, "price": 10 }] }
```

Then make a fifth file, `orders/approve.json`, for your answer to the big order:

```json
{ "approved": true }
```

### 2. Start the executions

Open `outputs.json` and copy the `StateMachineArn`. Then start the first order, with your ARN in place of `<your-arn>`:

```bash
aws stepfunctions start-execution --state-machine-arn <your-arn> --input file://orders/small.json
```

`file://` tells the CLI to read the input from a file, which saves quoting JSON in the terminal (and works the same on Windows). The CLI answers with the new execution's ARN and start time. Start the other three the same way, with `big.json`, `out-of-stock.json` and `flaky.json`.

### 3. Watch them in the console

Open your state machine in the Step Functions console and look at **Executions**:

- **order-1** has **Succeeded**. Open it: the **Graph view** colours each state it passed through. It skipped the approval, and went through both branches of `ApproveOrder` at once.
- **order-3** has **Succeeded** too, through `RejectOrder`. Choose `CheckStock` in the graph and you'll see the `OutOfStock` error and the catch that took it.
- **order-4** has **Failed**, with the error `OrderFailed`. Open its **Events**: `CheckItem` failed with `StockServiceUnavailable`, waited, tried again, three times, and then the catch-all sent it to `OrderFailed`. That's the error-handling tutorial's result.
- **order-2** is still **Running**: it's waiting at `WaitForApproval`, and it'll wait for up to an hour.

### 4. Approve the big order

If you gave your email address when you deployed, you'll have an email titled **An order needs your approval**, ending in a long task token. If you didn't, open order-2's **Events**, find the `TaskScheduled` event for `WaitForApproval`, and the token is in its message.

Send your answer, with the token in place of `<task-token>` (keep the quotes):

```bash
aws stepfunctions send-task-success --task-token "<task-token>" --task-output file://orders/approve.json
```

The CLI prints nothing when it works. Refresh order-2 in the console: it went on through `IsApproved` to `ApproveOrder` and **Succeeded**. That's the human-approval tutorial's result, without the API Gateway and second Lambda function its email links need.

Each token works once. To try a rejection, start `big.json` again with a new `orderId`, and answer `{ "approved": false }`. Or leave one waiting: after an hour, the timeout rejects it with the reason `NoAnswer`.

### 5. The table

Open the DynamoDB console, find your table (its name starts with `OrderWorkflow-{Language}`) and choose **Explore table items**. Each order is there, with its status, its total and, for rejections, the reason.

### The lab check

This task's **Check** does the same with four orders of its own: it checks the small one is approved, approves the big one with its task token, checks the out-of-stock one is rejected and the flaky one fails after its retries, and reads the table. It takes about half a minute. Press **Check**.
