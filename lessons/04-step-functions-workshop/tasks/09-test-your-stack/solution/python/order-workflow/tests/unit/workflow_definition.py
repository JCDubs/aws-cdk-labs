"""Helpers for testing the workflow's definition."""

import json

import aws_cdk as cdk
from aws_cdk.assertions import Template

from order_workflow.order_workflow_stack import OrderWorkflowStack

# Stand-ins for the names and ARNs CloudFormation fills in when it deploys
# (123456789012 is AWS's example account number)
STAND_INS = {
    "AWS::DynamoDB::GlobalTable": "orders",
    "AWS::Lambda::Function": "arn:aws:lambda:us-east-1:123456789012:function:check-stock",
    "AWS::SNS::Topic": "arn:aws:sns:us-east-1:123456789012:approvals",
}


def make_template() -> Template:
    return Template.from_stack(OrderWorkflowStack(cdk.App(), "TestStack"))


def workflow_definition(template: Template) -> dict:
    """The state machine's definition, with stand-ins for what CloudFormation fills in."""
    resources = template.to_json()["Resources"]
    machine = next(r for r in resources.values() if r["Type"] == "AWS::StepFunctions::StateMachine")
    parts = machine["Properties"]["DefinitionString"]["Fn::Join"][1]

    def fill_in(part):
        if isinstance(part, str):
            return part
        if part.get("Ref") == "AWS::Partition":
            return "aws"
        logical_id = part["Ref"] if "Ref" in part else part["Fn::GetAtt"][0]
        return STAND_INS[resources[logical_id]["Type"]]

    return json.loads("".join(fill_in(part) for part in parts))
