import * as cdk from "aws-cdk-lib";
import { Match, Template } from "aws-cdk-lib/assertions";
import { ItemsApiStack } from "../lib/items-api-stack";

function makeTemplate(): Template {
  const app = new cdk.App();
  return Template.fromStack(new ItemsApiStack(app, "TestStack"));
}

test("the table is keyed on id and deleted with the stack", () => {
  makeTemplate().hasResource("AWS::DynamoDB::GlobalTable", {
    Properties: { KeySchema: [{ AttributeName: "id", KeyType: "HASH" }] },
    DeletionPolicy: "Delete",
  });
});

test("the function knows the table's name and is traced", () => {
  makeTemplate().hasResourceProperties("AWS::Lambda::Function", {
    Runtime: "nodejs24.x",
    Environment: { Variables: { TABLE_NAME: Match.anyValue() } },
    TracingConfig: { Mode: "Active" },
  });
});

test("the API has the tutorial's four routes", () => {
  const template = makeTemplate();
  template.resourceCountIs("AWS::ApiGatewayV2::Route", 4);
  for (const routeKey of ["GET /items", "PUT /items", "GET /items/{id}", "DELETE /items/{id}"]) {
    template.hasResourceProperties("AWS::ApiGatewayV2::Route", { RouteKey: routeKey });
  }
});

test("the API logs every request", () => {
  makeTemplate().hasResourceProperties("AWS::ApiGatewayV2::Stage", {
    AccessLogSettings: { DestinationArn: Match.anyValue() },
  });
});

test("no managed policies", () => {
  makeTemplate().hasResourceProperties("AWS::IAM::Role", { ManagedPolicyArns: Match.absent() });
});
