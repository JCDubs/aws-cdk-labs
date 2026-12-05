## Put an API in front of it

The workshop's last build step creates a REST API called `WildRydes` in API Gateway, a **Cognito user pool authorizer**, a `/ride` resource with CORS turned on, and a `POST` method that invokes `RequestUnicorn` through a **Lambda proxy integration**, then deploys it to a `prod` stage. That's around twenty console clicks. Here it's one block of code, and the CDK deploys the stage for you.

::: python
Add the import:

```python
from aws_cdk import aws_apigateway as apigateway
```

Then, after the function:

```python
        # The API: POST /ride, for signed-in riders only
        api = apigateway.RestApi(self, "WildRydesApi")
        authorizer = apigateway.CognitoUserPoolsAuthorizer(self, "RidersAuthorizer", cognito_user_pools=[user_pool])

        ride_request = api.add_model(
            "RideRequest",
            content_type="application/json",
            schema=apigateway.JsonSchema(
                schema=apigateway.JsonSchemaVersion.DRAFT4,
                type=apigateway.JsonSchemaType.OBJECT,
                required=["PickupLocation"],
                properties={
                    "PickupLocation": apigateway.JsonSchema(
                        type=apigateway.JsonSchemaType.OBJECT,
                        required=["Latitude", "Longitude"],
                        properties={
                            "Latitude": apigateway.JsonSchema(type=apigateway.JsonSchemaType.NUMBER),
                            "Longitude": apigateway.JsonSchema(type=apigateway.JsonSchemaType.NUMBER),
                        },
                    )
                },
            ),
        )

        ride = api.root.add_resource("ride")
        ride.add_method(
            "POST",
            apigateway.LambdaIntegration(request_unicorn),
            authorizer=authorizer,
            authorization_type=apigateway.AuthorizationType.COGNITO,
            request_models={"application/json": ride_request},
            request_validator_options=apigateway.RequestValidatorOptions(
                validate_request_body=True,
                validate_request_parameters=True,
            ),
        )

        # Let the website, and only the website, call the API from the browser
        ride.add_cors_preflight(
            allow_origins=[website_url],
            allow_methods=["POST"],
            allow_headers=["Authorization", "Content-Type"],
        )
        api.add_gateway_response(
            "ClientErrors",
            type=apigateway.ResponseType.DEFAULT_4_XX,
            response_headers={"Access-Control-Allow-Origin": f"'{website_url}'"},
        )
```
:::
::: typescript
Add the import:

```typescript
import * as apigateway from "aws-cdk-lib/aws-apigateway";
```

Then, after the function:

```typescript
    // The API: POST /ride, for signed-in riders only
    const api = new apigateway.RestApi(this, "WildRydesApi");
    const authorizer = new apigateway.CognitoUserPoolsAuthorizer(this, "RidersAuthorizer", {
      cognitoUserPools: [userPool],
    });

    const rideRequest = api.addModel("RideRequest", {
      contentType: "application/json",
      schema: {
        schema: apigateway.JsonSchemaVersion.DRAFT4,
        type: apigateway.JsonSchemaType.OBJECT,
        required: ["PickupLocation"],
        properties: {
          PickupLocation: {
            type: apigateway.JsonSchemaType.OBJECT,
            required: ["Latitude", "Longitude"],
            properties: {
              Latitude: { type: apigateway.JsonSchemaType.NUMBER },
              Longitude: { type: apigateway.JsonSchemaType.NUMBER },
            },
          },
        },
      },
    });

    const ride = api.root.addResource("ride");
    ride.addMethod("POST", new apigateway.LambdaIntegration(requestUnicorn), {
      authorizer,
      authorizationType: apigateway.AuthorizationType.COGNITO,
      requestModels: { "application/json": rideRequest },
      requestValidatorOptions: { validateRequestBody: true, validateRequestParameters: true },
    });

    // Let the website, and only the website, call the API from the browser
    ride.addCorsPreflight({
      allowOrigins: [websiteUrl],
      allowMethods: ["POST"],
      allowHeaders: ["Authorization", "Content-Type"],
    });
    api.addGatewayResponse("ClientErrors", {
      type: apigateway.ResponseType.DEFAULT_4XX,
      responseHeaders: { "Access-Control-Allow-Origin": `'${websiteUrl}'` },
    });
```
:::

What each part does:

- **`RestApi`** creates the API and, by default, a deployment and a `prod` stage, the workshop's stage name. It also adds a stack output with the invoke URL.
- **`CognitoUserPoolsAuthorizer`** checks the token in the `Authorization` header against your user pool. No valid token, no call to your function: API Gateway answers 401 itself.
- **The `RideRequest` model** is a JSON schema for the body: a `PickupLocation` with a numeric `Latitude` and `Longitude`. With the **request validator**, API Gateway rejects a bad body with 400 before your function runs (and pays). This fixes cdk-nag's **APIG2** rule, and it's something the workshop doesn't do.
- **`LambdaIntegration`** is the workshop's Lambda proxy integration: the function gets the whole request and returns the whole response. The CDK also adds the permission that lets API Gateway invoke the function.
- **CORS.** The workshop allows any origin (`*`). Here the preflight (`OPTIONS`) answer, the function's header and the gateway's own 4XX errors (such as an expired token's 401) all name only your CloudFront address, so other websites can't call your API from a visitor's browser.

### Run cdk-nag

```bash
cdk synth
```

cdk-nag reports three findings on the API:

- **AwsSolutions-APIG1** and **APIG6:** no access logging, and no execution logging on the stage.
- **AwsSolutions-APIG3:** no AWS WAF.

API Gateway can only write logs once the account has a CloudWatch role set in API Gateway's settings, which applies to every API in the account and Region. That's a decision for whoever owns the account, not for this stack. Acknowledge all three, after the API:

::: python
```python
        Validations.of(api).acknowledge(
            Acknowledgment(
                id="AwsSolutions-APIG1",
                reason="API Gateway logging needs an account-wide CloudWatch role, which this lesson doesn't change.",
            ),
            Acknowledgment(
                id="AwsSolutions-APIG6",
                reason="API Gateway logging needs an account-wide CloudWatch role, which this lesson doesn't change.",
            ),
            Acknowledgment(id="AwsSolutions-APIG3", reason="No AWS WAF for a lab API: it has a monthly cost."),
        )
```
:::
::: typescript
```typescript
    cdk.Validations.of(api).acknowledge(
      {
        id: "AwsSolutions-APIG1",
        reason: "API Gateway logging needs an account-wide CloudWatch role, which this lesson doesn't change.",
      },
      {
        id: "AwsSolutions-APIG6",
        reason: "API Gateway logging needs an account-wide CloudWatch role, which this lesson doesn't change.",
      },
      { id: "AwsSolutions-APIG3", reason: "No AWS WAF for a lab API: it has a monthly cost." },
    );
```
:::

Run `cdk synth` again until it succeeds, then press **Check**.
