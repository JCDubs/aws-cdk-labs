import json

from labkit.checks import fail, http_get, identity, run, stack_outputs


@run
def check(ctx):
    app = ctx.synth()
    name = ctx.stack_name("HelloCdk")
    fn = next(iter(app.resources("AWS::Lambda::Function", stack=name).values()), None)
    if not fn or "Hello CDK!" not in fn["Properties"].get("Code", {}).get("ZipFile", ""):
        fail("Change the message in your function's inline code to 'Hello CDK!'.")
    identity()
    urls = [v for v in stack_outputs(name).values() if ".lambda-url." in v]
    if not urls:
        fail(f"Couldn't find your function URL in {name}'s outputs. Is the stack deployed?")
    status, body = http_get(urls[0])
    try:
        message = json.loads(body) if status == 200 else None
    except json.JSONDecodeError:
        message = None
    if message != "Hello CDK!":
        fail(f"Your code says Hello CDK!, but the live URL still answers {body[:100]!r}. Press Deploy.")
    return 'Lab check passed: the live function now says "Hello CDK!".'
