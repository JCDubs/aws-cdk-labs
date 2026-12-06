import json

from labkit.checks import fail, run


@run
def check(ctx):
    app = ctx.synth()
    stack = ctx.stack_name("UserProfile")
    routes = {r["Properties"].get("RouteKey") for r in app.resources("AWS::ApiGatewayV2::Route", stack=stack).values()}
    if routes != {"POST /favourites", "POST /addresses"}:
        fail(
            f"Your API should have POST /favourites and POST /addresses. It has: {', '.join(sorted(routes)) or 'none'}."
        )
    integrations = [i["Properties"] for i in app.resources("AWS::ApiGatewayV2::Integration", stack=stack).values()]
    put_events = next((i for i in integrations if i.get("IntegrationSubtype") == "EventBridge-PutEvents"), None)
    if not put_events:
        fail("Send POST /addresses straight to the bus with an HttpEventBridgeIntegration.")
    params = put_events.get("RequestParameters", {})
    bus_id = next(iter(app.resources("AWS::Events::EventBus", stack=stack)), "")
    if bus_id not in json.dumps(params.get("EventBusName")):
        fail("Point the integration at your bus: event_bus_ref=bus.event_bus_ref / eventBusRef: bus.eventBusRef.")
    if params.get("Detail") != "$request.body":
        fail('Map the whole request body to the event\'s detail: .custom("Detail", "$request.body").')
    rule = next(iter(app.resources("AWS::Events::Rule", stack=stack).values()), {}).get("Properties", {})
    pattern = rule.get("EventPattern", {})
    if [params.get("Source")] != pattern.get("source") or [params.get("DetailType")] != pattern.get("detail-type"):
        fail(
            f"The API sends Source {params.get('Source')!r} and DetailType {params.get('DetailType')!r}, but your rule matches "
            f"{pattern.get('source')} and {pattern.get('detail-type')}. Make them the same, or no event reaches the function."
        )
    outputs = app.template(stack).get("Outputs", {})
    missing = [name for name in ("ApiUrl", "TableName", "FavouritesFailureQueueUrl") if name not in outputs]
    if missing:
        fail(f"Add the CfnOutput(s) {', '.join(missing)}: you'll use them after you deploy.")
    ctx.learner_synthesised(stack)
    return "POST /addresses puts each request on the bus, as an event your rule matches."
