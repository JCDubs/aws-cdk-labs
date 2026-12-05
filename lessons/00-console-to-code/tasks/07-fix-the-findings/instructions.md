## Fix what cdk-nag found

Fix the findings properly where you can, and acknowledge the rest with a reason a reviewer can read. Never just switch a rule off.

### 1. Give the function its own log group and role (fixes IAM4)

Instead of the broad managed policy, create a **log group** for the function and a **role** that may only write to it. The log group also gets a retention period (CloudWatch keeps logs forever by default, which costs money) and is deleted with the stack.

::: python
Update the imports at the top of `hello-cdk/hello_cdk/hello_cdk_stack.py`:

```python
from aws_cdk import Acknowledgment, CfnOutput, RemovalPolicy, Stack, Validations
from aws_cdk import aws_iam as iam
from aws_cdk import aws_lambda as lambda_
from aws_cdk import aws_logs as logs
```

Add these **before** your function:

```python
        # Keep the function's logs for a week, and delete them with the stack
        log_group = logs.LogGroup(
            self,
            "HelloWorldLogs",
            retention=logs.RetentionDays.ONE_WEEK,
            removal_policy=RemovalPolicy.DESTROY,
        )

        # A role that can write to that log group and nothing else
        role = iam.Role(self, "HelloWorldRole", assumed_by=iam.ServicePrincipal("lambda.amazonaws.com"))
        log_group.grant_write(role)
```

Then pass both to the function as two new keyword arguments, after `handler=...`:

```python
        my_function = lambda_.Function(
            self,
            "HelloWorldFunction",
            runtime=lambda_.Runtime.PYTHON_3_14,
            handler="index.handler",
            role=role,  # new
            log_group=log_group,  # new
            code=lambda_.Code.from_inline(
                # ... your code, unchanged
            ),
        )
```
:::
::: typescript
Update the imports at the top of `hello-cdk/lib/hello-cdk-stack.ts`:

```typescript
import * as iam from "aws-cdk-lib/aws-iam";
import * as logs from "aws-cdk-lib/aws-logs";
```

Add these **before** your function:

```typescript
    // Keep the function's logs for a week, and delete them with the stack
    const logGroup = new logs.LogGroup(this, "HelloWorldLogs", {
      retention: logs.RetentionDays.ONE_WEEK,
      removalPolicy: cdk.RemovalPolicy.DESTROY,
    });

    // A role that can write to that log group and nothing else
    const role = new iam.Role(this, "HelloWorldRole", {
      assumedBy: new iam.ServicePrincipal("lambda.amazonaws.com"),
    });
    logGroup.grantWrite(role);
```

Then pass both to the function as two new properties, after `handler: ...`:

```typescript
    const myFunction = new lambda.Function(this, "HelloWorldFunction", {
      runtime: lambda.Runtime.NODEJS_24_X,
      handler: "index.handler",
      role, // new
      logGroup, // new
      code: lambda.Code.fromInline(`
        // ... your code, unchanged
      `),
    });
```

(`role` on its own is shorthand for `role: role`.)
:::

`grant_write` / `grantWrite` is how the CDK does least privilege: it adds exactly the permissions needed (`logs:CreateLogStream` and `logs:PutLogEvents` on that log group), so you never write IAM JSON by hand.

### 2. Acknowledge the runtime finding (L1)

The newest runtimes cdk-nag knows about are still in preview, so using the newest *generally available* one is the right call. Record that decision on the function, after it's defined:

::: python
```python
        Validations.of(my_function).acknowledge(
            Acknowledgment(
                id="AwsSolutions-L1",
                reason="Python 3.15 is in preview; 3.14 is the newest generally available runtime.",
            )
        )
```
:::
::: typescript
```typescript
    cdk.Validations.of(myFunction).acknowledge({
      id: "AwsSolutions-L1",
      reason: "Node.js 26 is in preview; 24 is the newest generally available runtime.",
    });
```
:::

Run `cdk synth` in the terminal: it should succeed now, with cdk-nag still on. Then press **Check**.
