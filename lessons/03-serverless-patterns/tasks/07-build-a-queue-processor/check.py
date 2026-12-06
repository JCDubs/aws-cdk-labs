import json

from labkit.checks import fail, run


@run
def check(ctx):
    path = "user_profile/queue_processor.py" if ctx.language == "python" else "lib/queue-processor.ts"
    if "class QueueProcessor" not in ctx.read(path):
        fail(f"Write the QueueProcessor construct in {path}, as the instructions show.")
    app = ctx.synth()
    stack = ctx.stack_name("UserProfile")
    queues = app.resources("AWS::SQS::Queue", stack=stack)
    work = [(qid, q["Properties"]) for qid, q in queues.items() if "RedrivePolicy" in q["Properties"]]
    if not work:
        fail("There's no queue with a dead-letter queue yet. Add the QueueProcessor for favourites to your stack.")
    queue_id, props = work[0]
    redrive = props["RedrivePolicy"]
    if redrive.get("maxReceiveCount") != 3:
        fail("Send a message to the failure queue after three tries: max_receive_count / maxReceiveCount 3.")
    target = json.dumps(redrive.get("deadLetterTargetArn"))
    if not any(qid in target and q["Properties"].get("MessageRetentionPeriod") == 1209600 for qid, q in queues.items()):
        fail("The queue's dead-letter queue should be a FailureQueue, so it keeps failures and has an alarm.")
    if props.get("VisibilityTimeout") != 60:
        fail("Set the queue's visibility timeout to six times the function's timeout (60 seconds).")
    mappings = app.resources("AWS::Lambda::EventSourceMapping", stack=stack).values()
    mapping = next((m["Properties"] for m in mappings if queue_id in json.dumps(m["Properties"])), None)
    if not mapping:
        fail("The function doesn't read from the queue yet. Add an SqsEventSource to the handler in the construct.")
    if mapping.get("FunctionResponseTypes") != ["ReportBatchItemFailures"]:
        fail("Turn on report_batch_item_failures / reportBatchItemFailures, so only failed messages are retried.")
    if len(app.resources("AWS::CloudWatch::Alarm", stack=stack)) < 2:
        fail("Both failure queues need their alarm: the QueueProcessor's and the one for addresses.")
    ctx.learner_synthesised(stack)
    return "Your QueueProcessor feeds the function in batches and moves messages that keep failing aside."
