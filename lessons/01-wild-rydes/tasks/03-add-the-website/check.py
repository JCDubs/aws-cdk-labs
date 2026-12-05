from labkit.checks import fail, run


@run
def check(ctx):
    ctx.project_exists()
    page = ctx.read("frontend/index.html")
    if not page.strip():
        fail(
            "There's no frontend/index.html yet. Create it in the wild-rydes folder and press Show solution to fill it in."
        )
    if "config.json" not in page:
        fail("Your index.html doesn't load config.json. Press Show solution to get the lesson's page.")
    for needed in ("SignUp", "InitiateAuth", "ride"):
        if needed not in page:
            fail(f"Your index.html doesn't call {needed}. Press Show solution to get the lesson's page.")
    return "The page is ready. Next, somewhere to host it."
