import json

from labkit.checks import fail, http_get, identity, run, stack_outputs


@run
def check(ctx):
    identity()
    name = ctx.stack_name("HelloCdk")
    urls = [v for v in stack_outputs(name).values() if ".lambda-url." in v]
    if not urls:
        fail(f"Couldn't find your function URL in {name}'s outputs. Finish the deploy task first.")
    status, body = http_get(urls[0])
    if status != 200:
        fail(f"Your URL answered HTTP {status}: {body[:200]}")
    try:
        message = json.loads(body)
    except json.JSONDecodeError:
        fail(f"Expected a JSON string, got: {body[:200]}")
    if message != "Hello World!":
        fail(f'Your function said {body!r}, not "Hello World!".')
    return 'Lab check passed: your function says "Hello World!".'
