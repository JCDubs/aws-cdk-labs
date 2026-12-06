import json

from labkit.checks import fail, run


@run
def check(ctx):
    app = ctx.synth()
    stack = ctx.stack_name("UserProfile")
    apis = app.resources("AWS::ApiGatewayV2::Api", stack=stack)
    if not apis or next(iter(apis.values()))["Properties"].get("ProtocolType") != "HTTP":
        fail("There's no HTTP API in your stack yet. Add an apigwv2.HttpApi.")
    routes = {
        r["Properties"].get("RouteKey"): r["Properties"]
        for r in app.resources("AWS::ApiGatewayV2::Route", stack=stack).values()
    }
    if "POST /favourites" not in routes:
        fail(f"Add a POST /favourites route. Your API has: {', '.join(routes) or 'no routes'}.")
    integrations = app.resources("AWS::ApiGatewayV2::Integration", stack=stack)
    sqs = [
        i["Properties"] for i in integrations.values() if i["Properties"].get("IntegrationSubtype") == "SQS-SendMessage"
    ]
    if not sqs:
        fail("Send POST /favourites straight to the queue with an HttpSqsIntegration, not a Lambda integration.")
    params = sqs[0].get("RequestParameters", {})
    if params.get("MessageBody") != "$request.body":
        fail('Map the whole request body to the message: .custom("MessageBody", "$request.body").')
    queue_ids = [
        qid for qid, q in app.resources("AWS::SQS::Queue", stack=stack).items() if "RedrivePolicy" in q["Properties"]
    ]
    if not queue_ids or json.dumps(params.get("QueueUrl")) != json.dumps({"Ref": queue_ids[0]}):
        fail('Map QueueUrl to the favourites queue: .custom("QueueUrl", favourites.queue.queue_url / queueUrl).')
    if "ApiUrl" not in app.template(stack).get("Outputs", {}):
        fail("Add a CfnOutput called ApiUrl with the API's URL, so you can find it after deploying.")
    ctx.learner_synthesised(stack)
    return "POST /favourites puts each request straight on the queue."
