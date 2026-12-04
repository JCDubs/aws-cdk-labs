#!/usr/bin/env python3
import aws_cdk as cdk

from hello_cdk.hello_cdk_stack import HelloCdkStack

app = cdk.App()
# The construct ID becomes the stack's name in CloudFormation.
HelloCdkStack(app, "HelloCdk-Python")

app.synth()
