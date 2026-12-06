import json

from labkit.checks import fail, run


@run
def check(ctx):
    app = ctx.synth()
    stack = ctx.stack_name("UserProfile")
    buses = app.resources("AWS::Events::EventBus", stack=stack)
    if not buses:
        fail("There's no event bus in your stack yet. Add an events.EventBus.")
    bus_id = next(iter(buses))
    rules = [r["Properties"] for r in app.resources("AWS::Events::Rule", stack=stack).values()]
    rule = next((r for r in rules if json.dumps(r.get("EventBusName")) == json.dumps({"Ref": bus_id})), None)
    if not rule:
        fail("Add an events.Rule on your bus (event_bus=bus / eventBus: bus), not the default bus.")
    if rule.get("EventPattern") != {"source": ["user-profile.api"], "detail-type": ["AddressAdded"]}:
        fail(
            'Match source "user-profile.api" and detail type "AddressAdded" in the rule\'s event pattern, and nothing else.'
        )
    functions = app.resources("AWS::Lambda::Function", stack=stack)
    targets = json.dumps(rule.get("Targets", []))
    target_id = next((fid for fid in functions if fid in targets), None)
    if not target_id:
        fail(
            "The rule has no function to send events to. Add targets.LambdaFunction(addresses_function / addressesFunction)."
        )
    configs = [c["Properties"] for c in app.resources("AWS::Lambda::EventInvokeConfig", stack=stack).values()]
    config = next((c for c in configs if json.dumps(c.get("FunctionName")) == json.dumps({"Ref": target_id})), None)
    if not config or config.get("MaximumRetryAttempts") != 2:
        fail("Let Lambda retry a failed address event twice: retry_attempts=2 / retryAttempts: 2.")
    destination = json.dumps(config.get("DestinationConfig", {}).get("OnFailure", {}))
    failure_queues = [
        qid
        for qid, q in app.resources("AWS::SQS::Queue", stack=stack).items()
        if q["Properties"].get("MessageRetentionPeriod") == 1209600 and "RedrivePolicy" not in q["Properties"]
    ]
    if not any(qid in destination for qid in failure_queues):
        fail("Send events that still fail to the FailedAddresses queue: on_failure / onFailure with an SqsDestination.")
    ctx.learner_synthesised(stack)
    return "Address events go from your bus to the function, and failures end up in their own queue."
