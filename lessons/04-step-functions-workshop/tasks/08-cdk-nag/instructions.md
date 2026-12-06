## Turn on cdk-nag and fix what it finds

Switch cdk-nag on, as in lesson 2, and see what it makes of a workflow.

### 1. Turn it on

::: python

```bash
pip install cdk-nag
```

Add `cdk-nag` to `order-workflow/requirements.txt`. Then, in `order-workflow/app.py`, import it and add it after the stack:

```python
from cdk_nag import AwsSolutionsChecks
```

```python
# Check every stack against the AWS Solutions rules when the app synthesises
cdk.Validations.of(app).add_plugins(AwsSolutionsChecks(app))
```

:::
::: typescript

```bash
npm install cdk-nag
```

Then, in `order-workflow/bin/order-workflow.ts`, import it and add it after the stack:

```typescript
import { AwsSolutionsChecks } from "cdk-nag";
```

```typescript
// Check every stack against the AWS Solutions rules when the app synthesises
cdk.Validations.of(app).addPlugins(new AwsSolutionsChecks(app));
```

:::

Run `cdk synth`. It fails with six findings:

| Finding               | What it means                                                             | What you'll do                                  |
| --------------------- | ------------------------------------------------------------------------- | ----------------------------------------------- |
| **AwsSolutions-IAM4** | The function's role uses the managed policy `AWSLambdaBasicExecutionRole` | Fix: its own log group and role, as in lesson 2 |
| **AwsSolutions-L1**   | The function isn't on the newest runtime                                  | Acknowledge: the newest is in preview           |
| **AwsSolutions-SNS3** | The topic accepts publishers that don't use SSL                           | Fix: `enforce_ssl` / `enforceSSL`               |
| **AwsSolutions-SF1**  | The state machine doesn't log every event                                 | Fix: a log group, at level `ALL`                |
| **AwsSolutions-SF2**  | The state machine isn't traced with X-Ray                                 | Fix: turn tracing on                            |
| **AwsSolutions-IAM5** | The state machine's role can invoke `<function ARN>:*`                    | Acknowledge, with the reason below              |

### 2. A log group and role for the function (IAM4)

::: python
In `order_workflow_stack.py`, change the first import and add three more:

```python
from aws_cdk import Acknowledgment, CfnOutput, Duration, RemovalPolicy, Stack, Validations
from aws_cdk import aws_iam as iam
from aws_cdk import aws_logs as logs
```

Add this before the function:

```python
# The function's own log group, and a role that can only write there
stock_logs = logs.LogGroup(
    self,
    "CheckStockLogs",
    retention=logs.RetentionDays.ONE_WEEK,
    removal_policy=RemovalPolicy.DESTROY,
)
stock_role = iam.Role(self, "CheckStockRole", assumed_by=iam.ServicePrincipal("lambda.amazonaws.com"))
stock_logs.grant_write(stock_role)
```

And pass both to the function, after `code=...`:

```python
role=stock_role,
log_group=stock_logs,
```

:::
::: typescript
In `order-workflow-stack.ts`, add to the imports:

```typescript
import * as iam from "aws-cdk-lib/aws-iam";
import * as logs from "aws-cdk-lib/aws-logs";
```

Add this before the function:

```typescript
// The function's own log group, and a role that can only write there
const stockLogs = new logs.LogGroup(this, "CheckStockLogs", {
  retention: logs.RetentionDays.ONE_WEEK,
  removalPolicy: cdk.RemovalPolicy.DESTROY,
});
const stockRole = new iam.Role(this, "CheckStockRole", {
  assumedBy: new iam.ServicePrincipal("lambda.amazonaws.com"),
});
stockLogs.grantWrite(stockRole);
```

And pass both to the function, after `runtime: ...`:

```typescript
role: stockRole,
logGroup: stockLogs,
```

:::

### 3. Acknowledge the runtime (L1)

After the function:

::: python

```python
Validations.of(check_stock_function).acknowledge(
    Acknowledgment(
        id="AwsSolutions-L1",
        reason="Python 3.15 is in preview; 3.14 is the newest generally available runtime.",
    )
)
```

:::
::: typescript

```typescript
cdk.Validations.of(checkStockFunction).acknowledge({
  id: "AwsSolutions-L1",
  reason: "Node.js 26 is in preview; 24 is the newest generally available runtime.",
});
```

