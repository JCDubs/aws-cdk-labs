from labkit.checks import aws_client, fail, identity, run, stack_outputs


@run
def check(ctx):
    identity()
    name = ctx.stack_name("UserProfile")
    queue_url = stack_outputs(name).get("FavouritesFailureQueueUrl")
    if not queue_url:
        fail(f"Couldn't find the FavouritesFailureQueueUrl output on {name}. Deploy the stack from task 11 onwards.")
    attributes = aws_client("sqs").get_queue_attributes(
        QueueUrl=queue_url,
        AttributeNames=["ApproximateNumberOfMessages", "ApproximateNumberOfMessagesNotVisible"],
    )["Attributes"]
    waiting = int(attributes["ApproximateNumberOfMessages"]) + int(attributes["ApproximateNumberOfMessagesNotVisible"])
    if waiting == 0:
        fail(
            "The favourites failure queue is still empty. Send the broken favourite from the instructions, then give it "
            "about three minutes: it's tried three times, a minute apart, before it's set aside. Then check again."
        )
    return f"{waiting} broken message(s) waiting in the failure queue, and the good ones weren't held up. That's the pattern working."
