import re

from labkit.checks import fail, run


@run
def check(ctx):
    path = "tests/unit/test_items_api_stack.py" if ctx.language == "python" else "test/items-api.test.ts"
    source = ctx.read(path)
    if "Template" not in source:
        fail(f"Write your tests in {path} using Template from the assertions module.")
    pattern = r"\bdef test_" if ctx.language == "python" else r"\btest\("
    tests = len(re.findall(pattern, source))
    if tests < 5:
        fail(f"You have {tests} test(s) in {path}. Add the two tests described in the instructions (5 in total).")
    for needed in ("AccessLogSettings", "ManagedPolicyArns"):
        if needed not in source:
            fail(f"None of your tests checks {needed} yet.")
    passed, output = ctx.run_tests()
    print(output)
    if not passed:
        fail("Some tests fail. The output above shows which, and why.")
    return f"All {tests} stack tests pass."