:::

### 4. Insist on SSL (SNS3)

Change the topic to:

::: python

```python
topic = sns.Topic(self, "ApprovalTopic", enforce_ssl=True)
```

:::
::: typescript

```typescript
const topic = new sns.Topic(this, "ApprovalTopic", { enforceSSL: true });
```

:::

That adds a **topic policy** that refuses any request not made over HTTPS. The state machine's calls already use HTTPS, so nothing else changes.

### 5. Logs and traces for the workflow (SF1 and SF2)

The console shows each execution's steps for 90 days. Logs keep them where you can search across executions and set alarms, and X-Ray shows each execution's calls to Lambda and DynamoDB on a timeline.

::: python
Add a log group before the state machine:

```python
workflow_logs = logs.LogGroup(
    self,
    "OrderWorkflowLogs",
    retention=logs.RetentionDays.ONE_WEEK,
    removal_policy=RemovalPolicy.DESTROY,
)
```

And add these to the state machine, after `query_language=...`:

```python
tracing_enabled=True,
logs=sfn.LogOptions(destination=workflow_logs, level=sfn.LogLevel.ALL, include_execution_data=True),
```

:::
::: typescript
Add a log group before the state machine:

```typescript
const workflowLogs = new logs.LogGroup(this, "OrderWorkflowLogs", {
  retention: logs.RetentionDays.ONE_WEEK,
  removalPolicy: cdk.RemovalPolicy.DESTROY,
});
```

And add these to the state machine, after `queryLanguage: ...`:

```typescript
tracingEnabled: true,
logs: { destination: workflowLogs, level: sfn.LogLevel.ALL, includeExecutionData: true },
```

:::

- **`LogLevel.ALL`** logs every event: each state entered and left, each retry, each catch.
- **`include_execution_data` / `includeExecutionData`** logs each state's input and output too. That's what you want while learning. For workflows that handle personal data, think twice: it copies that data into your logs.

Run `cdk synth` again. SF1 and SF2 have gone, and a new **IAM5** has appeared: `Resource::*` on the state machine's role. Logging and tracing need `logs:CreateLogDelivery`, `xray:PutTraceSegments` and a few more, and those actions [don't support resource-level permissions](https://docs.aws.amazon.com/step-functions/latest/dg/cw-logs.html). You'll acknowledge it next.

### 6. Acknowledge the two wildcards (IAM5)

After the state machine:

::: python

```python
Validations.of(state_machine.role).acknowledge(
    Acknowledgment(
        id="AwsSolutions-IAM5[Resource::*]",
        reason="X-Ray tracing and CloudWatch Logs delivery actions don't support resource-level permissions.",
    )
)
Validations.of(state_machine.role).acknowledge(
    Acknowledgment(
        id="AwsSolutions-IAM5[Resource::<CheckStockFunction65E363F2.Arn>:*]",
        reason="Lets the workflow invoke the stock function's versions and aliases; it's still one function.",
    )
)
```

:::
::: typescript

```typescript
cdk.Validations.of(stateMachine.role).acknowledge({
  id: "AwsSolutions-IAM5[Resource::*]",
  reason: "X-Ray tracing and CloudWatch Logs delivery actions don't support resource-level permissions.",
});
cdk.Validations.of(stateMachine.role).acknowledge({
  id: "AwsSolutions-IAM5[Resource::<CheckStockFunction65E363F2.Arn>:*]",
  reason: "Lets the workflow invoke the stock function's versions and aliases; it's still one function.",
});
```

:::

- **The `[...]` part** limits each acknowledgement to one wildcard. If a wider permission crept into the role later, cdk-nag would still stop it.
- **`<CheckStockFunction65E363F2.Arn>:*`** is how cdk-nag writes "this function's ARN, then `:*`". `LambdaInvoke` grants the function and `:*`, so the workflow can call a version or alias of it too. The `65E363F2` is a hash of the function's place in the stack, which is why it's the same in Python and TypeScript. Copy the exact ID from your `cdk synth` output if yours differs.

### Synthesise it

```bash
cdk synth
```

It succeeds now, with cdk-nag still on. Stuck? **Show solution** has the whole files. Then press **Check**.
