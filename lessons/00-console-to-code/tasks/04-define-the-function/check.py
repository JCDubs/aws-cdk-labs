from labkit.checks import fail, run


@run
def check(ctx):
    app = ctx.synth()
    functions = app.resources("AWS::Lambda::Function", stack=ctx.stack_name("HelloCdk"))
    if not functions:
        fail("There's no Lambda function in your stack yet. Add the lambda Function inside HelloCdkStack.")
    if len(functions) > 1:
        fail(f"Your stack has {len(functions)} Lambda functions; this task needs exactly one.")
    props = next(iter(functions.values()))["Properties"]
    runtime = props.get("Runtime", "")
    family = "python" if ctx.language == "python" else "nodejs"
    if not runtime.startswith(family):
        fail(f"The function's runtime is {runtime or 'missing'}. Use the {family} runtime from the instructions.")
    if props.get("Handler") != "index.handler":
        fail(f"The handler is {props.get('Handler')!r}. Inline code needs handler 'index.handler'.")
    code = props.get("Code", {}).get("ZipFile", "")
    if "Hello World!" not in code:
        fail("The function's inline code should return the body 'Hello World!'.")
    ctx.learner_synthesised(ctx.stack_name("HelloCdk"))
    return "Your stack has a Lambda function that says Hello World!"
