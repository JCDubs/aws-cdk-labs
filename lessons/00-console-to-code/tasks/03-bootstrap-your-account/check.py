from labkit.checks import describe_stack, fail, identity, run


@run
def check(ctx):
    identity()
    stack = describe_stack("CDKToolkit")
    if not stack:
        fail(
            "There's no CDKToolkit stack in this account and Region yet. Run `cdk bootstrap` in the terminal, wait for it to finish, then check again."
        )
    status = stack["StackStatus"]
    if not status.endswith("_COMPLETE") or "ROLLBACK" in status:
        fail(f"The CDKToolkit stack is {status}. Wait for it to finish, or look at it in the CloudFormation console.")
    return "Your account is bootstrapped."
