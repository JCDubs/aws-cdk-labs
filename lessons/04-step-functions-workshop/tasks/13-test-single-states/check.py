import re

from labkit.checks import fail, identity, run


@run
def check(ctx):
    path = "tests/unit/test_workflow_states.py" if ctx.language == "python" else "test/workflow-states.test.ts"
    source = ctx.read(path)
    if not source:
        fail(f"There's no {path} yet. Create it with the tests from the instructions.")
    if not re.search(r"run_state|test_state|TestStateCommand", source):
        fail("Your tests should call Step Functions' TestState API.")
    pattern = r"\bdef test_" if ctx.language == "python" else r"\btest\("
    tests = len(re.findall(pattern, source))
    if tests < 4:
        fail(f"You have {tests} test(s) in {path}. Add the two tests described in the instructions (4 in total).")
    if "States.Timeout" not in source:
        fail("None of your tests mocks a States.Timeout yet.")
    identity()
    passed, output = ctx.run_tests()
    print(output)
    if not passed:
        fail("Some tests fail. The output above shows which, and why.")
    if re.search(r"\bskipped\b", output):
        fail("Your TestState tests were skipped. They run when AWS_PROFILE is set, as it is in the lab's terminal.")
    return f"All {tests} TestState tests pass: Step Functions itself agrees each state goes where you meant."
