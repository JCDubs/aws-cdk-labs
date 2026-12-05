from labkit.checks import describe_stack, fail, identity, run, stack_outputs


@run
def check(ctx):
    identity()
    name = ctx.stack_name("HelloCdk")
    stack = describe_stack(name)
    if not stack:
        fail(f"There's no {name} stack in your account yet. Press Deploy and wait for it to finish.")
    status = stack["StackStatus"]
    if status not in ("CREATE_COMPLETE", "UPDATE_COMPLETE"):
        fail(f"{name} is {status}. Wait for the deploy to finish, or read the error in the output.")
    urls = [v for v in stack_outputs(name).values() if ".lambda-url." in v]
    if not urls:
        fail(f"{name} has no output with your function URL. Did you deploy after adding the CfnOutput?")
    return f"{name} is deployed. Your URL is {urls[0]}"
