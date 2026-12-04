import re

from labkit.checks import fail, run


@run
def check(ctx):
    path = "tests/test_hello_cdk_stack.py" if ctx.language == "python" else "test/hello-cdk-stack.test.ts"
    source = ctx.read(path)
    if "Template" not in source:
        fail(f"Write your tests in {path} using Template from the assertions module.")
    pattern = r"\bdef test_" if ctx.language == "python" else r"Deno\.test\("
    tests = len(re.findall(pattern, source))
    if tests < 4:
        fail(f"You have {tests} test(s). Add the two tests described in the instructions (4 in total).")
    for needed in ("RetentionInDays", "ManagedPolicyArns"):
        if needed not in source:
            fail(f"None of your tests checks {needed} yet.")
    passed, output = ctx.run_tests()
    print(output)
    if not passed:
        fail("Some tests fail. The output above shows which, and why.")
    return f"All {tests} tests pass."
