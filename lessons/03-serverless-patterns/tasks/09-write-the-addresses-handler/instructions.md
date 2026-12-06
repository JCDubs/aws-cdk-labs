## Write the addresses handler

Now the second pattern. Addresses travel as **events** on an EventBridge bus: "an address was added". A rule will send each one to this function, one event per call.

::: python
Create `user-profile/functions/addresses.py` and write:

```python
import os
from datetime import UTC, datetime

import boto3
from aws_lambda_powertools import Logger

logger = Logger()
table = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])
FIELDS = ("userId", "addressId", "line1", "city", "postcode")


@logger.inject_lambda_context
def handler(event, context):
    # EventBridge puts what the API received in the event's detail
    address = event["detail"]
    missing = [field for field in FIELDS if not address.get(field)]
    if missing:
        raise ValueError(f"The address is missing {', '.join(missing)}.")
    table.put_item(
        Item={
            **{field: address[field] for field in FIELDS},
            "itemId": f"address#{address['addressId']}",
            "addedAt": datetime.now(UTC).isoformat(),
        }
    )
    logger.info("Saved an address", user_id=address["userId"], address_id=address["addressId"])
```
:::
::: typescript
Create `user-profile/functions/addresses.ts` and write:

```typescript
import { Logger } from "@aws-lambda-powertools/logger";
import { DynamoDBClient } from "@aws-sdk/client-dynamodb";
import { DynamoDBDocumentClient, PutCommand } from "@aws-sdk/lib-dynamodb";
import type { Context, EventBridgeEvent } from "aws-lambda";

const logger = new Logger();
const dynamo = DynamoDBDocumentClient.from(new DynamoDBClient({}));
const tableName = process.env.TABLE_NAME;
const FIELDS = ["userId", "addressId", "line1", "city", "postcode"] as const;

type Address = Record<(typeof FIELDS)[number], string>;

export const handler = async (event: EventBridgeEvent<"AddressAdded", Address>, context: Context) => {
  logger.addContext(context);
  // EventBridge puts what the API received in the event's detail
  const address = event.detail;
  const missing = FIELDS.filter((field) => !address[field]);
  if (missing.length > 0) {
    throw new Error(`The address is missing ${missing.join(", ")}.`);
  }
  await dynamo.send(
    new PutCommand({
      TableName: tableName,
      Item: {
        ...address,
        itemId: `address#${address.addressId}`,
        addedAt: new Date().toISOString(),
      },
    }),
  );
  logger.info("Saved an address", { userId: address.userId, addressId: address.addressId });
};
```
:::

### What each part does

- **`detail`.** An EventBridge event is an envelope: `source`, `detail-type`, a time, an ID and so on. What the caller sent sits in `detail`. The API will put the request body there (task 11).
- **The checks.** An address needs all five fields. If one is missing, the handler raises an error.
- **Why raise?** EventBridge invokes Lambda **asynchronously**: it hands the event over and doesn't wait for the answer. When the function fails, *Lambda* keeps the event and tries again, then, when it runs out of tries, sends it to a **destination** you choose. You'll set both in the next task. Raising the error is how the function says "this one failed".
- **No batch utility.** Each call gets one event, so there's no batch to report on.
- **`itemId`** is `address#` followed by the address's ID, so sending the same address again updates it rather than adding a copy.

Press **Check**.
