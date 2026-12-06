import { DynamoDBDocumentClient } from "@aws-sdk/lib-dynamodb";
import type { APIGatewayProxyEventV2 } from "aws-lambda";
import { handler } from "../functions/items";

// Replace DynamoDB with a mock, so the tests never call AWS
const send = jest.spyOn(DynamoDBDocumentClient.prototype, "send");
beforeEach(() => send.mockReset());

// A fake API Gateway event, with only the parts the handler reads
function request(routeKey: string, options: { id?: string; body?: unknown } = {}): APIGatewayProxyEventV2 {
  return {
    routeKey,
    pathParameters: options.id ? { id: options.id } : undefined,
    body: options.body === undefined ? undefined : JSON.stringify(options.body),
  } as unknown as APIGatewayProxyEventV2;
}

test("PUT /items saves the item", async () => {
  send.mockResolvedValueOnce({} as never);
  const response = await handler(request("PUT /items", { body: { id: "123", price: 12345, name: "myitem" } }));
  expect(response.statusCode).toBe(200);
  expect(JSON.parse(response.body!)).toBe("Put item 123");
  expect(send.mock.calls[0][0].input).toMatchObject({ Item: { id: "123", price: 12345, name: "myitem" } });
});

test("GET /items/{id} returns the item", async () => {
  send.mockResolvedValueOnce({ Item: { id: "123", price: 12345, name: "myitem" } } as never);
  const response = await handler(request("GET /items/{id}", { id: "123" }));
  expect(response.statusCode).toBe(200);
  expect(JSON.parse(response.body!)).toEqual({ id: "123", price: 12345, name: "myitem" });
});

test("GET /items/{id} answers 404 for a missing item", async () => {
  send.mockResolvedValueOnce({} as never);
  const response = await handler(request("GET /items/{id}", { id: "nope" }));
  expect(response.statusCode).toBe(404);
});

test("DELETE /items/{id} deletes the item", async () => {
  send.mockResolvedValueOnce({} as never);
  const response = await handler(request("DELETE /items/{id}", { id: "123" }));
  expect(response.statusCode).toBe(200);
  expect(send.mock.calls[0][0].input).toMatchObject({ Key: { id: "123" } });
});

test("PUT /items rejects a body without a price", async () => {
  const response = await handler(request("PUT /items", { body: { id: "123", name: "myitem" } }));
  expect(response.statusCode).toBe(400);
  expect(send).not.toHaveBeenCalled();
});
