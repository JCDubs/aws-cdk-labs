from labkit.checks import fail, run


@run
def check(ctx):
    app = ctx.synth(allow_failure=True)
    report = app.validation_report()
    plugins = [p.get("pluginName") for p in (report or {}).get("pluginReports", [])]
    if "AwsSolutions" not in plugins:
        if not app.ok:
            print(app.output)
            fail("Your app didn't synthesise, and not because of cdk-nag. The output above shows the error.")
        fail("cdk-nag isn't running yet. Add AwsSolutionsChecks with Validations.of(app) in your app file.")
    ctx.learner_synthesised(ctx.stack_name("HelloCdk"))
    found = sorted({rule.split("[")[0] for rule in app.violations()})
    if not found:
        return "cdk-nag is on, and your stack already passes it. Nice."
    return f"cdk-nag is on and found {', '.join(found)}. Fix them in the next task."
