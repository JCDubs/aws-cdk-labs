## Meet the lab

This lesson rebuilds the **asynchronous invocation** module of the AWS [Serverless Patterns Workshop](https://catalog.workshops.aws/serverless-patterns/en-US). Have it open in another tab if you can: you'll reach the same result, in code.

### What the workshop builds

The workshop grows a small property-rental back end, one service per module. In the asynchronous module, a **user profile** service lets a user save:

- **addresses**, sent through an **Amazon EventBridge** event bus to a function that saves them;
- **favourite properties**, sent through an **Amazon SQS** queue to a function that saves them.

Both end up in **DynamoDB**. The workshop checks the result with integration tests: add an address, add a favourite, and see them saved.

### Synchronous or asynchronous?

In lesson 2, every request waited for the function to finish and got the answer back: that's **synchronous**. It's the right choice when the caller needs the answer now ("what's in item 123?").

Saving a favourite is different. The caller only needs to know the request was *accepted*. An **asynchronous** API takes the request, puts it somewhere safe and answers at once; the work happens shortly after.

| | Synchronous | Asynchronous |
| --- | --- | --- |
| The caller waits for | The work to finish | The request to be stored |
| If the back end is slow or down | The caller sees errors or timeouts | Requests wait in the queue or bus until it's back |
| Retries | The caller's problem | Built into SQS, EventBridge and Lambda |
| What you must design | Timeouts and error codes | Where failures go, and how you hear about them |

That last row is what this lesson is really about. When nobody's waiting for the answer, a failure is silent unless you catch it.

### Two patterns

- **Queue:** `POST /favourites` → **SQS** → Lambda, in batches. A queue suits work items: each message is handled once, by one consumer, at a pace the consumer controls. Messages that keep failing move to a **dead-letter queue**.
- **Events:** `POST /addresses` → **EventBridge** → rule → Lambda. A bus suits facts that something happened ("an address was added"): rules decide who hears about it, and you can add more listeners later without touching the API. EventBridge calls Lambda **asynchronously**, so Lambda retries a failed event itself, then sends it to an **on-failure destination**.

In both, API Gateway talks to SQS and EventBridge **directly**. There's no function in front just to pass the request on, so there's less code, less cost and nothing to scale.

### Where this lesson differs from the workshop

- **CDK, not SAM.** The workshop uses SAM templates and an OpenAPI file. You'll write a CDK app, and your own constructs.
- **An HTTP API, not a REST API.** The workshop uses a REST API with VTL mapping templates. HTTP APIs have first-class SQS and EventBridge integrations, which the CDK supports as L2 constructs, so you map the request in a couple of lines instead of a template.
- **No sign-in.** The workshop's API sits behind Cognito, from its users module. Here the API is public, as in lesson 2, so you can call it with `curl`; [lesson 1](../01-wild-rydes/README.md) shows how to add Cognito.
- **Add only.** The workshop also edits and deletes addresses and favourites. You'll build the add path for each: the patterns are the same, and the lesson stays a manageable length.
- **Failures built in.** Dead-letter queues, partial batch responses, retries, an on-failure destination and alarms, packaged in constructs you write and test.
- **Proof.** Construct tests, cdk-nag, a lab check, and a task where you break it on purpose.

You'll need [lesson 0](../00-console-to-code/README.md) and [lesson 2](../02-serverless-api-without-sam/README.md) done first. This lesson moves faster through things they explained.

Press **Check** to start.
