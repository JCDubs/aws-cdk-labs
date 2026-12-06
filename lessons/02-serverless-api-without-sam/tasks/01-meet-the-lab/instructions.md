## Meet the lab

This lesson rebuilds the API Gateway tutorial [Create a CRUD HTTP API with Lambda and DynamoDB](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-dynamo-db.html). Have it open in another tab: you'll reach the same result, in code.

### What the tutorial builds

- A **DynamoDB table** of items, keyed on `id`.
- One **Lambda function** that reads and writes the table.
- An **HTTP API** in API Gateway with four routes, all sent to that function:

| Route | What it does |
| --- | --- |
| `PUT /items` | Creates or replaces an item from the JSON you send |
| `GET /items` | Lists every item |
| `GET /items/{id}` | Returns one item |
| `DELETE /items/{id}` | Deletes one item |

That's **CRUD**: create, read, update and delete. The tutorial finishes by calling each route with `curl`. Your lab check does the same.

### Console, SAM or CDK?

The tutorial clicks through four consoles, then points you to an AWS SAM template if you'd rather automate it. The Skill Builder lab [Building a Serverless API](https://classcentral.com/course/lab-building-a-serverless-api-264518) teaches that SAM workflow: `sam build`, `sam deploy --guided`, curl, change, redeploy.

> **SAM vs CDK**
>
> | | AWS SAM | AWS CDK |
> | --- | --- | --- |
> | You write | YAML: a CloudFormation template with SAM's shorthand resources | Python or TypeScript that *generates* the template |
> | A function with an API | `AWS::Serverless::Function` with an `HttpApi` event | `Function` plus `HttpApi.addRoutes` |
> | Permissions | Policy templates such as `DynamoDBCrudPolicy` | `table.grantReadWriteData(fn)`, scoped to one table |
> | Reuse | Copy and paste, or nested applications | Classes, functions, loops and libraries |
> | Testing the template | Linting the YAML | Assertion tests in your usual test runner |
> | Guardrails | Add a separate tool | cdk-nag runs inside `cdk synth` |
> | Local testing | `sam local invoke` and `sam local start-api` | Unit tests for handlers; the CDK can work with SAM CLI for local runs |
> | Deploys | `sam deploy` | `cdk deploy` |
>
> Both end as a CloudFormation stack. SAM is a fine choice for a small serverless app. The CDK earns its keep when the app grows: you share constructs between stacks, test the infrastructure like code and keep guardrails in the build.

### Where this lesson differs from the tutorial

- **Code, not clicks.** Every resource is in your CDK app, and `cdk destroy` replaces the tutorial's five manual deletes.
- **No hard-coded names.** The tutorial writes the table name into the function's code. You'll pass it in as an environment variable.
- **Least privilege.** The tutorial uses a managed policy template "for simplicity". You'll grant the function access to one table, and nothing else.
- **Same answers in both languages.** The tutorial's Python and Node.js code answer `GET` in different shapes. Your handler returns the Node.js shapes in both languages, plus a `404` for a missing item and a `400` for a bad request.
- **Logs, traces and metrics.** The handler uses [Powertools for AWS Lambda](https://docs.aws.amazon.com/powertools/) for structured logs, X-Ray traces and CloudWatch metrics, and the API keeps an access log.
- **Proof.** Assertion tests, handler tests with DynamoDB mocked, cdk-nag, a lab check and an integration test.

You'll need [lesson 0](../00-console-to-code/README.md) done first: it bootstrapped your account and taught the basics this lesson builds on.

Press **Check** to start.
