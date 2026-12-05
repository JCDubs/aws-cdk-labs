## Test your stack

cdk-nag checks general rules. Your tests check the rules that make this app Wild Rydes: the site isn't public, a ride needs a signed-in rider, rides are keyed by `RideId`, and the function can only *put* rides. Write them before you deploy anything.

::: python
Open `wild-rydes/tests/unit/test_wild_rydes_stack.py` and replace its contents with:

```python
import aws_cdk as cdk
from aws_cdk.assertions import Match, Template

from wild_rydes.wild_rydes_stack import WildRydesStack


def make_template() -> Template:
    app = cdk.App()
    return Template.from_stack(WildRydesStack(app, "TestStack"))


def test_website_bucket_is_private():
    make_template().has_resource_properties(
        "AWS::S3::Bucket",
        {
            "PublicAccessBlockConfiguration": {
                "BlockPublicAcls": True,
                "BlockPublicPolicy": True,
                "IgnorePublicAcls": True,
                "RestrictPublicBuckets": True,
            }
        },
    )


def test_ride_needs_a_signed_in_rider():
    make_template().has_resource_properties(
        "AWS::ApiGateway::Method",
        {"HttpMethod": "POST", "AuthorizationType": "COGNITO_USER_POOLS"},
    )
```

Now add two tests of your own:

- `test_rides_are_keyed_by_ride_id`: the `AWS::DynamoDB::GlobalTable` has a `KeySchema` of `[{"AttributeName": "RideId", "KeyType": "HASH"}]`.
- `test_function_can_only_put_rides`: an `AWS::IAM::Policy` has a statement with `"Action": "dynamodb:PutItem"` and `"Effect": "Allow"`. Use `Match.array_with([Match.object_like({...})])` for the `Statement` list, because the policy also holds the log group's statement.
:::
::: typescript
Open `wild-rydes/test/wild-rydes.test.ts` and replace its contents with:

```typescript
import * as cdk from "aws-cdk-lib";
import { Match, Template } from "aws-cdk-lib/assertions";
import { WildRydesStack } from "../lib/wild-rydes-stack";

function makeTemplate(): Template {
  const app = new cdk.App();
  return Template.fromStack(new WildRydesStack(app, "TestStack"));
}

test("the website bucket is private", () => {
  makeTemplate().hasResourceProperties("AWS::S3::Bucket", {
    PublicAccessBlockConfiguration: {
      BlockPublicAcls: true,
      BlockPublicPolicy: true,
      IgnorePublicAcls: true,
      RestrictPublicBuckets: true,
    },
  });
});

test("a ride needs a signed-in rider", () => {
  makeTemplate().hasResourceProperties("AWS::ApiGateway::Method", {
    HttpMethod: "POST",
    AuthorizationType: "COGNITO_USER_POOLS",
  });
});
```

Now add two tests of your own:

- `"rides are keyed by RideId"`: the `AWS::DynamoDB::GlobalTable` has a `KeySchema` of `[{ AttributeName: "RideId", KeyType: "HASH" }]`.
- `"the function can only put rides"`: an `AWS::IAM::Policy` has a statement with `Action: "dynamodb:PutItem"` and `Effect: "Allow"`. Use `Match.arrayWith([Match.objectLike({...})])` for the `Statement` list, because the policy also holds the log group's statement.
:::

When a grant allows a single action, the CDK writes `Action` as a string rather than a list. If someone later swaps the grant for a broader one, the last test fails: that's the kind of change you want a test to catch in a pull request.

Run your tests:

::: python
```bash
pip install -r requirements-dev.txt
python -m pytest
```
:::
::: typescript
```bash
npm test
```

The first run takes a little longer: each test synthesises the stack, which bundles the function with esbuild.
:::

Make them all pass, then press **Check**: it runs them too.
