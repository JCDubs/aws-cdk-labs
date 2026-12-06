import re

from labkit.checks import fail, identity, run


@run
def check(ctx):
    path = "tests/integration/test_api.py" if ctx.language == "python" else "test/api.integration.test.ts"
    source = ctx.read(path)
    if not source:
        fail(f"There's no {path} yet. Create it with the test from the instructions.")
    if "outputs.json" not in source:
        fail("Your integration test should read the API's URL from outputs.json, which cdk deploy writes.")
    identity()
    if not (ctx.workspace / "outputs.json").is_file():
        fail(f"There's no outputs.json yet. Run `cdk deploy {ctx.stack_name('ItemsApi')} --outputs-file outputs.json`.")
    passed, output = ctx.run_tests()
    print(output)
    if not passed:
        fail("Some tests fail. The output above shows which, and why.")
    if re.search(r"\bskipped\b", output):
        fail("Your integration test was skipped. Check outputs.json has your stack's ApiUrl in it.")
    return "Your integration test calls the deployed API, and it passes."
