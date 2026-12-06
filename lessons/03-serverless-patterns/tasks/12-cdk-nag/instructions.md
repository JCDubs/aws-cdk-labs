## Turn on cdk-nag and fix what it finds

Switch on cdk-nag, as in lessons 0 and 2. Because your helper and constructs already build in what cdk-nag asked for last time (own roles and log groups, TLS-only queues, dead-letter queues), it finds less this time.

### 1. Turn it on

::: python
```bash
pip install cdk-nag
```

Add `cdk-nag` to `user-profile/requirements.txt`. Then, in `user-profile/app.py`, import it and add it after the stack:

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

Then, in `user-profile/bin/user-profile.ts`, import it and add it after the stack:

```typescript
import { AwsSolutionsChecks } from "cdk-nag";
```

```typescript
// Check every stack against the AWS Solutions rules when the app synthesises
cdk.Validations.of(app).addPlugins(new AwsSolutionsChecks(app));
```
:::

Run `cdk synth`. It fails with four rules:

| Finding | What it means | What you'll do |
| --- | --- | --- |
| **AwsSolutions-L1** | The functions aren't on the newest runtime (once per function) | Acknowledge in the helper: the newest is in preview |
| **AwsSolutions-SQS3** | The FailedAddresses queue has no dead-letter queue | Acknowledge in the FailureQueue construct: it *is* where failures go |
| **AwsSolutions-APIG1** | The API has no access log | Fix: add one, as in lesson 2 |
| **AwsSolutions-APIG4** | The routes have no authorisation (once per route) | Acknowledge: public on purpose |

Notice what's *not* there: no IAM4 (each function has its own role), no SQS4 (every queue refuses plain HTTP) and no SQS3 for the favourites failure queue (cdk-nag can see it's a dead-letter queue). Building the fixes into your helper and constructs means every function and queue gets them.

### 2. Acknowledge the runtime once, for every function (L1)

::: python
In `user_profile_stack.py`, add `Acknowledgment` and `Validations` to the `from aws_cdk import ...` line. Then, in `new_function`, before `return function`:

```python
        Validations.of(function).acknowledge(
            Acknowledgment(
                id="AwsSolutions-L1",
                reason="Python 3.15 is in preview; 3.14 is the newest generally available runtime.",
            )
        )
```
:::
::: typescript
In `user-profile-stack.ts`, in `newFunction`, before `return fn;`:

```typescript
    cdk.Validations.of(fn).acknowledge({
      id: "AwsSolutions-L1",
      reason: "Node.js 26 is in preview; 24 is the newest generally available runtime.",
    });
```
:::

### 3. Acknowledge SQS3 in the construct

cdk-nag can see that the favourites failure queue is a dead-letter queue, because another queue's redrive policy points at it. It can't see that the FailedAddresses queue is a Lambda on-failure destination, so it asks for a dead-letter queue *for* the queue of failures. A FailureQueue is always the end of the line, so the acknowledgement belongs in the construct, where it's written once and travels with it.

::: python
In `failure_queue.py`, change the first import to:

```python
from aws_cdk import Acknowledgment, Duration, Validations
```

And add this at the end of `__init__`:

```python
        Validations.of(self.queue).acknowledge(
            Acknowledgment(
                id="AwsSolutions-SQS3",
                reason="This queue is where failures end up, so it has no dead-letter queue of its own.",
            )
        )
```
:::
::: typescript
In `failure-queue.ts`, add this at the end of the constructor:

```typescript
    cdk.Validations.of(this.queue).acknowledge({
      id: "AwsSolutions-SQS3",
      reason: "This queue is where failures end up, so it has no dead-letter queue of its own.",
    });
```
:::

### 4. Acknowledge the open routes (APIG4)

After the two routes:

::: python
```python
        Validations.of(api).acknowledge(
            Acknowledgment(
                id="AwsSolutions-APIG4",
                reason="Public on purpose, so you can call it with curl. It holds only test data.",
            )
        )
```
:::
::: typescript
```typescript
    cdk.Validations.of(api).acknowledge({
      id: "AwsSolutions-APIG4",
      reason: "Public on purpose, so you can call it with curl. It holds only test data.",
    });
```
:::

### 5. Add an access log (APIG1)

As in lesson 2, set the access log on the L1 stage underneath the `HttpApi`, through the escape hatch. This time the format includes `$context.integrationErrorMessage`: when API Gateway can't hand a request to SQS or EventBridge, that's where the reason shows up, because there's no function log to look in.

::: python
Add `import json` as the first line of `user_profile_stack.py`. Then, after the APIG4 acknowledgement:

```python
        # Log every request the API receives, through the L1 stage underneath the L2
        access_logs = logs.LogGroup(
            self,
            "ProfileApiAccessLogs",
            retention=logs.RetentionDays.ONE_WEEK,
            removal_policy=RemovalPolicy.DESTROY,
        )
        cfn_stage = api.default_stage.node.default_child
        cfn_stage.access_log_settings = apigwv2.CfnStage.AccessLogSettingsProperty(
            destination_arn=access_logs.log_group_arn,
            format=json.dumps(
                {
                    "requestId": "$context.requestId",
                    "routeKey": "$context.routeKey",
                    "status": "$context.status",
                    "integrationError": "$context.integrationErrorMessage",
                }
            ),
        )
```
:::
::: typescript
After the APIG4 acknowledgement:

```typescript
    // Log every request the API receives, through the L1 stage underneath the L2
    const accessLogs = new logs.LogGroup(this, "ProfileApiAccessLogs", {
      retention: logs.RetentionDays.ONE_WEEK,
      removalPolicy: cdk.RemovalPolicy.DESTROY,
    });
    const cfnStage = api.defaultStage!.node.defaultChild as apigwv2.CfnStage;
    cfnStage.accessLogSettings = {
      destinationArn: accessLogs.logGroupArn,
      format: JSON.stringify({
        requestId: "$context.requestId",
        routeKey: "$context.routeKey",
        status: "$context.status",
        integrationError: "$context.integrationErrorMessage",
      }),
    };
```
:::

### Synthesise it

```bash
cdk synth
```

It succeeds now, with cdk-nag still on. Stuck? **Show solution** has every file. Then press **Check**.
