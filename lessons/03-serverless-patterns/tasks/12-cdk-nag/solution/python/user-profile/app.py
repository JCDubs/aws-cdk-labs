#!/usr/bin/env python3
import aws_cdk as cdk
from cdk_nag import AwsSolutionsChecks

from user_profile.user_profile_stack import UserProfileStack

app = cdk.App()
UserProfileStack(app, "UserProfile-Python")

# Check every stack against the AWS Solutions rules when the app synthesises
cdk.Validations.of(app).add_plugins(AwsSolutionsChecks(app))

app.synth()
