import json

from labkit.checks import fail, run


@run
def check(ctx):
    app = ctx.synth()
    stack = ctx.stack_name("WildRydes")
    resources = {
        rid: r
        for rid, r in app.resources("AWS::ApiGateway::Resource", stack=stack).items()
        if r["Properties"].get("PathPart") == "ride"
    }
    if not app.resources("AWS::ApiGateway::RestApi", stack=stack) or not resources:
        fail(
            'There\'s no REST API with a /ride resource yet. Add an apigateway.RestApi and api.root.add_resource("ride").'
        )
    ride_id = next(iter(resources))
    methods = {
        m["Properties"]["HttpMethod"]: m["Properties"]
        for m in app.resources("AWS::ApiGateway::Method", stack=stack).values()
        if ride_id in json.dumps(m["Properties"].get("ResourceId"))
    }
    post = methods.get("POST")
    if not post:
        fail("Add a POST method to /ride with a LambdaIntegration for RequestUnicorn.")
    if post.get("AuthorizationType") != "COGNITO_USER_POOLS":
        fail("Protect POST /ride with your Cognito authorizer (authorizer and AuthorizationType.COGNITO).")
    authorizers = app.resources("AWS::ApiGateway::Authorizer", stack=stack)
    pool_id = next(iter(app.resources("AWS::Cognito::UserPool", stack=stack)), "")
    if not any(
        a["Properties"].get("Type") == "COGNITO_USER_POOLS"
        and pool_id in json.dumps(a["Properties"].get("ProviderARNs"))
        for a in authorizers.values()
    ):
        fail("Create a CognitoUserPoolsAuthorizer for your user pool.")
    integration = post.get("Integration", {})
    if integration.get("Type") != "AWS_PROXY":
        fail("Use apigateway.LambdaIntegration for POST /ride, so the function gets the whole request.")
    if not post.get("RequestValidatorId"):
        fail(
            "Validate the request body against your RideRequest model (request_validator_options / requestValidatorOptions). It fixes AwsSolutions-APIG2."
        )
    if "OPTIONS" not in methods:
        fail("Add a CORS preflight to /ride (add_cors_preflight / addCorsPreflight) for your website's address.")
    origin = json.dumps(methods["OPTIONS"].get("Integration", {}))
    if "'*'" in origin:
        fail("Allow only your website's address in the CORS preflight, not '*'.")
    ctx.learner_synthesised(stack)
    return "POST /ride is live in your template: Cognito protects it, the body is validated, and only your site may call it from a browser."
