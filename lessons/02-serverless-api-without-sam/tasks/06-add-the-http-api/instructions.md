## Add the HTTP API

Steps 3 to 6 of the tutorial create an API, four routes, an integration, and attach the integration to each route. In the CDK that's a few lines.

::: python
Add the imports at the top of `items-api/items_api/items_api_stack.py` (and `CfnOutput` to the first line):

```python
from aws_cdk import Aws, CfnOutput, RemovalPolicy, Stack
from aws_cdk import aws_apigatewayv2 as apigwv2
from aws_cdk.aws_apigatewayv2_integrations import HttpLambdaIntegration
```

Then add this after the grant:

```python
        # The HTTP API, and one integration that sends every route to the function
        api = apigwv2.HttpApi(self, "ItemsApi")
        integration = HttpLambdaIntegration("ItemsIntegration", items_function)
        api.add_routes(
            path="/items",
            methods=[apigwv2.HttpMethod.GET, apigwv2.HttpMethod.PUT],
            integration=integration,
        )
        api.add_routes(
            path="/items/{id}",
            methods=[apigwv2.HttpMethod.GET, apigwv2.HttpMethod.DELETE],
            integration=integration,
        )

        # The URL to call, printed after cdk deploy
        CfnOutput(self, "ApiUrl", value=api.url)
```
:::
::: typescript
Add the imports at the top of `items-api/lib/items-api-stack.ts`:

```typescript
import * as apigwv2 from "aws-cdk-lib/aws-apigatewayv2";
import { HttpLambdaIntegration } from "aws-cdk-lib/aws-apigatewayv2-integrations";
```

Then add this after the grant:

```typescript
    // The HTTP API, and one integration that sends every route to the function
    const api = new apigwv2.HttpApi(this, "ItemsApi");
    const integration = new HttpLambdaIntegration("ItemsIntegration", itemsFunction);
    api.addRoutes({
      path: "/items",
      methods: [apigwv2.HttpMethod.GET, apigwv2.HttpMethod.PUT],
      integration,
    });
    api.addRoutes({
      path: "/items/{id}",
      methods: [apigwv2.HttpMethod.GET, apigwv2.HttpMethod.DELETE],
      integration,
    });

    // The URL to call, printed after cdk deploy
    new cdk.CfnOutput(this, "ApiUrl", { value: api.url! });
```

(`api.url` could be undefined if the API had no default stage, so the `!` tells TypeScript you know it has one.)
:::

### What each part does

- **`HttpApi`** is an API Gateway **HTTP API**, as in the tutorial. API Gateway has REST APIs and HTTP APIs: HTTP APIs have fewer features and cost less, which suits a simple API like this one. It comes with a `$default` stage that deploys every change automatically, so its URL works as soon as the stack is up.
- **`HttpLambdaIntegration`** is the tutorial's integration: it sends the whole request to your function and returns whatever the function answers (a **proxy** integration). It also adds the permission that lets API Gateway invoke the function.
- **`add_routes` / `addRoutes`** creates one route per method and path: four routes from two calls. `{id}` is a path parameter, which arrives in the handler's `pathParameters`.
- **The output** prints the API's URL when you deploy, as lesson 0 did for the function URL.

### Synthesise it

```bash
cdk synth
```

Find the four `AWS::ApiGatewayV2::Route` resources and their `RouteKey`s: `GET /items`, `PUT /items`, `GET /items/{id}` and `DELETE /items/{id}`. These are the strings your handler switches on. You'll also see four `AWS::Lambda::Permission` resources, one per route, which the integration added for you. Then press **Check**.
