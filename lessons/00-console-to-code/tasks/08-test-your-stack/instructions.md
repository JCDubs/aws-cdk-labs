## Test your stack

cdk-nag checks general rules. **Tests** check *your* rules: the function says hello, the URL is public on purpose, logs are kept for a week, no managed policies sneak back in. The CDK's `assertions` module synthesises a stack in memory so you can test the template in seconds, with no AWS account.

::: python
`cdk init` made an example test. Open `hello-cdk/tests/unit/test_hello_cdk_stack.py` and replace its contents with:

```python
import aws_cdk as cdk
from aws_cdk.assertions import Match, Template

from hello_cdk.hello_cdk_stack import HelloCdkStack


def make_template() -> Template:
    app = cdk.App()
    return Template.from_stack(HelloCdkStack(app, "TestStack"))


def test_function_says_hello():
    template = make_template()
    template.resource_count_is("AWS::Lambda::Function", 1)
    template.has_resource_properties(
        "AWS::Lambda::Function",
        {"Runtime": "python3.14", "Code": {"ZipFile": Match.string_like_regexp("Hello")}},
    )


def test_function_has_a_public_url():
    make_template().has_resource_properties("AWS::Lambda::Url", {"AuthType": "NONE"})
```

Now add two tests of your own, using the same pattern:

- `test_logs_are_kept_for_a_week`: the `AWS::Logs::LogGroup` has `RetentionInDays` of `7`.
- `test_no_managed_policies`: the `AWS::IAM::Role` has no `ManagedPolicyArns` (use `Match.absent()`).
:::
::: typescript
`cdk init` made an example test. Open `hello-cdk/test/hello-cdk.test.ts` and replace its contents with:

```typescript
import * as cdk from "aws-cdk-lib";
import { Match, Template } from "aws-cdk-lib/assertions";
import { HelloCdkStack } from "../lib/hello-cdk-stack";

function makeTemplate(): Template {
  const app = new cdk.App();
  return Template.fromStack(new HelloCdkStack(app, "TestStack"));
}

test("the function says hello", () => {
  const template = makeTemplate();
  template.resourceCountIs("AWS::Lambda::Function", 1);
  template.hasResourceProperties("AWS::Lambda::Function", {
    Runtime: "nodejs24.x",
    Code: { ZipFile: Match.stringLikeRegexp("Hello") },
  });
});

test("the function has a public URL", () => {
  makeTemplate().hasResourceProperties("AWS::Lambda::Url", { AuthType: "NONE" });
});
```

Now add two tests of your own, using the same pattern:

- `"logs are kept for a week"`: the `AWS::Logs::LogGroup` has `RetentionInDays` of `7`.
- `"no managed policies"`: the `AWS::IAM::Role` has no `ManagedPolicyArns` (use `Match.absent()`).
:::

Each assertion throws if the template doesn't match, which fails the test. Run your tests in the terminal:

::: python
```bash
pip install -r requirements-dev.txt
python -m pytest
```

The first line installs pytest into your virtual environment (it's in `requirements-dev.txt`, not `requirements.txt`, because your deployed app doesn't need it). pytest then finds every `test_*` function under `tests` and runs it. Add `-v` to see each test's name.
:::
::: typescript
```bash
npm test
```

`npm test` runs the `test` script from `package.json`: [Jest](https://jestjs.io/), which `cdk init` set up. Jest finds every `test(...)` in the `test` folder and runs it.
:::

Make them all pass, then press **Check**: it runs them too.

<details><summary>Hint</summary>

`has_resource_properties` / `hasResourceProperties` takes the resource type and a *partial* set of properties: anything you don't list is ignored.

</details>
