#!/usr/bin/env python3
import aws_cdk as cdk
from cdk_nag import AwsSolutionsChecks

from wild_rydes.wild_rydes_stack import WildRydesStack

app = cdk.App()
WildRydesStack(app, "WildRydes-Python")

# Check every stack against the AWS Solutions rules when the app synthesises
cdk.Validations.of(app).add_plugins(AwsSolutionsChecks(app))

app.synth()
