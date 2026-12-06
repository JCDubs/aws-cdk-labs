from labkit.checks import fail, run


@run
def check(ctx):
    ctx.project_exists()
    if ctx.language == "python":
        venv = ctx.workspace / ".venv"
        if not venv.is_dir() or not list(venv.glob("**/site-packages/aws_cdk")):
            fail(
                "The project's virtual environment doesn't have aws-cdk-lib yet. Run `pip install -r requirements.txt` with the virtual environment active."
            )
    elif not (ctx.workspace / "node_modules" / "aws-cdk-lib").is_dir():
        fail("The project's libraries aren't installed yet. Run `npm install` in the order-workflow folder.")
    app = ctx.synth()
    name = ctx.stack_name("OrderWorkflow")
    stacks = list(app.templates())
    if name not in stacks:
        fail(
            f"Your app makes {', '.join(stacks) or 'no stacks'}. Change the construct ID in the entry point file to {name}."
        )
    return f"Your project is ready, with one stack: {name}."
