## Send favourites straight to the queue

Now the front door. In lesson 2, every route went to a function. This route goes straight to SQS: API Gateway calls SQS's `SendMessage` itself, with the request body as the message, and answers as soon as SQS has stored it.

::: python
In `user_profile_stack.py`, add to the imports:

```python
from aws_cdk import CfnOutput
from aws_cdk import aws_apigatewayv2 as apigwv2
from aws_cdk.aws_apigatewayv2_integrations import HttpSqsIntegration
```

(Or add `CfnOutput` to the existing `from aws_cdk import ...` line.) Then add this at the end of `__init__`, after the failure queue:

```python
        # The HTTP API hands each request straight to SQS or EventBridge: no function in between
        api = apigwv2.HttpApi(self, "ProfileApi")
        api.add_routes(
            path="/favourites",
            methods=[apigwv2.HttpMethod.POST],
            integration=HttpSqsIntegration(
                "FavouritesIntegration",
                queue=favourites.queue,
                parameter_mapping=apigwv2.ParameterMapping()
                .custom("QueueUrl", favourites.queue.queue_url)
                .custom("MessageBody", "$request.body"),
            ),
        )

        # The URL to call, printed after cdk deploy
        CfnOutput(self, "ApiUrl", value=api.url)
```
:::
::: typescript
In `user-profile-stack.ts`, add to the imports:

```typescript
import * as apigwv2 from "aws-cdk-lib/aws-apigatewayv2";
import { HttpSqsIntegration } from "aws-cdk-lib/aws-apigatewayv2-integrations";
```

Then add this at the end of the constructor, after the failure queue:

```typescript
    // The HTTP API hands each request straight to SQS or EventBridge: no function in between
    const api = new apigwv2.HttpApi(this, "ProfileApi");
    api.addRoutes({
      path: "/favourites",
      methods: [apigwv2.HttpMethod.POST],
      integration: new HttpSqsIntegration("FavouritesIntegration", {
        queue: favourites.queue,
        parameterMapping: new apigwv2.ParameterMapping()
          .custom("QueueUrl", favourites.queue.queueUrl)
          .custom("MessageBody", "$request.body"),
      }),
    });

    // The URL to call, printed after cdk deploy
    new cdk.CfnOutput(this, "ApiUrl", { value: api.url! });
```
:::

### What each part does

- **`HttpSqsIntegration`** is an [AWS service integration](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-develop-integrations-aws-services.html) for HTTP APIs. By default it sends `SendMessage`. The CDK also creates a role that API Gateway uses to call SQS, allowed to send messages to this one queue and nothing else.
- **The parameter mapping** fills in `SendMessage`'s parameters from the request. `QueueUrl` is your queue. `$request.body` is the whole request body, so whatever JSON the caller sends becomes the message, as your handler expects. (Left to its defaults, the integration would only send a field called `MessageBody` from inside the body.)
- **No function.** Compare lesson 2, where a function sat behind every route. Here nothing of yours runs while the caller waits, so the API answers in milliseconds, and keeps accepting favourites even if the function is broken or the table is busy.

The workshop does the same with a REST API and a VTL mapping template. With an HTTP API, it's two lines of mapping.

### Synthesise it

```bash
cdk synth
```

Find the `AWS::ApiGatewayV2::Integration`: `IntegrationSubtype: SQS-SendMessage`, a `CredentialsArn` (the role) and the two `RequestParameters`. Then press **Check**.
