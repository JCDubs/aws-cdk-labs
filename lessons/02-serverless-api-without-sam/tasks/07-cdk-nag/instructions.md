## Turn on cdk-nag and fix what it finds

You met cdk-nag in lesson 0. Switch it on for this app, see what it finds, then fix or acknowledge each finding.

### 1. Turn it on

::: python
```bash
pip install cdk-nag
```

Add `cdk-nag` to `items-api/requirements.txt`. Then, in `items-api/app.py`, import it and add it after the stack:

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

Then, in `items-api/bin/items-api.ts`, import it and add it after the stack:

```typescript
import { AwsSolutionsChecks } from "cdk-nag";
```

```typescript
// Check every stack against the AWS Solutions rules when the app synthesises
cdk.Validations.of(app).addPlugins(new AwsSolutionsChecks(app));
```
:::

Run `cdk synth`. It fails with five rules:

| Finding | What it means | What you'll do |
| --- | --- | --- |
| **AwsSolutions-IAM4** | The function's role uses the managed policy `AWSLambdaBasicExecutionRole`, which can write to *any* log group | Fix: its own log group and role, as in lesson 0 |
| **AwsSolutions-IAM5** | The role's policy has a wildcard (`*`) resource: the X-Ray permissions | Acknowledge: X-Ray doesn't support anything narrower |
| **AwsSolutions-L1** | The function isn't on the newest runtime | Acknowledge: the newest is in preview |
| **AwsSolutions-APIG1** | The API has no access log | Fix: add one |
| **AwsSolutions-APIG4** | The API's routes have no authorisation (once per route) | Acknowledge: the tutorial's API is public on purpose |

### 2. A log group and role for the function (IAM4)

::: python
In `items_api_stack.py`, add to the imports:

```python
import json

from aws_cdk import Acknowledgment, Aws, CfnOutput, RemovalPolicy, Stack, Validations
from aws_cdk import aws_iam as iam
from aws_cdk import aws_logs as logs
```

Add this before the Powertools layer:

```python
        # The function's own log group, and a role that can only write there
        function_logs = logs.LogGroup(
            self,
            "ItemsFunctionLogs",
            retention=logs.RetentionDays.ONE_WEEK,
            removal_policy=RemovalPolicy.DESTROY,
        )
        role = iam.Role(self, "ItemsFunctionRole", assumed_by=iam.ServicePrincipal("lambda.amazonaws.com"))
        function_logs.grant_write(role)
```

And pass both to the function, after `layers=[powertools],`:

```python
            role=role,
            log_group=function_logs,
```
:::
::: typescript
In `items-api-stack.ts`, add to the imports:

```typescript
import * as iam from "aws-cdk-lib/aws-iam";
import * as logs from "aws-cdk-lib/aws-logs";
```

Add this before the function:

```typescript
    // The function's own log group, and a role that can only write there
    const functionLogs = new logs.LogGroup(this, "ItemsFunctionLogs", {
      retention: logs.RetentionDays.ONE_WEEK,
      removalPolicy: cdk.RemovalPolicy.DESTROY,
    });
    const role = new iam.Role(this, "ItemsFunctionRole", {
      assumedBy: new iam.ServicePrincipal("lambda.amazonaws.com"),
    });
    functionLogs.grantWrite(role);
```

And pass both to the function, after `runtime: ...`:

```typescript
      role,
      logGroup: functionLogs,
```
:::

The table grant from task 5 now adds its permissions to this role, so the function can still use the table. So does active tracing.

### 3. Acknowledge the X-Ray wildcard (IAM5)

Active tracing gives the role `xray:PutTraceSegments` and `xray:PutTelemetryRecords` on `*`. Those actions [don't support resource-level permissions](https://docs.aws.amazon.com/service-authorization/latest/reference/list_awsx-ray.html), so `*` is the only option. Record that on the role, after the `grant_write` / `grantWrite` line. The `[Resource::*]` part limits the acknowledgement to that one wildcard: if a wider permission ever crept in, cdk-nag would still catch it.

::: python
```python
        Validations.of(role).acknowledge(
            Acknowledgment(
                id="AwsSolutions-IAM5[Resource::*]",
                reason="X-Ray's PutTraceSegments and PutTelemetryRecords don't support resource-level permissions.",
            )
        )
```
:::
::: typescript
```typescript
    cdk.Validations.of(role).acknowledge({
      id: "AwsSolutions-IAM5[Resource::*]",
      reason: "X-Ray's PutTraceSegments and PutTelemetryRecords don't support resource-level permissions.",
    });
```
:::

### 4. Acknowledge the runtime (L1)

After the function:

::: python
```python
        Validations.of(items_function).acknowledge(
            Acknowledgment(
                id="AwsSolutions-L1",
                reason="Python 3.15 is in preview; 3.14 is the newest generally available runtime.",
            )
        )
```
:::
::: typescript
```typescript
    cdk.Validations.of(itemsFunction).acknowledge({
      id: "AwsSolutions-L1",
      reason: "Node.js 26 is in preview; 24 is the newest generally available runtime.",
    });
```
:::

### 5. Acknowledge the open routes (APIG4)

The tutorial's API has no sign-in, so you can call it with `curl`. That's a decision, so record it on the API, after the routes. An acknowledgement on a construct covers everything inside it, so this one covers all four routes:

::: python
```python
        Validations.of(api).acknowledge(
            Acknowledgment(
                id="AwsSolutions-APIG4",
                reason="Public on purpose, as in the tutorial, so you can call it with curl. It holds only test data.",
            )
        )
```
:::
::: typescript
```typescript
    cdk.Validations.of(api).acknowledge({
      id: "AwsSolutions-APIG4",
      reason: "Public on purpose, as in the tutorial, so you can call it with curl. It holds only test data.",
    });
```
:::

For a real API, you'd add an authoriser instead: Cognito user pools, JWTs or IAM. The Wild Rydes lesson adds one.

### 6. Add an access log (APIG1)

An **access log** records one line per request: who called which route, and what status they got. It's how you'd find out who's calling your API, or why they're getting errors.

The `HttpApi` construct is an **L2**: a friendly class built on **L1** classes, which map one-to-one to CloudFormation resources. Here you'll set the access log on the L1 stage underneath it, through `node.default_child` / `node.defaultChild`. That's the CDK's **escape hatch**: when an L2 doesn't offer a setting the way you need it, you reach the CloudFormation property directly. (The L2 stage does take `access_log_settings`, but in Python it has to be an object implementing an interface, not a plain dictionary. The escape hatch works the same in both languages.)

After the routes:

::: python
```python
        # Log every request the API receives, through the L1 stage underneath the L2
        access_logs = logs.LogGroup(
            self,
            "ItemsApiAccessLogs",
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
                    "ip": "$context.identity.sourceIp",
                    "requestTime": "$context.requestTime",
                }
            ),
        )
```
:::
::: typescript
```typescript
    // Log every request the API receives, through the L1 stage underneath the L2
    const accessLogs = new logs.LogGroup(this, "ItemsApiAccessLogs", {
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
        ip: "$context.identity.sourceIp",
        requestTime: "$context.requestTime",
      }),
    };
```
:::

The `format` is a JSON line built from API Gateway's `$context` [variables](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-logging-variables.html), so the log is easy to search.

### Synthesise it

```bash
cdk synth
```

It succeeds now, with cdk-nag still on. Stuck? **Show solution** has the whole file. Then press **Check**.
