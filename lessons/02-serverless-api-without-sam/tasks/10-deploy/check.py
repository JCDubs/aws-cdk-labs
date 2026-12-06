from labkit.checks import describe_stack, fail, identity, run, stack_outputs


@run
def check(ctx):
    identity()
    name = ctx.stack_name("ItemsApi")
    stack = describe_stack(name)
    if not stack:
        fail(f"There's no {name} stack in your account yet. Run `cdk deploy {name}` and wait for it to finish.")
    status = stack["StackStatus"]
    if status not in ("CREATE_COMPLETE", "UPDATE_COMPLETE"):
        fail(f"{name} is {status}. Wait for the deploy to finish, or read the error in the output.")
    url = stack_outputs(name).get("ApiUrl")
    if not url:
        fail(f"{name} has no ApiUrl output. Did you deploy after adding the CfnOutput?")
    if not (ctx.workspace / "outputs.json").is_file():
        fail(
            "There's no outputs.json in your project. Deploy again with `--outputs-file outputs.json`: task 12 needs it."
        )
    return f"{name} is deployed. Your API is at {url}"
