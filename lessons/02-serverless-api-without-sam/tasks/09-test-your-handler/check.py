import re

from labkit.checks import fail, run


@run
def check(ctx):
    path = "tests/unit/test_items_handler.py" if ctx.language == "python" else "test/items.test.ts"
    source = ctx.read(path)
    if not source:
        fail(f"There's no {path} yet. Create it with the tests from the instructions.")
    pattern = r"\bdef test_" if ctx.language == "python" else r"\btest\("
    tests = len(re.findall(pattern, source))
    if tests < 5:
        fail(f"You have {tests} handler test(s). Add the two tests described in the instructions (5 in total).")
    for needed, what in (("DELETE /items/{id}", "deleting an item"), ("400", "a request without a price")):
        if needed not in source:
            fail(f"None of your handler tests covers {what} yet.")
    passed, output = ctx.run_tests()
    print(output)
    if not passed:
        fail("Some tests fail. The output above shows which, and why.")
    return f"All {tests} handler tests pass, without touching AWS."
