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
