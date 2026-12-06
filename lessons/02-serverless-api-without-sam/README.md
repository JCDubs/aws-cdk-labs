# Lesson 2: Your First Serverless API Without SAM

Rebuild the API Gateway tutorial [Create a CRUD HTTP API with Lambda and DynamoDB](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-dynamo-db.html) by writing the code yourself, with the AWS CDK instead of console clicks or a SAM template.

## What you'll build

The tutorial's API: a DynamoDB table of items, one Lambda function, and an HTTP API with four routes (`PUT /items`, `GET /items`, `GET /items/{id}` and `DELETE /items/{id}`). At the end, the tutorial's `curl` commands create, list, get and delete an item. Around it you'll build:

- a handler kept in your project, that reads the table name from its environment and uses Powertools for AWS Lambda for structured logs, X-Ray traces and CloudWatch metrics;
- a grant to one table instead of the tutorial's managed policy, and the function's own log group;
- an API access log, set through a CDK escape hatch;
- cdk-nag's AWS Solutions checks, with each finding fixed or acknowledged with a written reason;
- assertion tests for the stack, and unit tests for the handler with DynamoDB mocked;
- a **lab check** that calls each route, and an **integration test** of your own that does the same from your project, as a pipeline would.

The first task compares SAM with the CDK, so you know what you're trading.

## How the lesson is laid out

Pick **Python** or **TypeScript** at the top of the lab page. Both build the same stack, in the same order.

| Task | What you do | Needs AWS? |
| --- | --- | --- |
| 1. Meet the lab | What the tutorial builds, and SAM vs CDK | |
| 2. Create the project with cdk init | `cdk init app` in an empty `items-api` folder | |
| 3. Add the DynamoDB table | A `TableV2` keyed on `id` | |
| 4. Write the Lambda handler | The four routes, with Powertools logs, traces and metrics | |
| 5. Add the Lambda function | Environment, active tracing and a grant to the table | |
| 6. Add the HTTP API | Four routes, one Lambda integration, an output | |
| 7. Turn on cdk-nag and fix what it finds | A role and log group, an access log and three acknowledgements | |
| 8. Test your stack | Assertion tests on the template | |
| 9. Test your handler | Unit tests with DynamoDB mocked | |
| 10. Deploy your API | `cdk deploy --outputs-file outputs.json` | Yes |
| 11. Call your API | The tutorial's `curl` commands, then logs, traces and metrics; the lab check calls them too | Yes |
| 12. Write an integration test | A test that calls the deployed API | Yes |
| 13. Clean up | `cdk destroy` | Yes |

Tasks 1 to 9 work without AWS (tasks 2, 4 and 7 download libraries), so you can write and check the code before you sign in. Stuck? Each task has a **Show solution** button.

Your project is saved in `workspace/02-serverless-api-without-sam/<language>/items-api/` (git ignores it).

## Before you start

- [Lesson 0](../00-console-to-code/README.md), which bootstraps your account and introduces `cdk init`, tests and cdk-nag.
- Everything in the repo's [Before you start](../../README.md#before-you-start) list.
- An AWS account you can experiment in, and a profile for it, as in lesson 0.

## Run it

From the repo root, run `./start.sh --profile <your-profile> --region <your-region>`, open **Lesson 2**, choose a language and start with task 1.

## Cost and clean-up

The lesson uses on-demand DynamoDB, Lambda, HTTP API and X-Ray requests, and a few custom CloudWatch metrics, which are charged by use; a lesson's worth of calls is small, and much of it may fall inside the AWS free tier. Both log groups keep logs for one week. Task 13 deletes the stack, including the table, its items and both log groups (they have `RemovalPolicy.DESTROY`). The `CDKToolkit` bootstrap stack stays because every lesson uses it.

The API is public while the stack exists, as in the AWS tutorial. Do the clean-up task when you finish.

## Next

You have a tested serverless API in code. Next, put a sign-in in front of an API and serve a website from it in [lesson 1, Wild Rydes](../../README.md#lessons), or move on to the other serverless lessons as they arrive.
