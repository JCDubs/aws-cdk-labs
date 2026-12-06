from labkit.checks import fail, run


@run
def check(ctx):
    app_file = ctx.read("app.py" if ctx.language == "python" else "bin/items-api.ts")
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
    stack = ctx.stack_name("ItemsApi")
    for role_id, role in app.resources("AWS::IAM::Role", stack=stack).items():
        if role["Properties"].get("ManagedPolicyArns"):
            fail(f"The role {role_id} still uses a managed policy. Give the function your own role.")
    log_groups = app.resources("AWS::Logs::LogGroup", stack=stack)
    if any(group["Properties"].get("RetentionInDays") != 7 for group in log_groups.values()):
        fail("Keep every log group for one week: logs.RetentionDays.ONE_WEEK.")
    if any(group.get("DeletionPolicy") != "Delete" for group in log_groups.values()):
        fail("Give every log group RemovalPolicy.DESTROY, so clean-up deletes it.")
    stages = app.resources("AWS::ApiGatewayV2::Stage", stack=stack).values()
    if not any(stage["Properties"].get("AccessLogSettings") for stage in stages):
        fail("Your API's stage has no access log. Set access_log_settings / accessLogSettings on the CfnStage.")
    ctx.learner_synthesised(stack)
    return "cdk-nag is happy: least-privilege roles, logs kept for a week and an access log for the API."
