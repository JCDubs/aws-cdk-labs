#!/usr/bin/env python3
import aws_cdk as cdk

from items_api.items_api_stack import ItemsApiStack

app = cdk.App()
ItemsApiStack(app, "ItemsApi-Python")

app.synth()
