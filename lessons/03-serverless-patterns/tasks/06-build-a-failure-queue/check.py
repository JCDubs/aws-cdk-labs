import json

from labkit.checks import fail, run


@run
def check(ctx):
    path = "user_profile/failure_queue.py" if ctx.language == "python" else "lib/failure-queue.ts"
    if "class FailureQueue" not in ctx.read(path):
        fail(f"Write the FailureQueue construct in {path}, as the instructions show.")
    app = ctx.synth()
    stack = ctx.stack_name("UserProfile")
    queues = app.resources("AWS::SQS::Queue", stack=stack)
    failure_queues = {qid: q for qid, q in queues.items() if q["Properties"].get("MessageRetentionPeriod") == 1209600}
    if not failure_queues:
        fail(
            "There's no failure queue in your stack yet. Keep messages for 14 days, and add a FailureQueue to the stack."
        )
    queue_id = next(iter(failure_queues))
    policies = json.dumps(app.resources("AWS::SQS::QueuePolicy", stack=stack))
    if "aws:SecureTransport" not in policies:
        fail("Make the queue refuse requests that don't use TLS: enforce_ssl=True / enforceSSL: true.")
    alarms = [
        a["Properties"]
        for a in app.resources("AWS::CloudWatch::Alarm", stack=stack).values()
        if queue_id in json.dumps(a["Properties"].get("Dimensions", []))
    ]
    if not alarms:
        fail("Add an alarm on the queue's ApproximateNumberOfMessagesVisible metric in the FailureQueue construct.")
    alarm = alarms[0]
    if alarm.get("MetricName") != "ApproximateNumberOfMessagesVisible" or alarm.get("Threshold") != 1:
        fail("Alarm when one or more messages are visible: ApproximateNumberOfMessagesVisible, threshold 1.")
    if alarm.get("ComparisonOperator") != "GreaterThanOrEqualToThreshold":
        fail("Use GREATER_THAN_OR_EQUAL_TO_THRESHOLD, so a single failed message sets the alarm off.")
    ctx.learner_synthesised(stack)
    return "Your FailureQueue construct makes a queue that keeps failures for 14 days, with an alarm."
