#!/usr/bin/env python3
import aws_cdk as cdk

from user_profile.user_profile_stack import UserProfileStack

app = cdk.App()
UserProfileStack(app, "UserProfile-Python")

app.synth()
