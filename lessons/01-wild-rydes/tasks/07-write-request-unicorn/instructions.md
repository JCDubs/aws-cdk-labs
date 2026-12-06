## Write the RequestUnicorn function

`RequestUnicorn` is the heart of Wild Rydes. API Gateway hands it the rider's request; it picks a unicorn from the fleet, records the ride in the table and answers with the unicorn and an ETA. The workshop pastes the code into the console with a Node.js 18 runtime and gives it a role with `AWSLambdaBasicExecutionRole` and an inline `dynamodb:PutItem` policy. You'll write it as a file in your project, on the newest generally available runtime, with a role that has no managed policy at all.

### 1. Write the handler

::: python
Create the file from the terminal, in the `wild-rydes` folder:

```bash
mkdir lambda
touch lambda/request_unicorn.py
```

Open `lambda/request_unicorn.py` from the explorer and write:

```python
"""RequestUnicorn: sends a unicorn to a signed-in rider and records the ride."""

import json
import os
import random
import uuid
from datetime import UTC, datetime

import boto3

rides = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])

FLEET = [
    {"Name": "Bucephalus", "Color": "Golden", "Gender": "Male"},
    {"Name": "Shadowfax", "Color": "White", "Gender": "Male"},
    {"Name": "Rocinante", "Color": "Yellow", "Gender": "Female"},
]


def handler(event, context):
    # API Gateway checked the rider's token; these are the claims inside it
    rider = event["requestContext"]["authorizer"]["claims"]["cognito:username"]
    pickup = json.loads(event["body"])["PickupLocation"]

    ride_id = str(uuid.uuid4())
    unicorn = random.choice(FLEET)
    print(f"Ride {ride_id}: {unicorn['Name']} picks up {rider} at {pickup}")

    rides.put_item(
        Item={
            "RideId": ride_id,
            "User": rider,
            "Unicorn": unicorn,
            "UnicornName": unicorn["Name"],
            "RequestTime": datetime.now(UTC).isoformat(),
        }
    )

    return {
        "statusCode": 201,
        "headers": {"Access-Control-Allow-Origin": os.environ["ALLOWED_ORIGIN"]},
        "body": json.dumps({"RideId": ride_id, "Unicorn": unicorn, "Eta": "30 seconds", "Rider": rider}),
    }
```

`boto3`, the AWS SDK for Python, is already in the Lambda runtime, so there's nothing to install.
:::
::: typescript
The handler uses the AWS SDK for JavaScript and the Lambda types, and the CDK uses **esbuild** to bundle it. Install them:

```bash
npm install @aws-sdk/client-dynamodb @aws-sdk/lib-dynamodb
npm install --save-dev esbuild @types/aws-lambda
```

(Without esbuild in the project, the CDK would try to bundle with Docker instead.) Then create the file from the terminal, in the `wild-rydes` folder:

```bash
mkdir lambda
touch lambda/request-unicorn.ts
```

Open `lambda/request-unicorn.ts` from the explorer and write:

```typescript
// RequestUnicorn: sends a unicorn to a signed-in rider and records the ride.
import { randomUUID } from "node:crypto";
import { DynamoDBClient } from "@aws-sdk/client-dynamodb";
import { DynamoDBDocumentClient, PutCommand } from "@aws-sdk/lib-dynamodb";
import type { APIGatewayProxyEvent, APIGatewayProxyResult } from "aws-lambda";

const rides = DynamoDBDocumentClient.from(new DynamoDBClient({}));

const FLEET = [
  { Name: "Bucephalus", Color: "Golden", Gender: "Male" },
  { Name: "Shadowfax", Color: "White", Gender: "Male" },
  { Name: "Rocinante", Color: "Yellow", Gender: "Female" },
];

export async function handler(event: APIGatewayProxyEvent): Promise<APIGatewayProxyResult> {
  // API Gateway checked the rider's token; these are the claims inside it
  const rider: string = event.requestContext.authorizer?.claims["cognito:username"];
  const pickup = JSON.parse(event.body ?? "{}").PickupLocation;

  const rideId = randomUUID();
  const unicorn = FLEET[Math.floor(Math.random() * FLEET.length)];
  console.log(`Ride ${rideId}: ${unicorn.Name} picks up ${rider} at`, pickup);

  await rides.send(
    new PutCommand({
      TableName: process.env.TABLE_NAME,
      Item: {
        RideId: rideId,
        User: rider,
        Unicorn: unicorn,
        UnicornName: unicorn.Name,
        RequestTime: new Date().toISOString(),
      },
    }),
  );

  return {
    statusCode: 201,
    headers: { "Access-Control-Allow-Origin": process.env.ALLOWED_ORIGIN ?? "" },
    body: JSON.stringify({ RideId: rideId, Unicorn: unicorn, Eta: "30 seconds", Rider: rider }),
  };
}
```
:::

