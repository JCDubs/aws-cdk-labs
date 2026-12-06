from labkit.checks import describe_stack, fail, identity, run, stack_outputs


@run
def check(ctx):
    identity()
    name = ctx.stack_name("WildRydes")
    stack = describe_stack(name)
    if not stack:
        fail(f"There's no {name} stack in your account yet. Run `cdk deploy {name}` and wait for it to finish.")
    status = stack["StackStatus"]
    if status not in ("CREATE_COMPLETE", "UPDATE_COMPLETE"):
        fail(f"{name} is {status}. Wait for the deploy to finish, or read the error in the terminal.")
    url = stack_outputs(name).get("WebsiteUrl")
    if not url:
        fail(f"{name} has no WebsiteUrl output. Did you deploy after adding the CfnOutput?")
    return f"{name} is deployed. Your site is at {url}"
