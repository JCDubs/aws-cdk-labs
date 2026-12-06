from labkit.checks import fail, run


@run
def check(ctx):
    if ctx.language == "python":
        installed = list((ctx.workspace / ".venv").glob("**/site-packages/cdk_nag"))
    else:
        installed = (ctx.workspace / "node_modules" / "cdk-nag").is_dir()
    if not installed:
        install = "pip install cdk-nag" if ctx.language == "python" else "npm install cdk-nag"
        fail(f"cdk-nag isn't installed in your project yet. Run `{install}` in the wild-rydes folder.")
    app_file = ctx.read("app.py" if ctx.language == "python" else "bin/wild-rydes.ts")
    if "AwsSolutionsChecks" not in app_file:
        fail("cdk-nag isn't running yet. Add AwsSolutionsChecks with Validations.of(app) in your app file.")
    app = ctx.synth(allow_failure=True)
    if not app.ok:
        print(app.output)
        fail(
            "Your app didn't synthesise. Your stack should still be empty in this task: the output above says what's wrong."
        )
    ctx.learner_synthesised(ctx.stack_name("WildRydes"))
    return "cdk-nag is on. Every synth from now on checks your stack against the AWS Solutions rules."
