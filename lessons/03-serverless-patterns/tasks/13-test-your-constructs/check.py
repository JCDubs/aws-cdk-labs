import re

from labkit.checks import fail, run


@run
def check(ctx):
    python = ctx.language == "python"
    path = "tests/unit/test_queue_processor.py" if python else "test/queue-processor.test.ts"
    source = ctx.read(path)
    if "Template" not in source or "QueueProcessor" not in source:
        fail(f"Write your tests in {path}: build a QueueProcessor in a stack, then check it with Template.")
    tests = len(re.findall(r"\bdef test_" if python else r"\btest\(", source))
    if tests < 5:
        fail(f"You have {tests} test(s) in {path}. Add the two tests described in the instructions (5 in total).")
    if "AWS::CloudWatch::Alarm" not in source:
        fail("None of your tests checks the failure queue's alarm yet (AWS::CloudWatch::Alarm).")
    if ("pytest.raises" if python else "toThrow") not in source:
        fail("Add a test that a batch size over ten is refused, with " + ("pytest.raises." if python else "toThrow."))
    passed, output = ctx.run_tests()
    print(output)
    if not passed:
        fail("Some tests fail. The output above shows which, and why.")
    return f"All your tests pass, including {tests} for the QueueProcessor."
