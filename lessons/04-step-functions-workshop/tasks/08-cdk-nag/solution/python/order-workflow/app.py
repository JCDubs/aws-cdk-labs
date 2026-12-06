#!/usr/bin/env python3
import aws_cdk as cdk
from cdk_nag import AwsSolutionsChecks

from order_workflow.order_workflow_stack import OrderWorkflowStack

app = cdk.App()
OrderWorkflowStack(app, "OrderWorkflow-Python")

# Check every stack against the AWS Solutions rules when the app synthesises
cdk.Validations.of(app).add_plugins(AwsSolutionsChecks(app))

app.synth()
