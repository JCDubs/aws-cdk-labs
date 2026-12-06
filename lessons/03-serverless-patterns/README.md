# Lesson 3: Serverless Patterns in CDK, Asynchronous APIs with SQS and EventBridge

Rebuild the asynchronous invocation module of the AWS [Serverless Patterns Workshop](https://catalog.workshops.aws/serverless-patterns/en-US) by writing the code yourself, with the AWS CDK instead of a SAM template.

## What you'll build

The workshop's user profile service: an API that accepts a user's addresses and favourite properties, and saves them in DynamoDB *after* it has answered. Two patterns carry the work:

- **API to SQS to Lambda.** `POST /favourites` puts the request straight on a queue. A function works through the queue in batches.
- **API to EventBridge to Lambda.** `POST /addresses` puts the request on an event bus as an event. A rule sends matching events to a function.

Neither route has a function in front of it: API Gateway talks to SQS and EventBridge itself. Around them you'll build:

- two constructs of your own: a **failure queue** with an alarm, and a **queue processor** that checks its props and wires up batching, retries and the failure queue for you;
- partial batch responses with Powertools for AWS Lambda, so one bad message doesn't fail the whole batch;
- retries and an on-failure destination for the event-driven function;
- cdk-nag's AWS Solutions checks, with each finding fixed or acknowledged with a written reason;
- unit tests for your construct, including one that proves bad props are refused;
- a **lab check** that calls both routes and waits for the items to arrive, and a task where you break it on purpose and watch the failure land.

## How the lesson is laid out

Pick **Python** or **TypeScript** at the top of the lab page. Both build the same stack, in the same order.

| Task | What you do | Needs AWS? |
| --- | --- | --- |
| 1. Meet the lab | What the workshop builds, and synchronous vs asynchronous | |
| 2. Create the project with cdk init | `cdk init app` in an empty `user-profile` folder | |
| 3. Add the DynamoDB table | A `TableV2` keyed on `userId` and `itemId` | |
| 4. Write the favourites handler | Partial batch responses with Powertools | |
| 5. Add the favourites function | A helper that gives each function its own role and log group | |
| 6. Build a failure queue construct | A queue that keeps failures, with an alarm | |
| 7. Build a queue processor construct | A queue, batches, retries and a failure queue, with props validation | |
| 8. Send favourites straight to the queue | `HttpSqsIntegration` on `POST /favourites` | |
| 9. Write the addresses handler | Save an address from an EventBridge event | |
| 10. Add the event bus and its rule | A bus, a rule, retries and an on-failure destination | |
| 11. Send addresses straight to the bus | `HttpEventBridgeIntegration` on `POST /addresses` | |
| 12. Turn on cdk-nag and fix what it finds | An access log and three acknowledgements | |
| 13. Test your constructs | Assertion tests on the queue processor alone | |
| 14. Deploy your service | `cdk deploy --outputs-file outputs.json` | Yes |
| 15. Send requests and watch them arrive | `curl`, then the table; the lab check does the same | Yes |
| 16. Break it on purpose | A bad message, the failure queue and the alarm | Yes |
| 17. Clean up | `cdk destroy` | Yes |

Tasks 1 to 13 work without AWS (tasks 2, 4 and 12 download libraries), so you can write and check the code before you sign in. Stuck? Each task has a **Show solution** button.

Your project is saved in `workspace/03-serverless-patterns/<language>/user-profile/` (git ignores it).

## Before you start

- [Lesson 0](../00-console-to-code/README.md), which bootstraps your account and introduces `cdk init`, tests and cdk-nag.
- [Lesson 2](../02-serverless-api-without-sam/README.md), which builds an HTTP API with a Lambda function and Powertools. This lesson moves faster through the parts you met there.
- Everything in the repo's [Before you start](../../README.md#before-you-start) list.
- An AWS account you can experiment in, and a profile for it, as in lesson 0.

## Run it

From the repo root, run `./start.sh --profile <your-profile> --region <your-region>`, open **Lesson 3**, choose a language and start with task 1.

## Cost and clean-up

The lesson uses on-demand DynamoDB, Lambda, HTTP API, SQS and EventBridge requests, and two CloudWatch alarms, which are charged by use or by the month; a lesson's worth is small, and much of it may fall inside the AWS free tier. Lambda polls the favourites queue all the time while the stack exists, which counts as SQS requests. Log groups keep logs for one week. Task 17 deletes the stack, including the table, its items, the queues, the bus, the alarms and the log groups. The `CDKToolkit` bootstrap stack stays because every lesson uses it.

The API is public while the stack exists, as in lesson 2. Do the clean-up task when you finish.

## Next

You can now choose between answering at once and accepting work for later, and build the failure handling in. Next, coordinate several steps with retries and a human approval in the Step Functions lesson as it arrives, or see the [lessons](../../README.md#lessons) list.
