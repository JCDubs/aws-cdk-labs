import json

from labkit.checks import fail, run


@run
def check(ctx):
    app = ctx.synth()
    stack = ctx.stack_name("WildRydes")
    deployments = app.resources("Custom::CDKBucketDeployment", stack=stack)
    if not deployments:
        fail("The BucketDeployment has gone. Keep the one from task 4.")
    deployment = next(iter(deployments.values()))["Properties"]
    if len(deployment.get("SourceObjectKeys", [])) < 2:
        fail('Add a second source to the BucketDeployment: s3deploy.Source.json_data / jsonData("config.json", {...}).')
    markers = json.dumps(deployment.get("SourceMarkers", []))
    client_id = next(iter(app.resources("AWS::Cognito::UserPoolClient", stack=stack)), None)
    pool_id = next(iter(app.resources("AWS::Cognito::UserPool", stack=stack)), None)
    api_id = next(iter(app.resources("AWS::ApiGateway::RestApi", stack=stack)), None)
    for logical_id, what in ((pool_id, "user pool ID"), (client_id, "app client ID"), (api_id, "API URL")):
        if not logical_id or logical_id not in markers:
            fail(
                f"config.json doesn't have the {what} yet. Use the construct's attribute (a token), as shown, not a copied value."
            )
    ctx.learner_synthesised(stack)
    return "The deploy writes config.json from your stack's own values. Nothing is hard-coded."
