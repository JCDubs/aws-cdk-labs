from labkit.checks import fail, run

ROUTES = {"GET /items", "PUT /items", "GET /items/{id}", "DELETE /items/{id}"}


@run
def check(ctx):
    app = ctx.synth()
    stack = ctx.stack_name("ItemsApi")
    apis = app.resources("AWS::ApiGatewayV2::Api", stack=stack)
    if not apis or next(iter(apis.values()))["Properties"].get("ProtocolType") != "HTTP":
        fail("There's no HTTP API in your stack yet. Add an apigwv2.HttpApi after the function.")
    routes = {r["Properties"].get("RouteKey") for r in app.resources("AWS::ApiGatewayV2::Route", stack=stack).values()}
    if routes != ROUTES:
        missing = ", ".join(sorted(ROUTES - routes)) or "none"
        extra = ", ".join(sorted(routes - ROUTES)) or "none"
        fail(f"Your API's routes don't match the tutorial's. Missing: {missing}. Not needed: {extra}.")
    function_id = next(iter(app.resources("AWS::Lambda::Function", stack=stack)), "")
    integrations = app.resources("AWS::ApiGatewayV2::Integration", stack=stack).values()
    if not any(
        i["Properties"].get("IntegrationType") == "AWS_PROXY"
        and function_id in str(i["Properties"].get("IntegrationUri"))
        for i in integrations
    ):
        fail(
            "The routes don't send requests to your function. Pass an HttpLambdaIntegration to add_routes / addRoutes."
        )
    if "ApiUrl" not in app.template(stack).get("Outputs", {}):
        fail("Add a CfnOutput called ApiUrl with the API's URL, so you can find it after deploying.")
    ctx.learner_synthesised(stack)
    return "Your API has the tutorial's four routes, all handled by your function."
