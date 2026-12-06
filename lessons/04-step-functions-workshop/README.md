# Lesson 4: Step Functions Workshop, Code First

Rebuild the core of [The AWS Step Functions Workshop](https://catalog.workshops.aws/stepfunctions/en-US), with the Developer Guide's tutorials on [handling errors](https://docs.aws.amazon.com/step-functions/latest/dg/tutorial-handling-error-conditions.html) and [waiting for human approval](https://docs.aws.amazon.com/step-functions/latest/dg/tutorial-human-approval.html), by writing the workflow yourself in the AWS CDK instead of Workflow Studio.

## What you'll build

An order workflow in AWS Step Functions, written in JSONata:

- **ReceiveOrder** works out the order's total and keeps it in a workflow variable;
- **SaveOrder** writes the order to DynamoDB with a direct SDK integration, no Lambda function in between;
- **CheckStock**, a Map state, asks a stock function about each item. It **retries** a stock service that's down, with backoff and jitter, and **catches** an out-of-stock error to reject the order, as in the error-handling tutorial;
- **NeedsApproval** sends orders over 100 to **WaitForApproval**, which emails a **task token** through SNS and pauses, for up to an hour, until you answer with `aws stepfunctions send-task-success`, as in the human-approval tutorial;
- **ApproveOrder** and **RejectOrder** record the outcome, and the reason, in DynamoDB.

Around it you'll build:

- cdk-nag's AWS Solutions checks: logs and X-Ray traces for the workflow, a topic that insists on SSL, least-privilege roles and two acknowledged wildcards;
- assertion tests on the workflow's definition, and tests of single states with the Step Functions **TestState** API and mocks;
- a **lab check** that runs four orders through your workflow, approves one with its task token and checks each outcome.

The first task explains Step Functions' states and how the lesson differs from the workshop.

## How the lesson is laid out

Pick **Python** or **TypeScript** at the top of the lab page. Both build the same stack, in the same order.

| Task                                     | What you do                                                                | Needs AWS? |
| ---------------------------------------- | -------------------------------------------------------------------------- | ---------- |
| 1. Meet the lab                          | The workshop, the two tutorials and Step Functions' states                 |            |
| 2. Create the project with cdk init      | `cdk init app` in an empty `order-workflow` folder                         |            |
| 3. Write the stock check                 | A handler that throws `OutOfStock` and `StockServiceUnavailable` by name   |            |
| 4. Add the table and the function        | A `TableV2` and the stock function                                         |            |
| 5. Start the workflow: save the order    | A Pass state with variables, a direct `PutItem` and the state machine      |            |
| 6. Check the stock: Map, retry and catch | A Map over the items, the tutorial's retry and two catches                 |            |
| 7. Wait for a person's approval          | A Choice, an SNS publish that waits for a task token, and a timeout        |            |
| 8. Turn on cdk-nag and fix what it finds | Logs, tracing, SSL, a role for the function and two acknowledgements       |            |
| 9. Test your workflow's definition       | Assertion tests on the template and the definition                         |            |
| 10. Deploy your workflow                 | `cdk deploy -c approverEmail=...`                                          | Yes        |
| 11. Run orders through it                | Start executions, approve one with its task token; the lab check runs four | Yes        |
| 12. Test single states with TestState    | Tests that run single states in Step Functions, with mocks                 | Yes        |
| 13. Clean up                             | `cdk destroy`                                                              | Yes        |

Tasks 1 to 9 work without AWS (tasks 2, 4 and 8 download libraries), so you can write and check the code before you sign in. Task 12 calls AWS but doesn't need your stack. Stuck? Each code task has a **Show solution** button.

Your project is saved in `workspace/04-step-functions-workshop/<language>/order-workflow/` (git ignores it).

## Before you start

- [Lesson 0](../00-console-to-code/README.md), which bootstraps your account and introduces `cdk init`, tests and cdk-nag.
- [Lesson 2](../02-serverless-api-without-sam/README.md) is a good idea: it explains Lambda functions, log groups and grants in the CDK, which this lesson uses briefly.
- Everything in the repo's [Before you start](../../README.md#before-you-start) list.
- An AWS account you can experiment in, and a profile for it, as in lesson 0. An email address is optional: without one, you find the task token in the console.

## Run it

From the repo root, run `./start.sh --profile <your-profile> --region <your-region>`, open **Lesson 4**, choose a language and start with task 1.

## Cost and clean-up

The lesson uses a Standard state machine (charged per state transition), Lambda, on-demand DynamoDB, SNS, X-Ray and CloudWatch Logs, all charged by use. A lesson's worth of executions is small, and much of it may fall inside the AWS free tier. An execution that waits for approval costs nothing while it waits. Both log groups keep logs for one week.

Task 13 deletes the stack, including the table, its orders and both log groups (they have `RemovalPolicy.DESTROY`), and the topic's email subscription. The `CDKToolkit` bootstrap stack stays because every lesson uses it.

## Next

You can orchestrate AWS services from code now. The event-driven lessons build on this: fan-out with SNS and SQS, and EventBridge, as they arrive.
