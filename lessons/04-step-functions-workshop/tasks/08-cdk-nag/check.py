from labkit.checks import fail, run


@run
def check(ctx):
    app_file = ctx.read("app.py" if ctx.language == "python" else "bin/order-workflow.ts")
    if "AwsSolutionsChecks" not in app_file:
        fail("cdk-nag isn't on yet. Add AwsSolutionsChecks with Validations.of(app) in your app file.")
    app = ctx.synth(allow_failure=True)
    if not app.ok:
        found = ", ".join(sorted({rule.split("[")[0] for rule in app.violations()}))
        if not found:
            print(app.output)
            fail("Your app didn't synthesise, and not because of cdk-nag. The output above shows the error.")
        fail(
            f"cdk-nag still finds {found}. Fix or acknowledge each one, as the instructions show, then run `cdk synth`."
        )
    stack = ctx.stack_name("OrderWorkflow")
    for role_id, role in app.resources("AWS::IAM::Role", stack=stack).items():
        if role["Properties"].get("ManagedPolicyArns"):
            fail(f"The role {role_id} still uses a managed policy. Give the function your own role and log group.")
    log_groups = app.resources("AWS::Logs::LogGroup", stack=stack)
    if len(log_groups) < 2:
        fail("Give both the function and the state machine a log group of their own.")
    if any(group["Properties"].get("RetentionInDays") != 7 for group in log_groups.values()):
        fail("Keep every log group for one week: logs.RetentionDays.ONE_WEEK.")
    if any(group.get("DeletionPolicy") != "Delete" for group in log_groups.values()):
        fail("Give every log group RemovalPolicy.DESTROY, so clean-up deletes it.")
    machine = next(iter(app.resources("AWS::StepFunctions::StateMachine", stack=stack).values()))["Properties"]
    if machine.get("LoggingConfiguration", {}).get("Level") != "ALL":
        fail("Log every event from the state machine: logs with level LogLevel.ALL.")
    if not machine.get("TracingConfiguration", {}).get("Enabled"):
        fail("Turn on X-Ray tracing for the state machine: tracing_enabled / tracingEnabled.")
    if not app.resources("AWS::SNS::TopicPolicy", stack=stack):
        fail("Make the topic refuse publishers that don't use SSL: enforce_ssl / enforceSSL.")
    ctx.learner_synthesised(stack)
    return "cdk-nag is happy: least-privilege roles, logs and traces for the workflow, and a topic that insists on SSL."
