import * as cdk from "aws-cdk-lib";
import { Template } from "aws-cdk-lib/assertions";
import { OrderWorkflowStack } from "../lib/order-workflow-stack";

// Stand-ins for the names and ARNs CloudFormation fills in when it deploys
// (123456789012 is AWS's example account number)
const STAND_INS: Record<string, string> = {
  "AWS::DynamoDB::GlobalTable": "orders",
  "AWS::Lambda::Function": "arn:aws:lambda:us-east-1:123456789012:function:check-stock",
  "AWS::SNS::Topic": "arn:aws:sns:us-east-1:123456789012:approvals",
};

type Resource = { Type: string; Properties: Record<string, unknown> };
type Token = { Ref?: string; "Fn::GetAtt"?: string[] };

export function makeTemplate(): Template {
  return Template.fromStack(new OrderWorkflowStack(new cdk.App(), "TestStack"));
}

// The state machine's definition, with stand-ins for what CloudFormation fills in
export function workflowDefinition(template: Template) {
  const resources: Record<string, Resource> = template.toJSON().Resources;
  const machine = Object.values(resources).find((r) => r.Type === "AWS::StepFunctions::StateMachine")!;
  const joined = machine.Properties.DefinitionString as { "Fn::Join": [string, (string | Token)[]] };
  const parts = joined["Fn::Join"][1].map((part) => {
    if (typeof part === "string") return part;
    if (part.Ref === "AWS::Partition") return "aws";
    const logicalId = part.Ref ?? part["Fn::GetAtt"]![0];
    return STAND_INS[resources[logicalId].Type];
  });
  return JSON.parse(parts.join(""));
}
