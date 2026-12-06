## Write the favourites handler

Lambda reads the favourites queue for you and calls your function with a **batch** of messages, up to ten at a time. The handler saves each one as an item in the table.

The tricky part is failure. By default, if your function throws an error, the *whole batch* counts as failed, and every message in it comes back to be tried again, including the ones you'd already saved. With **partial batch responses**, the function tells SQS exactly which messages failed, and only those come back. [Powertools for AWS Lambda](https://docs.aws.amazon.com/powertools/) has a batch utility that does the bookkeeping.

### 1. Install the handler's libraries

::: python
With the virtual environment active:

```bash
pip install boto3 aws-lambda-powertools
```

In Lambda, both come from the runtime and a layer (next task). Locally, you need them so your editor understands the code, and for any handler tests you add. Add them to `user-profile/requirements-dev.txt`, under `pytest`:

```text
boto3
aws-lambda-powertools
```
:::
::: typescript
```bash
npm install @aws-lambda-powertools/batch @aws-lambda-powertools/logger @aws-sdk/client-dynamodb @aws-sdk/lib-dynamodb
npm install --save-dev esbuild @types/aws-lambda
```

- **`@aws-lambda-powertools/batch`** and **`logger`** are the [Powertools](https://docs.aws.amazon.com/powertools/typescript/latest/) batch utility and logger.
- **`@aws-sdk/client-dynamodb`** and **`@aws-sdk/lib-dynamodb`** are the AWS SDK v3 for DynamoDB. Lambda's runtime includes the SDK, so it won't be bundled.
- **esbuild** bundles the handler when the CDK synthesises, and **`@types/aws-lambda`** describes the events Lambda sends, as in lesson 2.
:::

### 2. Write the handler

In the `user-profile` folder:

::: python
```bash
mkdir functions
touch functions/favourites.py
```

(In PowerShell, `New-Item functions/favourites.py`.) Open it from the explorer and write:

```python
import json
import os
from datetime import UTC, datetime

import boto3
from aws_lambda_powertools import Logger
from aws_lambda_powertools.utilities.batch import BatchProcessor, EventType, process_partial_response
from aws_lambda_powertools.utilities.data_classes.sqs_event import SQSRecord

logger = Logger()
processor = BatchProcessor(event_type=EventType.SQS)
table = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])


def save_favourite(record: SQSRecord) -> None:
    """Save one message. Raising an error marks just this message as failed."""
    favourite = json.loads(record.body)
    user_id = favourite.get("userId")
    property_id = favourite.get("propertyId")
    if not user_id or not property_id:
        raise ValueError("A favourite needs a userId and a propertyId.")
    table.put_item(
        Item={
            "userId": user_id,
            "itemId": f"favourite#{property_id}",
            "propertyId": property_id,
            "addedAt": datetime.now(UTC).isoformat(),
        }
    )
    logger.info("Saved a favourite", user_id=user_id, property_id=property_id)


@logger.inject_lambda_context
def handler(event, context):
    # Process each message in the batch, and tell SQS which ones failed
    return process_partial_response(event=event, record_handler=save_favourite, processor=processor, context=context)
```
:::
::: typescript
```bash
mkdir functions
touch functions/favourites.ts
```

(In PowerShell, `New-Item functions/favourites.ts`.) Open it from the explorer and write:

```typescript
import { BatchProcessor, EventType, processPartialResponse } from "@aws-lambda-powertools/batch";
import { Logger } from "@aws-lambda-powertools/logger";
import { DynamoDBClient } from "@aws-sdk/client-dynamodb";
import { DynamoDBDocumentClient, PutCommand } from "@aws-sdk/lib-dynamodb";
import type { Context, SQSEvent, SQSRecord } from "aws-lambda";

const logger = new Logger();
const processor = new BatchProcessor(EventType.SQS);
const dynamo = DynamoDBDocumentClient.from(new DynamoDBClient({}));
const tableName = process.env.TABLE_NAME;

// Save one message. Throwing an error marks just this message as failed.
async function saveFavourite(record: SQSRecord): Promise<void> {
  const favourite = JSON.parse(record.body);
  const userId = favourite.userId;
  const propertyId = favourite.propertyId;
  if (!userId || !propertyId) {
    throw new Error("A favourite needs a userId and a propertyId.");
  }
  await dynamo.send(
    new PutCommand({
      TableName: tableName,
      Item: {
        userId,
        itemId: `favourite#${propertyId}`,
        propertyId,
        addedAt: new Date().toISOString(),
      },
    }),
  );
  logger.info("Saved a favourite", { userId, propertyId });
}

export const handler = async (event: SQSEvent, context: Context) => {
  logger.addContext(context);
  // Process each message in the batch, and tell SQS which ones failed
  return await processPartialResponse(event, saveFavourite, processor, { context });
};
```
:::

### What each part does

- **The message body** is exactly what the caller sent to `POST /favourites`: the API will put the request body on the queue as it is (task 8). Here it's JSON such as `{"userId": "user-1", "propertyId": "property-1"}`.
- **`BatchProcessor`** with the SQS event type knows how SQS messages are shaped.
- **The record handler** saves one message. If it raises an error, Powertools marks *that message* as failed and carries on with the rest.
- **The partial response** is what the handler returns: a list of the message IDs that failed (`batchItemFailures`). SQS deletes the rest and makes the failed ones visible again later, to be retried. You'll switch this on for the queue in task 7; without that, Lambda ignores the list.
- **The checks** reject a favourite without a `userId` or `propertyId`. A message like that will never succeed, however often it's retried: in task 16 you'll watch where it ends up.
- **`itemId`** is `favourite#` followed by the property, so saving the same favourite twice overwrites one item rather than making two. That matters because SQS delivers each message *at least once*: now and then, the same message arrives twice.
- **`TABLE_NAME`** comes from the function's environment, which the stack sets in the next task.

Nothing runs this code yet. Press **Check**.
