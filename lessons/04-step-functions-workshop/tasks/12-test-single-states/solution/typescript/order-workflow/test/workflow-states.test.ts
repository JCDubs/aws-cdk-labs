import { SFNClient, TestStateCommand } from "@aws-sdk/client-sfn";
import { makeTemplate, workflowDefinition } from "./workflow-definition";

// TestState is an AWS API: these tests need your AWS credentials, but no deployed stack
const signedIn = Boolean(process.env.AWS_PROFILE || process.env.AWS_ACCESS_KEY_ID);

(signedIn ? describe : describe.skip)("the workflow's states", () => {
  const client = new SFNClient({});
  let definition: string;

  beforeAll(() => {
    definition = JSON.stringify(workflowDefinition(makeTemplate()));
  }, 60_000);

  // Test one state of the workflow with Step Functions' TestState API
  function runState(stateName: string, variables: object, mock?: { errorOutput: { error: string; cause: string } }) {
    return client.send(
      new TestStateCommand({
        definition,
        stateName,
        input: "{}",
        variables: JSON.stringify(variables),
        inspectionLevel: "DEBUG",
        mock,
      }),
    );
  }

  test("big orders wait for approval", async () => {
    const result = await runState("NeedsApproval", { total: 150 });
    expect(result.nextState).toBe("WaitForApproval");
  });

  test("out-of-stock orders are rejected", async () => {
    const result = await runState(
      "CheckStock",
      { orderId: "order-1", items: [{ sku: "GADGET", quantity: 50, price: 10 }] },
      { errorOutput: { error: "OutOfStock", cause: "There are only 5 GADGET." } },
    );
    expect(result.status).toBe("CAUGHT_ERROR");
    expect(result.nextState).toBe("RejectOrder");
  });

  test("small orders are approved straight away", async () => {
    const result = await runState("NeedsApproval", { total: 40 });
    expect(result.nextState).toBe("ApproveOrder");
  });

  test("unanswered approvals are rejected", async () => {
    const result = await runState(
      "WaitForApproval",
      { orderId: "order-2", total: 150 },
      { errorOutput: { error: "States.Timeout", cause: "Nobody answered within an hour." } },
    );
    expect(result.status).toBe("CAUGHT_ERROR");
    expect(result.nextState).toBe("RejectOrder");
  });
});
