#!/usr/bin/env python3
import aws_cdk as cdk
from cdk_nag import AwsSolutionsChecks

from items_api.items_api_stack import ItemsApiStack

app = cdk.App()
ItemsApiStack(app, "ItemsApi-Python")

# Check every stack against the AWS Solutions rules when the app synthesises
cdk.Validations.of(app).add_plugins(AwsSolutionsChecks(app))

app.synth()
