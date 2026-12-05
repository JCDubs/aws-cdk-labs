from labkit.checks import fail, run


@run
def check(ctx):
    app = ctx.synth()
    stack = ctx.stack_name("HelloCdk")
    urls = app.resources("AWS::Lambda::Url", stack=stack)
    if not urls:
        fail("There's no function URL yet. Call add_function_url / addFunctionUrl on your function.")
    auth = next(iter(urls.values()))["Properties"].get("AuthType")
    if auth != "NONE":
        fail(f"The URL's auth type is {auth}. Use FunctionUrlAuthType.NONE so you can open it in a browser.")
    outputs = app.template(stack).get("Outputs", {})
    url_ids = set(urls)
    refers_to_url = [name for name, output in outputs.items() if any(i in str(output.get("Value")) for i in url_ids)]
    if not refers_to_url:
        fail("Add a CfnOutput whose value is the function URL's .url, so the URL is printed after deploying.")
    return f"Your function has a public URL, and the {refers_to_url[0]} output will show it."
