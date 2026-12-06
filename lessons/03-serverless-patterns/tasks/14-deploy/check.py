from labkit.checks import describe_stack, fail, identity, run, stack_outputs


@run
def check(ctx):
    identity()
    name = ctx.stack_name("UserProfile")
    stack = describe_stack(name)
    if not stack:
        fail(f"There's no {name} stack in your account yet. Run `cdk deploy {name}` and wait for it to finish.")
    status = stack["StackStatus"]
    if status not in ("CREATE_COMPLETE", "UPDATE_COMPLETE"):
        fail(f"{name} is {status}. Wait for the deploy to finish, or read the error in the output.")
    outputs = stack_outputs(name)
    missing = [key for key in ("ApiUrl", "TableName", "FavouritesFailureQueueUrl") if key not in outputs]
    if missing:
        fail(f"{name} has no {', '.join(missing)} output. Did you deploy after adding them in task 11?")
    if not (ctx.workspace / "outputs.json").is_file():
        fail(
            "There's no outputs.json in your project. Deploy again with `--outputs-file outputs.json`: the next tasks use it."
        )
    return f"{name} is deployed. Your API is at {outputs['ApiUrl']}"
