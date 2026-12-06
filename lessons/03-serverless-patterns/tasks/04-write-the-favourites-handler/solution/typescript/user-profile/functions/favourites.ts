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
