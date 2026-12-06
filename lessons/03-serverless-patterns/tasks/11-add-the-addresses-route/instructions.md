## Send addresses straight to the bus

The last route. API Gateway calls EventBridge's `PutEvents` itself, with the request body as the event's detail.

::: python
In `user_profile_stack.py`, change the integrations import to:

```python
from aws_cdk.aws_apigatewayv2_integrations import HttpEventBridgeIntegration, HttpSqsIntegration
```

Add this after the favourites route:

```python
        api.add_routes(
            path="/addresses",
            methods=[apigwv2.HttpMethod.POST],
            integration=HttpEventBridgeIntegration(
                "AddressesIntegration",
                event_bus_ref=bus.event_bus_ref,
                parameter_mapping=apigwv2.ParameterMapping()
                .custom("Source", "user-profile.api")
                .custom("DetailType", "AddressAdded")
                .custom("Detail", "$request.body"),
            ),
        )
```

Then replace the `ApiUrl` output with three outputs:

```python
        # What you need after cdk deploy
        CfnOutput(self, "ApiUrl", value=api.url)
        CfnOutput(self, "TableName", value=self.table.table_name)
        CfnOutput(self, "FavouritesFailureQueueUrl", value=favourites.failures.queue.queue_url)
```
:::
::: typescript
In `user-profile-stack.ts`, change the integrations import to:

```typescript
import { HttpEventBridgeIntegration, HttpSqsIntegration } from "aws-cdk-lib/aws-apigatewayv2-integrations";
```

Add this after the favourites route:

```typescript
    api.addRoutes({
      path: "/addresses",
      methods: [apigwv2.HttpMethod.POST],
      integration: new HttpEventBridgeIntegration("AddressesIntegration", {
        eventBusRef: bus.eventBusRef,
        parameterMapping: new apigwv2.ParameterMapping()
          .custom("Source", "user-profile.api")
          .custom("DetailType", "AddressAdded")
          .custom("Detail", "$request.body"),
      }),
    });
```

Then replace the `ApiUrl` output with three outputs:

```typescript
    // What you need after cdk deploy
    new cdk.CfnOutput(this, "ApiUrl", { value: api.url! });
    new cdk.CfnOutput(this, "TableName", { value: this.table.tableName });
    new cdk.CfnOutput(this, "FavouritesFailureQueueUrl", { value: favourites.failures.queue.queueUrl });
```
:::

### What each part does

- **`HttpEventBridgeIntegration`** sends `PutEvents` to your bus, through a role the CDK creates that may only put events on that bus. The integration fills in `EventBusName` for you.
- **`Source` and `DetailType`** are fixed values, not taken from the request. They must match the rule's pattern from task 10 exactly, or the event lands on the bus and nothing hears it. (This task's **Check** compares them for you.)
- **`Detail`** is the request body, which must be a JSON object: it becomes the event's `detail`, which your handler reads.
- **The outputs.** `TableName` lets you look in the table after you deploy, and `FavouritesFailureQueueUrl` lets you look in the failure queue in task 16.

A caller can't choose the event's source or type, only its detail. That's a small safety feature: nobody can use your API to put other kinds of events on your bus.

### Synthesise it

```bash
cdk synth
```

Find the second integration, with `IntegrationSubtype: EventBridge-PutEvents`. Then press **Check**.
