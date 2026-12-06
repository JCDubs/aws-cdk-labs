## Test your stack

cdk-nag checks general rules. Your tests check *your* rules: the table is keyed on `id` and is deleted with the stack, the function knows the table's name and is traced, the API has exactly the tutorial's four routes, the API keeps an access log and no managed policies creep back in. As in lesson 0, the assertions module synthesises the stack in memory, with no AWS account.

::: python
Replace the contents of `items-api/tests/unit/test_items_api_stack.py` with:

```python
import aws_cdk as cdk
from aws_cdk.assertions import Match, Template

from items_api.items_api_stack import ItemsApiStack


def make_template() -> Template:
    app = cdk.App()
    return Template.from_stack(ItemsApiStack(app, "TestStack"))


def test_table_is_keyed_on_id_and_deleted_with_the_stack():
    make_template().has_resource(
        "AWS::DynamoDB::GlobalTable",
        {
            "Properties": {"KeySchema": [{"AttributeName": "id", "KeyType": "HASH"}]},
            "DeletionPolicy": "Delete",
        },
    )


def test_function_knows_the_table_name_and_is_traced():
    make_template().has_resource_properties(
        "AWS::Lambda::Function",
        {
            "Runtime": "python3.14",
            "Environment": {"Variables": {"TABLE_NAME": Match.any_value()}},
            "TracingConfig": {"Mode": "Active"},
        },
    )


def test_api_has_the_tutorials_four_routes():
    template = make_template()
    template.resource_count_is("AWS::ApiGatewayV2::Route", 4)
    for route_key in ("GET /items", "PUT /items", "GET /items/{id}", "DELETE /items/{id}"):
        template.has_resource_properties("AWS::ApiGatewayV2::Route", {"RouteKey": route_key})
```

Now add two tests of your own, using the same pattern:

- `test_api_logs_every_request`: the `AWS::ApiGatewayV2::Stage` has `AccessLogSettings` with a `DestinationArn` (use `Match.any_value()`).
- `test_no_managed_policies`: the `AWS::IAM::Role` has no `ManagedPolicyArns` (use `Match.absent()`).

Then install the development libraries (pytest, and the handler's libraries from task 4) and run the tests:

```bash
pip install -r requirements-dev.txt
python -m pytest
```
:::
::: typescript
Replace the contents of `items-api/test/items-api.test.ts` with:

```typescript
import * as cdk from "aws-cdk-lib";
import { Match, Template } from "aws-cdk-lib/assertions";
import { ItemsApiStack } from "../lib/items-api-stack";

function makeTemplate(): Template {
  const app = new cdk.App();
  return Template.fromStack(new ItemsApiStack(app, "TestStack"));
}

test("the table is keyed on id and deleted with the stack", () => {
  makeTemplate().hasResource("AWS::DynamoDB::GlobalTable", {
    Properties: { KeySchema: [{ AttributeName: "id", KeyType: "HASH" }] },
    DeletionPolicy: "Delete",
  });
});

test("the function knows the table's name and is traced", () => {
  makeTemplate().hasResourceProperties("AWS::Lambda::Function", {
    Runtime: "nodejs24.x",
    Environment: { Variables: { TABLE_NAME: Match.anyValue() } },
    TracingConfig: { Mode: "Active" },
  });
});

test("the API has the tutorial's four routes", () => {
  const template = makeTemplate();
  template.resourceCountIs("AWS::ApiGatewayV2::Route", 4);
  for (const routeKey of ["GET /items", "PUT /items", "GET /items/{id}", "DELETE /items/{id}"]) {
    template.hasResourceProperties("AWS::ApiGatewayV2::Route", { RouteKey: routeKey });
  }
});
```

Now add two tests of your own, using the same pattern:

- `"the API logs every request"`: the `AWS::ApiGatewayV2::Stage` has `AccessLogSettings` with a `DestinationArn` (use `Match.anyValue()`).
- `"no managed policies"`: the `AWS::IAM::Role` has no `ManagedPolicyArns` (use `Match.absent()`).

Then run the tests:

```bash
npm test
```

The stack includes a `NodejsFunction`, so each test bundles the handler with esbuild. That's why these tests take a few seconds rather than milliseconds.
:::

### What's new since lesson 0

- **`has_resource` / `hasResource`** matches the whole resource, not just its `Properties`. You need it for `DeletionPolicy`, which sits beside `Properties` in the template.
- **`Match.any_value()` / `Match.anyValue()`** says "this must be here, whatever it is". The table's name is a `Ref` to the table, which you don't need to spell out.
- **The loop** checks each route key in turn. Tests are code, so you can use loops and helpers like anywhere else.

Make all five pass, then press **Check**: it runs them too.
