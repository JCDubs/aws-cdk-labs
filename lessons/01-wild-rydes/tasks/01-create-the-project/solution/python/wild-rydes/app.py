#!/usr/bin/env python3
import aws_cdk as cdk

from wild_rydes.wild_rydes_stack import WildRydesStack

app = cdk.App()
WildRydesStack(app, "WildRydes-Python")

app.synth()
