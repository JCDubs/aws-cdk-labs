## Add the Lambda function

Now give the handler a function, tell it where the table is, and let it use the table.

::: python
In `items-api/items_api/items_api_stack.py`, update the imports:

```python
from aws_cdk import Aws, RemovalPolicy, Stack
from aws_cdk import aws_dynamodb as dynamodb
from aws_cdk import aws_lambda as lambda_
```

Then add this after the table:

```python
        # Powertools for AWS Lambda, from the Lambda layer AWS publishes in every Region
        powertools = lambda_.LayerVersion.from_layer_version_arn(
            self,
            "Powertools",
            f"arn:aws:lambda:{Aws.REGION}:017000801446:layer:AWSLambdaPowertoolsPythonV3-python314-x86_64:44",
        )

        # One function handles every route, as in the tutorial
        items_function = lambda_.Function(
            self,
            "ItemsFunction",
            runtime=lambda_.Runtime.PYTHON_3_14,
            handler="items.handler",
            code=lambda_.Code.from_asset("functions"),
            layers=[powertools],
            tracing=lambda_.Tracing.ACTIVE,
            environment={
                "TABLE_NAME": table.table_name,
                "POWERTOOLS_SERVICE_NAME": "items-api",
            },
        )

        # Let the function read and write the table's items, and nothing else in DynamoDB
        table.grant_read_write_data(items_function)
```

### What each part does

- **`Code.from_asset("functions")`** zips the `functions` folder and uploads it when you deploy. Lesson 0 used inline code; a real handler belongs in a file.
- **`handler="items.handler"`** means the `handler` function in `items.py`.
- **The Powertools layer.** A **layer** is a zip of libraries Lambda adds to your function. AWS publishes Powertools as a layer in every Region, so you don't bundle it yourself. `Aws.REGION` fills in your stack's Region when it deploys, which keeps the stack environment-agnostic. The ARN comes from the [Powertools install page](https://docs.aws.amazon.com/powertools/python/latest/getting-started/install/); `44` is the layer's version.
:::
::: typescript
In `items-api/lib/items-api-stack.ts`, add the imports:

```typescript
import * as lambda from "aws-cdk-lib/aws-lambda";
import { NodejsFunction } from "aws-cdk-lib/aws-lambda-nodejs";
```

Then add this after the table:

```typescript
    // One function handles every route, as in the tutorial
    const itemsFunction = new NodejsFunction(this, "ItemsFunction", {
      entry: "functions/items.ts",
      runtime: lambda.Runtime.NODEJS_24_X,
      tracing: lambda.Tracing.ACTIVE,
      environment: {
        TABLE_NAME: table.tableName,
        POWERTOOLS_SERVICE_NAME: "items-api",
      },
    });

    // Let the function read and write the table's items, and nothing else in DynamoDB
    table.grantReadWriteData(itemsFunction);
```

### What each part does

- **`NodejsFunction`** is a Lambda function that bundles its own code. When you synthesise, it runs esbuild on `functions/items.ts`: it compiles the TypeScript and pulls in the libraries it imports (Powertools) into one small file. The AWS SDK is left out, because Lambda's runtime already has it.
- **`entry`** is the handler file. It exports `handler`, which `NodejsFunction` uses by default.
:::

- **`TABLE_NAME`** passes the table's real name into the function's environment, where the handler reads it. In the template, it's a reference (`Ref`) to the table, so CloudFormation fills it in.
- **`POWERTOOLS_SERVICE_NAME`** is the service name Powertools adds to every log line and metric.
- **Active tracing** tells Lambda to send a trace to X-Ray for each invocation, which the Tracer adds the DynamoDB calls to. The CDK also gives the function's role permission to send traces. (API Gateway can only trace REST APIs, not HTTP APIs, so traces start at the function.)
- **The grant** replaces the tutorial's "Simple microservice permissions" policy template. It adds an IAM policy to the function's role that allows the item actions (`GetItem`, `PutItem`, `DeleteItem`, `Scan` and so on) on *this* table only.

### Synthesise it

```bash
cdk synth
```

::: typescript
First you'll see esbuild bundle the handler (`Bundling asset ItemsApi-TypeScript/ItemsFunction/...`).
:::
In the template, find the `AWS::IAM::Policy`: the DynamoDB statement's `Resource` points at your table's ARN, not `*`. The X-Ray statement does use `*`; you'll see why in task 7. Then press **Check**.
