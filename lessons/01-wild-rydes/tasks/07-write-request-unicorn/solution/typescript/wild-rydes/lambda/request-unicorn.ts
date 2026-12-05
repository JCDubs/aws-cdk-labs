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
