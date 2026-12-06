import { randomUUID } from "node:crypto";
import { existsSync, readFileSync } from "node:fs";
import { join } from "node:path";

// `cdk deploy ... --outputs-file outputs.json` saves the stack's outputs in the project folder
const OUTPUTS = join(__dirname, "..", "outputs.json");

// The ApiUrl output from outputs.json, or undefined if you haven't deployed yet
function apiUrl(): string | undefined {
  if (!existsSync(OUTPUTS)) return undefined;
  const stacks = JSON.parse(readFileSync(OUTPUTS, "utf8")) as Record<string, Record<string, string>>;
  return Object.values(stacks).find((outputs) => outputs.ApiUrl)?.ApiUrl;
}

const url = apiUrl();
const describeIfDeployed = url ? describe : describe.skip;

// Call the deployed API and return the status code and the JSON it answered with
async function call(method: string, path: string, body?: unknown): Promise<[number, unknown]> {
  const response = await fetch(url + path, {
    method,
    headers: { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  return [response.status, await response.json()];
}

describeIfDeployed("the deployed API", () => {
  test("an item round trip", async () => {
    const item = { id: `test-${randomUUID().slice(0, 8)}`, price: 12345, name: "myitem" };
    expect(await call("PUT", "items", item)).toEqual([200, `Put item ${item.id}`]);
    expect(await call("GET", `items/${item.id}`)).toEqual([200, item]);
    expect((await call("GET", "items"))[1]).toContainEqual(item);
    expect(await call("DELETE", `items/${item.id}`)).toEqual([200, `Deleted item ${item.id}`]);
    expect((await call("GET", `items/${item.id}`))[0]).toBe(404);
  }, 30_000);
});
