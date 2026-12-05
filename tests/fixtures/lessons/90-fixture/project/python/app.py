import aws_cdk as cdk

from fixture.fixture_stack import FixtureStack

app = cdk.App()
FixtureStack(app, "Fixture-Python")
app.synth()
