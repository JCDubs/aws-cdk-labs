#!/usr/bin/env python3
import aws_cdk as cdk

from order_workflow.order_workflow_stack import OrderWorkflowStack

app = cdk.App()
OrderWorkflowStack(app, "OrderWorkflow-Python")

app.synth()
