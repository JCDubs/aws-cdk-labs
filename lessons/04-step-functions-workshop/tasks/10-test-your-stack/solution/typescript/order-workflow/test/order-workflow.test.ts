import { Match } from "aws-cdk-lib/assertions";
import { makeTemplate, workflowDefinition } from "./workflow-definition";

test("the table is keyed on orderId and deleted with the stack", () => {
  makeTemplate().hasResource("AWS::DynamoDB::GlobalTable", {
    Properties: { KeySchema: [{ AttributeName: "orderId", KeyType: "HASH" }] },
    DeletionPolicy: "Delete",
  });
});

test("the workflow is logged and traced", () => {
  makeTemplate().hasResourceProperties("AWS::StepFunctions::StateMachine", {
    LoggingConfiguration: Match.objectLike({ Level: "ALL" }),
    TracingConfiguration: { Enabled: true },
  });
});

test("stock checks retry when the service is down", () => {
  const states = workflowDefinition(makeTemplate()).States;
  const checkItem = states.CheckStock.ItemProcessor.States.CheckItem;
  expect(checkItem.Retry).toContainEqual({
    ErrorEquals: ["StockServiceUnavailable"],
    IntervalSeconds: 1,
    MaxAttempts: 3,
    BackoffRate: 2,
    JitterStrategy: "FULL",
  });
});

test("out-of-stock orders are rejected", () => {
  const catches = workflowDefinition(makeTemplate()).States.CheckStock.Catch;
  expect(catches[0].ErrorEquals).toEqual(["OutOfStock"]);
  expect(catches[0].Next).toBe("RejectOrder");
});

test("approval waits for a task token", () => {
  const wait = workflowDefinition(makeTemplate()).States.WaitForApproval;
  expect(wait.Resource).toMatch(/:states:::sns:publish\.waitForTaskToken$/);
  expect(wait.TimeoutSeconds).toBe(3600);
});
