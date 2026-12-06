import re

from labkit.checks import fail, run


@run
def check(ctx):
    if ctx.language == "python":
        helper, path, pattern = (
            "tests/unit/workflow_definition.py",
            "tests/unit/test_order_workflow_stack.py",
            r"\bdef test_",
        )
    else:
        helper, path, pattern = "test/workflow-definition.ts", "test/order-workflow.test.ts", r"\btest\("
    if "Fn::Join" not in ctx.read(helper):
        fail(f"Create {helper} with the helpers from the instructions.")
    source = ctx.read(path)
    tests = len(re.findall(pattern, source))
    if tests < 5:
        fail(f"You have {tests} test(s) in {path}. Add the two tests described in the instructions (5 in total).")
    for needed in ("OutOfStock", "waitForTaskToken"):
        if needed not in source:
            fail(f"None of your tests checks {needed} yet.")
    passed, output = ctx.run_tests()
    print(output)
    if not passed:
        fail("Some tests fail. The output above shows which, and why.")
    return f"All {tests} tests pass: your workflow's rules are written down, and checked on every change."
