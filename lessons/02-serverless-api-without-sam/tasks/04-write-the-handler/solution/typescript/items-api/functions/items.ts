import { Logger } from "@aws-lambda-powertools/logger";
import { Metrics, MetricUnit } from "@aws-lambda-powertools/metrics";
import { Tracer } from "@aws-lambda-powertools/tracer";
import { DynamoDBClient } from "@aws-sdk/client-dynamodb";
import { DeleteCommand, DynamoDBDocumentClient, GetCommand, PutCommand, ScanCommand } from "@aws-sdk/lib-dynamodb";
import type { APIGatewayProxyEventV2, APIGatewayProxyStructuredResultV2 } from "aws-lambda";

// Created once per Lambda environment, then reused by every request it handles
const logger = new Logger();
const tracer = new Tracer();
const metrics = new Metrics({ namespace: "ItemsApi" });
// Wrapping the client traces its calls, so each DynamoDB request shows up in X-Ray
const dynamo = DynamoDBDocumentClient.from(tracer.captureAWSv3Client(new DynamoDBClient({})));
const tableName = process.env.TABLE_NAME;

type Item = { id: string; price: number; name: string };

// Every answer is JSON, as in the tutorial
function respond(statusCode: number, body: unknown): APIGatewayProxyStructuredResultV2 {
  return {
    statusCode,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  };
}

// The request body as an item, or undefined if it isn't one
function parseItem(body: string | undefined): Item | undefined {
  try {
    const item = JSON.parse(body ?? "");
    if (typeof item.id === "string" && typeof item.name === "string" && typeof item.price === "number") {
      return { id: item.id, price: item.price, name: item.name };
    }
  } catch {
    // not JSON: fall through
  }
  return undefined;
}

export const handler = async (event: APIGatewayProxyEventV2): Promise<APIGatewayProxyStructuredResultV2> => {
  try {
    return await handleRequest(event);
  } finally {
    metrics.publishStoredMetrics(); // sends the metrics this request added, when it finishes
  }
};

async function handleRequest(event: APIGatewayProxyEventV2): Promise<APIGatewayProxyStructuredResultV2> {
  logger.info("Handling request", { routeKey: event.routeKey });
  const id = event.pathParameters?.id;

  switch (event.routeKey) {
    case "PUT /items": {
      const item = parseItem(event.body);
      if (!item) {
        return respond(400, "Send JSON with an id (string), a price (number) and a name (string).");
      }
      await dynamo.send(new PutCommand({ TableName: tableName, Item: item }));
      metrics.addMetric("ItemPut", MetricUnit.Count, 1);
      return respond(200, `Put item ${item.id}`);
    }
    case "GET /items": {
      const result = await dynamo.send(new ScanCommand({ TableName: tableName }));
      return respond(200, result.Items ?? []);
    }
    case "GET /items/{id}": {
      const result = await dynamo.send(new GetCommand({ TableName: tableName, Key: { id } }));
      return result.Item ? respond(200, result.Item) : respond(404, `Item ${id} not found`);
    }
    case "DELETE /items/{id}": {
      await dynamo.send(new DeleteCommand({ TableName: tableName, Key: { id } }));
      metrics.addMetric("ItemDeleted", MetricUnit.Count, 1);
      return respond(200, `Deleted item ${id}`);
    }
    default:
      return respond(400, `Unsupported route: "${event.routeKey}"`);
  }
}
