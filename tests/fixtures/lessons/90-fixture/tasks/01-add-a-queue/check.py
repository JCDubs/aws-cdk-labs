from labkit.checks import fail, run


@run
def check(ctx):
    app = ctx.synth()
    if not app.resources("AWS::SQS::Queue", stack=ctx.stack_name("Fixture")):
        fail("Add an sqs.Queue to the stack.")
    ctx.learner_synthesised(ctx.stack_name("Fixture"))
    return "There's a queue."
