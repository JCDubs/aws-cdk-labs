from labkit.checks import fail, run


@run
def check(ctx):
    app_file = ctx.read("app.py" if ctx.language == "python" else "bin/hello-cdk.ts")
    if "AwsSolutionsChecks" not in app_file:
        fail("cdk-nag has gone from your app file. Keep the Validations line from the last task.")
    app = ctx.synth()
    stack = ctx.stack_name("HelloCdk")
    logs = app.resources("AWS::Logs::LogGroup", stack=stack)
    if not logs:
        fail("There's no log group yet. Create a logs.LogGroup with one week's retention.")
    log_id, log_group = next(iter(logs.items()))
    if log_group["Properties"].get("RetentionInDays") != 7:
        fail("Set the log group's retention to logs.RetentionDays.ONE_WEEK.")
    if log_group.get("DeletionPolicy") != "Delete":
        fail("Give the log group removal_policy / removalPolicy RemovalPolicy.DESTROY so clean-up deletes it.")
    fn = next(iter(app.resources("AWS::Lambda::Function", stack=stack).values()))["Properties"]
    if log_id not in str(fn.get("LoggingConfig", {})):
        fail("Pass your log group to the function (log_group / logGroup) so it writes there.")
    for role_id, role in app.resources("AWS::IAM::Role", stack=stack).items():
        if role["Properties"].get("ManagedPolicyArns"):
            fail(f"The role {role_id} still uses a managed policy. Pass your own role to the function.")
    ctx.learner_synthesised(stack)
    return "cdk-nag is happy: the function has its own log group and a least-privilege role."
