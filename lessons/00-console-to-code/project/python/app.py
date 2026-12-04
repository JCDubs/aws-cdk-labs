#!/usr/bin/env python3
"""The CDK app: it creates the stacks and synthesises them when the CLI runs it."""

import aws_cdk as cdk

from hello_cdk.hello_cdk_stack import HelloCdkStack

app = cdk.App()
HelloCdkStack(app, "HelloCdk-Python")

app.synth()
