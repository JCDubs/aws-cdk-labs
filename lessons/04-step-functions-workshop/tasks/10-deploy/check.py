from labkit.checks import describe_stack, fail, identity, run, stack_outputs


@run
def check(ctx):
    identity()
    name = ctx.stack_name("OrderWorkflow")
    stack = describe_stack(name)
    if not stack:
        fail(f"There's no {name} stack in your account yet. Run `cdk deploy {name}` and wait for it to finish.")
    status = stack["StackStatus"]
    if status not in ("CREATE_COMPLETE", "UPDATE_COMPLETE"):
        fail(f"{name} is {status}. Wait for the deploy to finish, or read the error in the output.")
    outputs = stack_outputs(name)
    if not {"StateMachineArn", "TableName"} <= set(outputs):
        fail(f"{name} is missing the StateMachineArn or TableName output. Did you deploy after adding them?")
    if not (ctx.workspace / "outputs.json").is_file():
        fail("There's no outputs.json in your project. Deploy again with `--outputs-file outputs.json`.")
    return f"{name} is deployed. Your state machine is {outputs['StateMachineArn'].split(':')[-1]}."