How it works:

- **The rider comes from the token, not the request.** API Gateway checks the rider's Cognito token before the function runs (next task) and passes the token's claims in `requestContext.authorizer.claims`. Nobody can request a ride in someone else's name.
- **The table's name comes from an environment variable,** `TABLE_NAME`, which the stack sets. The function never hard-codes it.
- **The answer** is what the workshop's function returns: HTTP 201 (created) and a body with the `RideId`, the `Unicorn`, an `Eta` and the `Rider`. The `Access-Control-Allow-Origin` header tells the browser your website may read it.

### 2. Add the function to the stack

As in lesson 0, the function gets its own log group and a role you build up with grants.

::: python
Add the imports:

```python
from aws_cdk import aws_iam as iam
from aws_cdk import aws_lambda as lambda_
```

Then, after the table:

```python
        # RequestUnicorn: picks a unicorn and records the ride
        log_group = logs.LogGroup(
            self,
            "RequestUnicornLogs",
            retention=logs.RetentionDays.ONE_WEEK,
            removal_policy=RemovalPolicy.DESTROY,
        )
        role = iam.Role(self, "RequestUnicornRole", assumed_by=iam.ServicePrincipal("lambda.amazonaws.com"))
        log_group.grant_write(role)
        rides.grant(role, "dynamodb:PutItem")

        request_unicorn = lambda_.Function(
            self,
            "RequestUnicorn",
            runtime=lambda_.Runtime.PYTHON_3_14,
            handler="request_unicorn.handler",
            code=lambda_.Code.from_asset("lambda"),
            role=role,
            log_group=log_group,
            environment={"TABLE_NAME": rides.table_name, "ALLOWED_ORIGIN": website_url},
        )
```

`Code.from_asset("lambda")` zips the `lambda` folder and uploads it when you deploy; `handler="request_unicorn.handler"` means "the `handler` function in `request_unicorn.py`".
:::
::: typescript
Add the imports:

```typescript
import * as iam from "aws-cdk-lib/aws-iam";
import * as lambda from "aws-cdk-lib/aws-lambda";
import * as nodejs from "aws-cdk-lib/aws-lambda-nodejs";
```

Then, after the table:

```typescript
    // RequestUnicorn: picks a unicorn and records the ride
    const logGroup = new logs.LogGroup(this, "RequestUnicornLogs", {
      retention: logs.RetentionDays.ONE_WEEK,
      removalPolicy: cdk.RemovalPolicy.DESTROY,
    });
    const role = new iam.Role(this, "RequestUnicornRole", {
      assumedBy: new iam.ServicePrincipal("lambda.amazonaws.com"),
    });
    logGroup.grantWrite(role);
    rides.grant(role, "dynamodb:PutItem");

    const requestUnicorn = new nodejs.NodejsFunction(this, "RequestUnicorn", {
      runtime: lambda.Runtime.NODEJS_24_X,
      entry: "lambda/request-unicorn.ts",
      role,
      logGroup,
      environment: { TABLE_NAME: rides.tableName, ALLOWED_ORIGIN: websiteUrl },
    });
```

`NodejsFunction` bundles `lambda/request-unicorn.ts` and the SDK libraries it imports into one small JavaScript file with esbuild, every time you synthesise. It looks for an exported `handler` by default.
:::

The permissions are the point of this task:

- **`grant_write` / `grantWrite`** lets the function write its logs, and only to its own log group.
- **`rides.grant(role, "dynamodb:PutItem")`** allows exactly one action, on exactly this table. The workshop's inline policy does the same, but you'd write its JSON and the table's ARN by hand. (`grant_write_data` / `grantWriteData` would also work, but it allows updates and deletes the function never makes.)
- **`ALLOWED_ORIGIN`** is the site's address from task 4: the same token, so the function only ever trusts your own CloudFront domain.

### Run cdk-nag

```bash
cdk synth
```

cdk-nag finds **AwsSolutions-L1** on the function: the newest runtime it knows is still in preview. Acknowledge it after the function, as in lesson 0:

::: python
```python
        Validations.of(request_unicorn).acknowledge(
            Acknowledgment(
                id="AwsSolutions-L1",
                reason="Python 3.15 is in preview; 3.14 is the newest generally available runtime.",
            )
        )
```
:::
::: typescript
```typescript
    cdk.Validations.of(requestUnicorn).acknowledge({
      id: "AwsSolutions-L1",
      reason: "Node.js 26 is in preview; 24 is the newest generally available runtime.",
    });
```
:::

Run `cdk synth` again until it succeeds, then press **Check**.
