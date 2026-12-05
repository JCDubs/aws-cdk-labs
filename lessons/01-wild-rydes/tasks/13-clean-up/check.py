from labkit.checks import describe_stack, fail, identity, run


@run
def check(ctx):
    identity()
    name = ctx.stack_name("WildRydes")
    stack = describe_stack(name)
    if stack and stack["StackStatus"] != "DELETE_COMPLETE":
        fail(f"{name} still exists ({stack['StackStatus']}). Run `cdk destroy {name}` and wait for it to finish.")
    return f"{name} is gone. Nothing from this lesson is left running."
